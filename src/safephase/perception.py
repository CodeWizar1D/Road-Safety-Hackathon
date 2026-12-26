"""YOLO + ByteTrack perception for video files and webcams.

This stage reports image-space observations and trajectories. The downstream
risk engine may map footpoints to ground-plane coordinates only when its
separately configured camera calibration validates; otherwise metric values
remain unavailable.
"""

from __future__ import annotations

import argparse
import json
import logging
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

import yaml

LOGGER = logging.getLogger("safephase.perception")
CLASS_NAMES = {0: "person", 1: "bicycle", 2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}


@dataclass(frozen=True)
class PerceptionConfig:
    checkpoint: str = "yolo26n.pt"
    tracker: str = "bytetrack.yaml"
    confidence_threshold: float = 0.40
    image_size: int = 640
    device: str = "auto"
    classes: tuple[int, ...] = (0, 1, 2, 3, 5, 7)
    confirmation_observations: int = 5
    history_seconds: float = 2.0
    stale_after_seconds: float = 0.50

    @classmethod
    def from_yaml(cls, path: str | Path) -> "PerceptionConfig":
        with Path(path).open("r", encoding="utf-8") as handle:
            raw = yaml.safe_load(handle) or {}
        model = raw.get("model", {})
        tracking = raw.get("tracking", {})
        names = model.get("classes", {name: class_id for class_id, name in CLASS_NAMES.items()})
        class_ids = tuple(int(v) for v in names.values())
        result = cls(
            checkpoint=str(model.get("checkpoint", cls.checkpoint)),
            tracker=str(model.get("tracker", cls.tracker)),
            confidence_threshold=float(model.get("confidence_threshold", cls.confidence_threshold)),
            image_size=int(model.get("image_size", cls.image_size)),
            device=str(model.get("device", cls.device)),
            classes=class_ids,
            confirmation_observations=int(tracking.get("confirmation_observations", cls.confirmation_observations)),
            history_seconds=float(tracking.get("history_seconds", cls.history_seconds)),
            stale_after_seconds=float(tracking.get("stale_after_seconds", cls.stale_after_seconds)),
        )
        if not 0.0 <= result.confidence_threshold <= 1.0:
            raise ValueError("confidence_threshold must be between 0 and 1")
        if result.image_size < 32 or not result.classes:
            raise ValueError("image_size must be >= 32 and at least one class must be configured")
        if result.confirmation_observations < 1 or result.history_seconds <= 0 or result.stale_after_seconds <= 0:
            raise ValueError("tracking windows and confirmation count must be positive")
        return result


def resolve_device(requested: str = "auto") -> str:
    """Resolve auto to CUDA when available and otherwise CPU."""
    if requested.lower() != "auto":
        return requested
    try:
        import torch
        return "0" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"


