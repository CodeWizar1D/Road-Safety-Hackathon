import threading
import time
from types import SimpleNamespace

from fastapi.testclient import TestClient

from safephase.api.database import Database
from safephase.api.main import create_app
from safephase.api.manager import ProcessingManager
from safephase.api.settings import Settings
from safephase.hardware import HardwareConfig, MockSerialDevice, WarningSerialAdapter


def event(event_id="event-test", level="HIGH", session="session-test"):
    return {
        "schema_version": "1.0", "event_id": event_id, "session_id": session,
        "source_id": "camera-01", "timestamp_utc": "2026-01-01T00:00:00Z", "video_time_s": 1.0,
        "conflict_zone_id": "zone-1", "track_ids": ["p1", "v1"],
        "class_names": ["person", "motorcycle"], "risk_level": level,
        "risk_confidence": 0.9, "reason_codes": ["PREDICTED_OCCUPANCY_OVERLAP"],
        "occupancy_overlap_s": 0.5, "occupancy_intervals_s": {"p1": [1, 2], "v1": [1.2, 2.2]},
        "earliest_entry_s": 1.0, "ttc_s": None, "pet_s": None, "calibration_status": "VALID",
    }


class OneFrameSource:
    def __init__(self, source):
        self.source = source
        self.items = [("frame-data", 0.1)]
        self.closed = False

    def open(self): pass
    def read(self): return self.items.pop(0) if self.items else None
    def close(self): self.closed = True


class FailingSource(OneFrameSource):
    def open(self): raise RuntimeError("camera open failed")


class RepeatingSource(OneFrameSource):
    def __init__(self, source):
        super().__init__(source)
        self.count = 0
        self.started = threading.Event()

    def open(self): self.started.set()
    def read(self):
        self.count += 1
        time.sleep(.01)
        return "frame-data", self.count / 30


class FakeRunner:
    def __init__(self): self.inputs = []
    def process_frame(self, frame, timestamp):
        self.inputs.append((frame, timestamp))
        return frame, {"frame_timestamp_s": timestamp, "tracks": [{
            "track_id": "p1", "class_name": "person", "confidence": .9,
            "track_state": "CONFIRMED", "timestamp_s": timestamp, "footpoint_px": [20, 30],
        }]}


class FakeRisk:
    calibration = SimpleNamespace(valid=True)
    def __init__(self, capture=None): self.snapshots = capture if capture is not None else []
    def process(self, snapshot, session_id, source_id):
        self.snapshots.append(snapshot)
        generated = event("risk-local", "HIGH", session_id)
        generated["source_id"] = source_id
        return {"calibration_status": "VALID", "events": [generated], "suppressed_tracks": []}


def settings(tmp_path, hardware=False):
    return Settings(database_path=tmp_path / "safephase.db", hardware_enabled=hardware)


def wait_for_terminal(manager, timeout=2):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        status = manager.snapshot()["status"]
        if status in {"completed", "stopped", "error"}:
            return status
        time.sleep(.01)
    raise AssertionError("processing did not reach a terminal state")


def make_manager(settings_obj, database, source_factory=OneFrameSource,
                 risk_factory=None, hardware_factory=None):
    return ProcessingManager(
        settings_obj, database, source_factory=source_factory,
        perception_factory=FakeRunner, risk_factory=risk_factory or FakeRisk,
        hardware_factory=hardware_factory,
    )


def test_video_processing_passes_stage1_snapshot_to_risk_and_persists_event(tmp_path):
    db = Database(tmp_path / "pipeline.db")
    seen = []
    manager = make_manager(settings(tmp_path), db, risk_factory=lambda: FakeRisk(seen))
    manager.start("clip.mp4")
    assert wait_for_terminal(manager) == "completed"
    status = manager.snapshot()
    assert status["frames_processed"] == 1
    assert status["detection_counts"] == {"person": 1}
    assert seen[0]["tracks"][0]["track_id"] == "p1"
    stored = db.list_events()
    assert len(stored) == 1 and stored[0]["risk_level"] == "HIGH"
    db.close()
    reopened = Database(tmp_path / "pipeline.db")
    assert reopened.get_event(stored[0]["event_id"])["risk_level"] == "HIGH"
    reopened.close()


def test_pipeline_dispatches_hardware_only_for_medium_or_high_events(tmp_path):
    db = Database(tmp_path / "pipeline-device.db")
    mock = MockSerialDevice()
    manager = make_manager(settings(tmp_path, True), db,
                           hardware_factory=lambda: WarningSerialAdapter(HardwareConfig(), mock))
    manager.start("clip.mp4")
    assert wait_for_terminal(manager) == "completed"
    commands = db.list_commands()
    assert len(commands) == 1
    assert commands[0]["status"] == "DISPLAY_ACTIVE"
    assert mock.writes[0]["state"] == "HIGH"
    db.close()


