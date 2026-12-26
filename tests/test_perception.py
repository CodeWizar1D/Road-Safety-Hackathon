from pathlib import Path

import pytest

from safephase.perception import PerceptionConfig, PerceptionRunner, resolve_device


class Tensor:
    def __init__(self, values):
        self.values = values

    def cpu(self):
        return self

    def tolist(self):
        return self.values


class Boxes:
    xyxy = Tensor([[10, 20, 30, 60]])
    conf = Tensor([0.91])
    cls = Tensor([3])
    id = Tensor([7])

    def __len__(self):
        return 1


class Result:
    boxes = Boxes()

    def plot(self):
        return "annotated"


class EmptyBoxes:
    def __len__(self):
        return 0


class EmptyResult:
    boxes = EmptyBoxes()

    def plot(self):
        return "annotated"


class Model:
    def __init__(self):
        self.calls = []

    def track(self, frame, **kwargs):
        self.calls.append(kwargs)
        return [Result()]


class IntermittentModel(Model):
    def __init__(self):
        super().__init__()
        self.results = [Result(), EmptyResult()]

    def track(self, frame, **kwargs):
        self.calls.append(kwargs)
        return [self.results.pop(0)]


def test_config_loads_classes_and_threshold(tmp_path: Path):
    path = tmp_path / "model.yaml"
    path.write_text("model:\n  confidence_threshold: 0.55\n  classes: {person: 0, motorcycle: 3}\n", encoding="utf-8")
    config = PerceptionConfig.from_yaml(path)
    assert config.confidence_threshold == 0.55
    assert config.classes == (0, 3)


def test_config_rejects_invalid_threshold(tmp_path: Path):
    path = tmp_path / "model.yaml"
    path.write_text("model:\n  confidence_threshold: 2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="confidence_threshold"):
        PerceptionConfig.from_yaml(path)


def test_tracker_snapshot_has_pixel_data_and_null_metric_values():
    model = Model()
    runner = PerceptionRunner(PerceptionConfig(device="cpu"), model=model)
    annotated, snapshot = runner.process_frame("frame", 1.25)
    assert annotated == "annotated"
    assert snapshot["coordinate_system"] == "IMAGE_PIXELS"
    track = snapshot["tracks"][0]
    assert track["class_name"] == "motorcycle"
    assert track["track_id"] == "7"
    assert track["footpoint_px"] == [20.0, 60.0]
    assert track["ground_xy_m"] is None
    assert track["velocity_xy_mps"] is None
    assert model.calls[0]["persist"] is True
    assert model.calls[0]["tracker"] == "bytetrack.yaml"


def test_trajectory_history_is_bounded_by_configured_window():
    runner = PerceptionRunner(PerceptionConfig(device="cpu", history_seconds=1.0), model=Model())
    runner.process_frame("frame", 0.0)
    runner.process_frame("frame", 0.5)
    runner.process_frame("frame", 1.1)
    trajectory = runner.trajectories()["7"]
    assert [point["timestamp_s"] for point in trajectory] == [0.5, 1.1]


def test_track_is_marked_lost_after_stale_timeout():
    runner = PerceptionRunner(PerceptionConfig(device="cpu", stale_after_seconds=0.5), model=IntermittentModel())
    runner.process_frame("frame", 0.0)
    _, snapshot = runner.process_frame("frame", 0.6)
    assert snapshot["tracks"][0]["track_state"] == "LOST"


def test_auto_device_falls_back_to_cpu_when_torch_missing(monkeypatch):
    import builtins

    original_import = builtins.__import__

    def guarded_import(name, *args, **kwargs):
        if name == "torch":
            raise ImportError("not installed")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", guarded_import)
    assert resolve_device("auto") == "cpu"