class PerceptionRunner:
    """Run persistent ByteTrack inference and emit snapshots plus trajectories."""

    def __init__(self, config: PerceptionConfig, model: Any | None = None):
        self.config = config
        if model is None:
            try:
                from ultralytics import YOLO
            except ImportError as exc:
                raise RuntimeError("Ultralytics is required. Install requirements.txt first.") from exc
            model = YOLO(config.checkpoint)
        self.model = model
        self.device = resolve_device(config.device)
        self.history: dict[str, deque[dict[str, Any]]] = defaultdict(deque)
        self.seen: dict[str, int] = defaultdict(int)
        self.last_observation: dict[str, dict[str, Any]] = {}
        self.last_seen_s: dict[str, float] = {}
        LOGGER.info("Perception model=%s device=%s classes=%s", config.checkpoint, self.device, config.classes)

    def process_frame(self, frame: Any, timestamp_s: float) -> tuple[Any, dict[str, Any]]:
        result = self.model.track(
            frame, persist=True, tracker=self.config.tracker,
            conf=self.config.confidence_threshold, imgsz=self.config.image_size,
            device=self.device, classes=list(self.config.classes), verbose=False,
        )[0]
        boxes = getattr(result, "boxes", None)
        observations: list[dict[str, Any]] = []
        if boxes is not None and len(boxes) > 0:
            coords = boxes.xyxy.cpu().tolist()
            confs = boxes.conf.cpu().tolist()
            clss = boxes.cls.cpu().tolist()
            ids_obj = getattr(boxes, "id", None)
            ids = ids_obj.cpu().tolist() if ids_obj is not None else [None] * len(coords)
            for bbox, confidence, class_id, track_id in zip(coords, confs, clss, ids):
                if track_id is None:
                    continue
                class_id = int(class_id)
                if class_id not in CLASS_NAMES:
                    continue
                key = str(int(track_id))
                confidence = float(confidence)
                self.seen[key] += 1
                item = {
                    "track_id": key,
                    "class_name": CLASS_NAMES[class_id],
                    "confidence": confidence,
                    "bbox_xyxy": [float(v) for v in bbox],
                    "footpoint_px": [(float(bbox[0]) + float(bbox[2])) / 2.0, float(bbox[3])],
                    "ground_xy_m": None,
                    "velocity_xy_mps": None,
                    "track_state": "CONFIRMED" if self.seen[key] >= self.config.confirmation_observations else "TENTATIVE",
                    "timestamp_s": float(timestamp_s),
                }
                observations.append(item)
                self.last_observation[key] = item
                self.last_seen_s[key] = float(timestamp_s)
                points = self.history[key]
                points.append({"timestamp_s": float(timestamp_s), "footpoint_px": item["footpoint_px"]})
                while points and timestamp_s - points[0]["timestamp_s"] > self.config.history_seconds:
                    points.popleft()
        current_ids = {item["track_id"] for item in observations}
        for track_id, last_seen in list(self.last_seen_s.items()):
            age = timestamp_s - last_seen
            if track_id not in current_ids and self.config.stale_after_seconds < age <= self.config.history_seconds:
                lost = dict(self.last_observation[track_id])
                lost["track_state"] = "LOST"
                lost["timestamp_s"] = float(timestamp_s)
                observations.append(lost)
        snapshot = {
            "schema_version": "1.0",
            "frame_timestamp_s": float(timestamp_s),
            "coordinate_system": "IMAGE_PIXELS",
            "calibration_status": "NOT_CONFIGURED",
            "tracks": observations,
        }
        annotated = result.plot() if hasattr(result, "plot") else frame
        return annotated, snapshot

    def trajectories(self) -> dict[str, list[dict[str, Any]]]:
        return {track_id: list(points) for track_id, points in self.history.items()}


def process_source(source: str, config: PerceptionConfig, output: str | None = None,
                   jsonl: str | None = None, max_frames: int | None = None) -> int:
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("OpenCV is required. Install requirements.txt first.") from exc
    capture_source: int | str = int(source) if source.isdigit() else source
    capture = cv2.VideoCapture(capture_source)
    if not capture.isOpened():
        raise RuntimeError(f"Could not open video source: {source}")
    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
    if fps <= 0:
        fps = 30.0
        LOGGER.warning("Source FPS unavailable; using decoded-frame timestamps at 30 FPS")
    writer = None
    runner = PerceptionRunner(config)
    frame_index = 0
    output_path = Path(output) if output else None
    json_handle = Path(jsonl).open("w", encoding="utf-8") if jsonl else None
    try:
        while max_frames is None or frame_index < max_frames:
            ok, frame = capture.read()
            if not ok:
                break
            timestamp_s = frame_index / fps
            annotated, snapshot = runner.process_frame(frame, timestamp_s)
            if json_handle:
                json_handle.write(json.dumps(snapshot, separators=(",", ":")) + "\n")
            if output_path:
                h, w = annotated.shape[:2]
                if writer is None:
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    writer = cv2.VideoWriter(str(output_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
                    if not writer.isOpened():
                        raise RuntimeError(f"Could not create annotated video: {output_path}")
                writer.write(annotated)
            frame_index += 1
            if frame_index % 100 == 0:
                LOGGER.info("Processed %d frames", frame_index)
    finally:
        capture.release()
        if writer:
            writer.release()
        if json_handle:
            json_handle.close()
    LOGGER.info("Finished %d frames", frame_index)
    return frame_index


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SafePhase YOLO + ByteTrack video perception")
    parser.add_argument("--source", default="0", help="Video path or webcam index (default: 0)")
    parser.add_argument("--config", default="config/model.example.yaml")
    parser.add_argument("--output", help="Optional annotated MP4 output path")
    parser.add_argument("--jsonl", help="Optional per-frame JSONL snapshot output")
    parser.add_argument("--max-frames", type=int, help="Optional bounded run for smoke tests")
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args(argv)
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO), format="%(asctime)s %(levelname)s %(message)s")
    try:
        config = PerceptionConfig.from_yaml(args.config)
        process_source(args.source, config, args.output, args.jsonl, args.max_frames)
        return 0
    except Exception:
        LOGGER.exception("Perception run failed")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
