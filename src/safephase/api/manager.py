"""Threaded local camera/video -> perception -> risk -> advisory pipeline."""

from __future__ import annotations

import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from safephase.hardware import HardwareConfig, WarningSerialAdapter
from safephase.perception import PerceptionConfig, PerceptionRunner
from safephase.risk import RiskEngine

from .database import Database
from .settings import Settings


class OpenCVFrameSource:
    """OpenCV source accepting a local video path or webcam index."""

    def __init__(self, source: str):
        self.source_name = source
        self.is_webcam = source.startswith("webcam:") or source.isdigit()
        value = source.removeprefix("webcam:")
        self.capture_source: int | str = int(value) if self.is_webcam else value
        self.capture = None
        self.fps = 30.0
        self.frame_index = 0
        self.started = 0.0

    def open(self) -> None:
        try:
            import cv2
        except ImportError as exc:
            raise RuntimeError("OpenCV is required; install requirements.txt") from exc
        self.capture = cv2.VideoCapture(self.capture_source)
        if not self.capture.isOpened():
            raise RuntimeError(f"could not open video source {self.source_name!r}")
        fps = float(self.capture.get(cv2.CAP_PROP_FPS) or 0.0)
        self.fps = fps if fps > 0 else 30.0
        self.started = time.monotonic()

    def read(self) -> tuple[Any, float] | None:
        if self.capture is None:
            raise RuntimeError("video source is not open")
        ok, frame = self.capture.read()
        if not ok:
            if self.is_webcam:
                raise RuntimeError("webcam frame read failed; camera may be disconnected")
            return None
        timestamp = time.monotonic() - self.started if self.is_webcam else self.frame_index / self.fps
        self.frame_index += 1
        return frame, timestamp

    def close(self) -> None:
        if self.capture is not None:
            self.capture.release()
            self.capture = None


