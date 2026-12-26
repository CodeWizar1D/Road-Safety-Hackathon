"""FastAPI application for the local SafePhase prototype."""

from __future__ import annotations

from contextlib import asynccontextmanager
import importlib.util
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .database import Database
from .manager import ProcessingManager
from .settings import Settings


class StartProcessingRequest(BaseModel):
    source: str = Field(min_length=1, max_length=1024,
                        description="Local video path, webcam index (for example 0), or webcam:0")


class WarningCommandRequest(BaseModel):
    state: Literal["LOW", "MEDIUM", "HIGH", "CLEAR"]
    event_id: str | None = None
    duration_ms: int | None = Field(default=None, ge=0, le=5000)


def create_app(settings: Settings | None = None, manager: ProcessingManager | None = None,
               database: Database | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    database = database or Database(settings.database_path)
    manager = manager or ProcessingManager(settings, database)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        manager.stop()
        database.close()

    app = FastAPI(
        title="SafePhase AI Local API",
        version="0.4.0",
        description="Local perception, risk-event, processing and advisory-device API. This service does not control traffic signals or vehicles.",
        lifespan=lifespan,
    )
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                       allow_credentials=False, allow_methods=["GET", "POST", "OPTIONS"],
                       allow_headers=["Content-Type"])
    app.state.database = database
    app.state.manager = manager

    @app.get("/api/v1/health", tags=["system"])
    def health():
        state = manager.snapshot()
        missing_perception = [name for module, name in (("cv2", "opencv-python"), ("ultralytics", "ultralytics"))
                              if importlib.util.find_spec(module) is None]
        try:
            from safephase.risk import RiskEngine
            risk_engine = RiskEngine.from_yaml(str(settings.intersection_config_path))
            calibration_status = risk_engine.calibration.status
            configured_zones = len(risk_engine.zones)
        except Exception:
            calibration_status, configured_zones = "INVALID_CONFIG", 0
        return {
            "status": "ok",
            "api_version": app.version,
            "database": "ok",
            "events_stored": database.event_count(),
            "processing": state["status"],
            "readiness": {
                "perception_ready": not missing_perception and settings.model_config_path.is_file(),
                "missing_perception_dependencies": missing_perception,
                "model_config_present": settings.model_config_path.is_file(),
                "risk_config_present": settings.intersection_config_path.is_file(),
                "calibration_status": calibration_status,
                "configured_conflict_zones": configured_zones,
                "metric_risk_ready": calibration_status == "VALID" and configured_zones > 0,
            },
            "device": manager.device_status(),
            "last_error": state.get("last_error"),
        }

    @app.post("/api/v1/processing/start", tags=["processing"], status_code=202)
    def start_processing(body: StartProcessingRequest):
        try:
            return manager.start(body.source)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except RuntimeError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/v1/processing/stop", tags=["processing"])
    def stop_processing():
        return manager.stop()

    @app.get("/api/v1/processing/status", tags=["processing"])
    def processing_status():
        return manager.snapshot()

    @app.get("/api/v1/detections", tags=["perception"])
    def detections():
        state = manager.snapshot()
        return {"status": state["status"], "source": state["source"],
                "frame_count": state["frames_processed"], "counts": state["detection_counts"],
                "tracks": state["current_detections"], "updated_at": state["updated_at"]}

    @app.get("/api/v1/risk/events", tags=["risk events"])
    @app.get("/api/v1/events", tags=["risk events"], include_in_schema=False)
    def risk_events(limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0)):
        return {"items": database.list_events(limit, offset), "limit": limit, "offset": offset,
                "total": database.event_count()}

    @app.get("/api/v1/risk/events/{event_id}", tags=["risk events"])
    @app.get("/api/v1/events/{event_id}", tags=["risk events"], include_in_schema=False)
    def get_risk_event(event_id: str):
        event = database.get_event(event_id)
        if event is None:
            raise HTTPException(status_code=404, detail="risk event not found")
        return event

    @app.get("/api/v1/devices", tags=["device"])
    def device_status():
        return manager.device_status()

    @app.get("/api/v1/devices/acknowledgements", tags=["device"])
    def device_acknowledgements(limit: int = Query(default=50, ge=1, le=200)):
        return {"items": database.list_commands(limit)}

    @app.post("/api/v1/warnings/commands", tags=["device"])
    def warning_command(body: WarningCommandRequest):
        if body.state == "CLEAR":
            if body.duration_ms not in (None, 0):
                raise HTTPException(status_code=422, detail="CLEAR requires duration_ms 0 or omitted")
            event_id = body.event_id
        else:
            if body.state == "LOW":
                raise HTTPException(status_code=422, detail="LOW risk events are log-only; hardware warnings require MEDIUM or HIGH")
            if not body.event_id:
                raise HTTPException(status_code=422, detail="warning command requires a persisted risk event_id")
            if body.duration_ms is not None and body.duration_ms < 250:
                raise HTTPException(status_code=422, detail="warning duration must be at least 250 ms")
            event = database.get_event(body.event_id)
            if event is None:
                raise HTTPException(status_code=404, detail="risk event not found")
            if event["risk_level"] != body.state:
                raise HTTPException(status_code=409, detail="command state must match the persisted risk event")
            event_id = body.event_id
        try:
            return manager.dispatch_explicit(body.state, event_id, body.duration_ms)
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"warning delivery unconfirmed: {exc}") from exc

    return app


app = create_app()