def test_hardware_disconnect_is_persisted_unconfirmed_and_pipeline_continues(tmp_path):
    db = Database(tmp_path / "disconnected.db")
    mock = MockSerialDevice()
    mock.drop_ack = True
    manager = make_manager(settings(tmp_path, True), db,
                           hardware_factory=lambda: WarningSerialAdapter(HardwareConfig(), mock))
    manager.start("clip.mp4")
    assert wait_for_terminal(manager) == "completed"
    assert len(db.list_events()) == 1
    assert db.list_commands()[0]["status"] == "UNCONFIRMED"
    assert manager.device_status()["connected"] is False
    db.close()


def test_camera_open_failure_sets_error_status_and_is_persisted(tmp_path):
    db = Database(tmp_path / "camera-error.db")
    manager = make_manager(settings(tmp_path), db, source_factory=FailingSource)
    manager.start("missing.mp4")
    assert wait_for_terminal(manager) == "error"
    assert "camera open failed" in manager.snapshot()["last_error"]
    assert db.get_status()["status"] == "error"
    db.close()


def test_processing_stop_endpoint_stops_worker_and_persists_lifecycle(tmp_path):
    config = settings(tmp_path)
    db = Database(config.database_path)
    manager = make_manager(config, db, source_factory=RepeatingSource)
    app = create_app(config, manager, db)
    with TestClient(app) as client:
        assert client.post("/api/v1/processing/start", json={"source": "0"}).status_code == 202
        deadline = time.monotonic() + 1
        while manager.snapshot()["status"] != "running" and time.monotonic() < deadline:
            time.sleep(.005)
        stopped = client.post("/api/v1/processing/stop")
        assert stopped.status_code == 200
        assert stopped.json()["status"] == "stopped"
        assert db.get_status()["status"] == "stopped"


def test_api_health_processing_events_and_detection_endpoints(tmp_path):
    config = settings(tmp_path)
    db = Database(config.database_path)
    manager = make_manager(config, db)
    app = create_app(config, manager, db)
    with TestClient(app) as client:
        assert client.get("/api/v1/health").status_code == 200
        started = client.post("/api/v1/processing/start", json={"source": "test.mp4"})
        assert started.status_code == 202
        assert wait_for_terminal(manager) == "completed"
        assert client.get("/api/v1/processing/status").json()["frames_processed"] == 1
        assert client.get("/api/v1/detections").json()["counts"] == {"person": 1}
        response = client.get("/api/v1/risk/events")
        assert response.status_code == 200 and response.json()["total"] == 1
        event_id = response.json()["items"][0]["event_id"]
        assert client.get(f"/api/v1/risk/events/{event_id}").json()["risk_level"] == "HIGH"
        assert client.get("/api/v1/devices").status_code == 200
        assert client.post("/api/v1/processing/start", json={"source": ""}).status_code == 422


def test_warning_api_requires_persisted_matching_event_and_returns_ack(tmp_path):
    config = settings(tmp_path, True)
    db = Database(config.database_path)
    db.save_event(event())
    manager = make_manager(config, db)
    mock = MockSerialDevice()
    manager._adapter = WarningSerialAdapter(HardwareConfig(), mock)
    manager._set_device(connected=True, last_status="CONNECTED")
    app = create_app(config, manager, db)
    with TestClient(app) as client:
        assert client.post("/api/v1/warnings/commands", json={"state": "HIGH"}).status_code == 422
        assert client.post("/api/v1/warnings/commands", json={"state": "MEDIUM", "event_id": "event-test"}).status_code == 409
        response = client.post("/api/v1/warnings/commands", json={"state": "HIGH", "event_id": "event-test"})
        assert response.status_code == 200 and response.json()["acknowledged"] is True
        assert client.get("/api/v1/devices/acknowledgements").json()["items"][0]["status"] == "DISPLAY_ACTIVE"
        assert client.post("/api/v1/warnings/commands", json={"state": "CLEAR"}).json()["state"] == "CLEAR"


def test_warning_api_rejects_low_risk_event_for_hardware(tmp_path):
    config = settings(tmp_path, True)
    db = Database(config.database_path)
    db.save_event(event("low-event", "LOW"))
    manager = make_manager(config, db)
    mock = MockSerialDevice()
    manager._adapter = WarningSerialAdapter(HardwareConfig(), mock)
    manager._set_device(connected=True, last_status="CONNECTED")
    app = create_app(config, manager, db)
    with TestClient(app) as client:
        response = client.post("/api/v1/warnings/commands", json={"state": "LOW", "event_id": "low-event"})
        assert response.status_code == 422
        assert mock.writes == []


def test_api_returns_503_when_warning_device_is_unavailable(tmp_path):
    config = settings(tmp_path, True)
    db = Database(config.database_path)
    db.save_event(event())
    manager = make_manager(config, db)
    app = create_app(config, manager, db)
    with TestClient(app) as client:
        response = client.post("/api/v1/warnings/commands", json={"state": "HIGH", "event_id": "event-test"})
        assert response.status_code == 503