class ProcessingManager:
    def __init__(self, settings: Settings, database: Database,
                 source_factory: Callable[[str], Any] = OpenCVFrameSource,
                 perception_factory: Callable[[], Any] | None = None,
                 risk_factory: Callable[[], Any] | None = None,
                 hardware_factory: Callable[[], Any] | None = None):
        self.settings = settings
        self.database = database
        self.source_factory = source_factory
        self.perception_factory = perception_factory or (lambda: PerceptionRunner(
            PerceptionConfig.from_yaml(settings.model_config_path)))
        self.risk_factory = risk_factory or (lambda: RiskEngine.from_yaml(str(settings.intersection_config_path)))
        self.hardware_factory = hardware_factory or (lambda: WarningSerialAdapter.open(
            HardwareConfig.from_yaml(str(settings.hardware_config_path))))
        self._lock = threading.RLock()
        self._device_lock = threading.RLock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._adapter: Any | None = None
        self._state: dict[str, Any] = {
            "status": "idle", "source": None, "source_type": None, "session_id": None,
            "frames_processed": 0, "started_at": None, "updated_at": None,
            "current_detections": [], "detection_counts": {}, "current_risk_level": "UNKNOWN",
            "risk_status": "NOT_RUNNING", "last_error": None,
        }
        self._device: dict[str, Any] = {
            "enabled": settings.hardware_enabled, "connected": False,
            "device_id": "esp32-warning-01", "last_status": "DISABLED" if not settings.hardware_enabled else "OFFLINE",
            "last_ack": None, "last_error": None,
        }
        self.database.save_status("processing", self._state)
        self.database.save_status("device", self._device)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            result = dict(self._state)
            result["current_detections"] = [dict(item) for item in self._state["current_detections"]]
            result["detection_counts"] = dict(self._state["detection_counts"])
            result["device"] = dict(self._device)
            return result

    def device_status(self) -> dict[str, Any]:
        with self._lock:
            return {**self._device, "transport": "USB_SERIAL" if self.settings.hardware_enabled else "DISABLED"}

    def _set_state(self, **updates: Any) -> None:
        with self._lock:
            self._state.update(updates)
            self._state["updated_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            saved = dict(self._state)
        self.database.save_status("processing", saved)

    def _set_device(self, **updates: Any) -> None:
        with self._lock:
            self._device.update(updates)
            saved = dict(self._device)
        self.database.save_status("device", saved)

    def start(self, source: str) -> dict[str, Any]:
        source = str(source).strip()
        if not source:
            raise ValueError("source must be a local video path or webcam index")
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                raise RuntimeError("processing is already running or stopping")
            self._stop = threading.Event()
            session_id = f"session-{uuid.uuid4()}"
            self._state.update({
                "status": "starting", "source": source,
                "source_type": "webcam" if source.startswith("webcam:") or source.isdigit() else "video",
                "session_id": session_id, "frames_processed": 0, "started_at": None,
                "current_detections": [], "detection_counts": {}, "current_risk_level": "UNKNOWN",
                "risk_status": "INITIALIZING", "last_error": None,
            })
            self._thread = threading.Thread(target=self._run, args=(source, session_id, self._stop),
                                            name="safephase-processing", daemon=True)
            self._thread.start()
            return dict(self._state)

    def stop(self, timeout_s: float = 5.0) -> dict[str, Any]:
        with self._lock:
            thread = self._thread
            if thread is None or not thread.is_alive():
                if self._state["status"] in {"idle", "starting", "running"}:
                    self._state["status"] = "stopped"
                    self._state["risk_status"] = "NOT_RUNNING"
                result = dict(self._state)
                self.database.save_status("processing", result)
                return result
            self._state["status"] = "stopping"
            self._stop.set()
        self.database.save_status("processing", self.snapshot())
        thread.join(timeout_s)
        # Persist the final state after the worker has joined so a late worker
        # completion cannot race the stop request's earlier "stopping" write.
        result = self.snapshot()
        self.database.save_status("processing", result)
        return result

    def _run(self, source_name: str, session_id: str, stop_event: threading.Event) -> None:
        source = None
        self._adapter = None
        try:
            source = self.source_factory(source_name)
            source.open()
            runner = self.perception_factory()
            risk_engine = self.risk_factory()
            if self.settings.hardware_enabled:
                try:
                    self._adapter = self.hardware_factory()
                    self._set_device(connected=True, last_status="CONNECTED", last_error=None)
                except Exception as exc:
                    self._set_device(connected=False, last_status="OFFLINE", last_error=str(exc))
            else:
                self._set_device(connected=False, last_status="DISABLED", last_error=None)
            self._set_state(status="running", started_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                            risk_status="CALIBRATION_UNAVAILABLE" if not risk_engine.calibration.valid else "MONITORING")
            frames = 0
            while not stop_event.is_set():
                item = source.read()
                if item is None:
                    self._set_state(status="completed", risk_status="NOT_RUNNING")
                    break
                frame, timestamp_s = item
                _annotated, snapshot = runner.process_frame(frame, timestamp_s)
                risk_result = risk_engine.process(snapshot, session_id=session_id, source_id="camera-01")
                detections = snapshot.get("tracks", [])
                counts: dict[str, int] = {}
                for track in detections:
                    if track.get("track_state") != "LOST":
                        name = str(track.get("class_name", "unknown"))
                        counts[name] = counts.get(name, 0) + 1
                events = risk_result.get("events", [])
                for event in events:
                    event["event_id"] = f"{session_id}-{event['event_id']}"
                    self.database.save_event(event)
                    if event.get("risk_level") in {"MEDIUM", "HIGH"}:
                        self._dispatch_event(event)
                current_level = max((e["risk_level"] for e in events),
                                    key=lambda level: {"LOW": 0, "MEDIUM": 1, "HIGH": 2}[level], default="UNKNOWN")
                frames += 1
                with self._lock:
                    self._state.update({
                        "frames_processed": frames, "current_detections": detections,
                        "detection_counts": counts, "current_risk_level": current_level,
                        "risk_status": "CALIBRATION_UNAVAILABLE" if risk_result.get("calibration_status") != "VALID" else "MONITORING",
                        "updated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                    })
            if stop_event.is_set():
                self._set_state(status="stopped", risk_status="NOT_RUNNING")
        except Exception as exc:
            self._set_state(status="error", risk_status="DEGRADED", last_error=str(exc))
        finally:
            if source is not None:
                try: source.close()
                except Exception: pass
            if self._adapter is not None:
                try: self._adapter.close()
                except Exception: pass
                self._set_device(connected=False, last_status="DISCONNECTED")
                self._adapter = None

    def _dispatch_event(self, event: dict[str, Any]) -> None:
        with self._device_lock:
            if self._adapter is None:
                self.database.record_command(event["risk_level"], "UNAVAILABLE", event["event_id"],
                                             error=self._device.get("last_error") or "hardware is disabled/offline")
                return
            try:
                result = self._adapter.send_event(event)
                ack = result.get("ack")
                if result.get("acknowledged"):
                    self._set_device(connected=True, last_status=result["status"], last_ack=ack, last_error=None)
                self.database.record_command(event["risk_level"], result["status"], event["event_id"],
                                             ack.get("message_id") if ack else None, ack)
            except Exception as exc:
                self._set_device(connected=False, last_status="OFFLINE", last_error=str(exc))
                self.database.record_command(event["risk_level"], "UNCONFIRMED", event["event_id"], error=str(exc))

    def dispatch_explicit(self, state: str, event_id: str | None = None,
                          duration_ms: int | None = None) -> dict[str, Any]:
        with self._device_lock:
            if self._adapter is None or not self._device.get("connected"):
                raise RuntimeError("warning device is disabled or disconnected")
            try:
                result = self._adapter.send_state(state, event_id, duration_ms)
                ack = result.get("ack")
                self.database.record_command(state, result["status"], event_id,
                                             ack.get("message_id") if ack else None, ack)
                if result.get("acknowledged"):
                    self._set_device(last_status=result["status"], last_ack=ack, last_error=None)
                return result
            except Exception as exc:
                self._set_device(connected=False, last_status="OFFLINE", last_error=str(exc))
                self.database.record_command(state, "UNCONFIRMED", event_id, error=str(exc))
                raise
