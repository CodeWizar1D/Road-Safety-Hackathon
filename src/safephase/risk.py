"""Calibrated, explainable conflict-zone risk analysis for Stage 1 snapshots.

This module is advisory analysis only. It has no signal, vehicle or device API.
Pixel coordinates are mapped to metres only after an explicitly VALID
four-or-more-point homography passes its reprojection-error gate.
"""

from __future__ import annotations

import math
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable

import yaml


def _solve_linear(matrix: list[list[float]], values: list[float]) -> list[float]:
    """Solve a small dense system with pivoted Gaussian elimination."""
    n = len(values)
    a = [list(map(float, row)) + [float(values[i])] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda row: abs(a[row][col]))
        if abs(a[pivot][col]) < 1e-12:
            raise ValueError("calibration correspondences are degenerate")
        a[col], a[pivot] = a[pivot], a[col]
        divisor = a[col][col]
        a[col] = [v / divisor for v in a[col]]
        for row in range(n):
            if row == col:
                continue
            factor = a[row][col]
            a[row] = [x - factor * y for x, y in zip(a[row], a[col])]
    return [a[i][-1] for i in range(n)]


def _fit_homography(image_points: list[tuple[float, float]], ground_points: list[tuple[float, float]]) -> tuple[float, ...]:
    if len(image_points) != len(ground_points) or len(image_points) < 4:
        raise ValueError("at least four paired image_points_px and ground_points_m are required")
    if any(len(p) != 2 or not all(math.isfinite(float(v)) for v in p) for p in image_points + ground_points):
        raise ValueError("calibration points must be finite 2D coordinates")

    def normalize(points: list[tuple[float, float]]) -> tuple[list[tuple[float, float]], list[list[float]]]:
        mean_x = sum(p[0] for p in points) / len(points)
        mean_y = sum(p[1] for p in points) / len(points)
        mean_distance = sum(math.hypot(x - mean_x, y - mean_y) for x, y in points) / len(points)
        if mean_distance < 1e-12:
            raise ValueError("calibration points are degenerate")
        scale = math.sqrt(2) / mean_distance
        transform = [[scale, 0, -scale * mean_x], [0, scale, -scale * mean_y], [0, 0, 1]]
        return [((x - mean_x) * scale, (y - mean_y) * scale) for x, y in points], transform

    image_norm, t_image = normalize(image_points)
    ground_norm, t_ground = normalize(ground_points)
    rows: list[list[float]] = []
    values: list[float] = []
    for (x, y), (u, v) in zip(image_norm, ground_norm):
        rows.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        values.append(u)
        rows.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        values.append(v)
    normal = [[sum(row[i] * row[j] for row in rows) for j in range(8)] for i in range(8)]
    rhs = [sum(row[i] * value for row, value in zip(rows, values)) for i in range(8)]
    h = _solve_linear(normal, rhs) + [1.0]
    h_norm = [h[0:3], h[3:6], h[6:9]]
    # H = inverse(T_ground) * H_normalized * T_image
    inverse_ground = [[1 / t_ground[0][0], 0, -t_ground[0][2] / t_ground[0][0]],
                      [0, 1 / t_ground[1][1], -t_ground[1][2] / t_ground[1][1]], [0, 0, 1]]

    def multiply(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
        return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]

    raw = multiply(multiply(inverse_ground, h_norm), t_image)
    if abs(raw[2][2]) < 1e-12:
        raise ValueError("calibration homography cannot be normalized")
    return tuple(v / raw[2][2] for row in raw for v in row)


def _project(h: tuple[float, ...], point: tuple[float, float]) -> tuple[float, float]:
    x, y = point
    denominator = h[6] * x + h[7] * y + h[8]
    if abs(denominator) < 1e-10:
        raise ValueError("point projects to infinity under camera homography")
    return ((h[0] * x + h[1] * y + h[2]) / denominator,
            (h[3] * x + h[4] * y + h[5]) / denominator)


def _inverse3(h: tuple[float, ...]) -> tuple[float, ...]:
    a, b, c, d, e, f, g, i, j = h
    det = a * (e * j - f * i) - b * (d * j - f * g) + c * (d * i - e * g)
    if abs(det) < 1e-12:
        raise ValueError("calibration homography is not invertible")
    return ((e * j - f * i) / det, (c * i - b * j) / det, (b * f - c * e) / det,
            (f * g - d * j) / det, (a * j - c * g) / det, (c * d - a * f) / det,
            (d * i - e * g) / det, (b * g - a * i) / det, (a * e - b * d) / det)


@dataclass(frozen=True)
class CameraCalibration:
    status: str
    image_points_px: tuple[tuple[float, float], ...] = ()
    ground_points_m: tuple[tuple[float, float], ...] = ()
    max_reprojection_error_px: float = 3.0
    homography: tuple[float, ...] | None = field(default=None, repr=False)
    reprojection_error_px: float | None = None

    @classmethod
    def from_mapping(cls, raw: dict[str, Any]) -> "CameraCalibration":
        status = str(raw.get("status", "NOT_CONFIGURED")).upper()
        limit = float(raw.get("max_reprojection_error_px", 3.0))
        image = tuple(tuple(map(float, p)) for p in raw.get("image_points_px", []))
        ground = tuple(tuple(map(float, p)) for p in raw.get("ground_points_m", []))
        check_image = tuple(tuple(map(float, p)) for p in raw.get("validation_image_points_px", []))
        check_ground = tuple(tuple(map(float, p)) for p in raw.get("validation_ground_points_m", []))
        h = None
        error = None
        if status == "VALID":
            if not math.isfinite(limit) or limit <= 0:
                raise ValueError("max_reprojection_error_px must be finite and positive")
            if len(image) < 4 or len(check_image) < 1 or len(check_image) != len(check_ground):
                raise ValueError("VALID calibration requires >=4 mapping pairs and >=1 separate validation pair")
            if any(len(p) != 2 or not all(math.isfinite(v) for v in p) for p in check_image + check_ground):
                raise ValueError("validation points must be finite 2D coordinates")
            h = _fit_homography(list(image), list(ground))
            inverse = _inverse3(h)
            projected = [_project(inverse, g) for g in check_ground]
            error = math.sqrt(sum((px - ix) ** 2 + (py - iy) ** 2
                                  for (px, py), (ix, iy) in zip(projected, check_image)) / len(check_image))
            if not math.isfinite(error) or error > limit:
                raise ValueError(f"calibration reprojection error {error:.3f}px exceeds configured limit {limit:.3f}px")
        elif status not in {"NOT_CONFIGURED", "INVALID"}:
            raise ValueError("calibration status must be VALID, NOT_CONFIGURED or INVALID")
        return cls(status, image, ground, limit, h, error)

    @property
    def valid(self) -> bool:
        return self.status == "VALID" and self.homography is not None

    def to_ground(self, point_px: Iterable[float]) -> tuple[float, float]:
        if not self.valid:
            raise ValueError("metric mapping unavailable: camera calibration is not valid")
        return _project(self.homography, (float(tuple(point_px)[0]), float(tuple(point_px)[1])))


@dataclass(frozen=True)
class ConflictZone:
    zone_id: str
    polygon_xy_m: tuple[tuple[float, float], ...]
    eligible_classes: tuple[str, ...] = ("person", "bicycle", "motorcycle", "car", "bus", "truck")


@dataclass(frozen=True)
class RiskConfig:
    max_frame_age_s: float = 0.50
    prediction_horizon_s: float = 4.0
    occupancy_margin_s: float = 0.75
    high_lookahead_s: float = 1.5
    min_detection_confidence: float = 0.40
    min_track_observations: int = 5
    velocity_window_s: float = 1.0
    max_speed_mps: float = 25.0
    min_closing_speed_mps: float = 0.25
    collinear_tolerance_m: float = 0.50
    event_cooldown_s: float = 5.0
    max_events_per_snapshot: int = 100


@dataclass
class MotionTrack:
    track_id: str
    class_name: str
    confidence: float
    state: str
    timestamp_s: float
    position: tuple[float, float]
    velocity: tuple[float, float]
    observations: int
    history: list[tuple[float, float, float]]


def point_in_polygon(point: tuple[float, float], polygon: tuple[tuple[float, float], ...]) -> bool:
    x, y = point
    inside = False
    j = len(polygon) - 1
    for i, (xi, yi) in enumerate(polygon):
        xj, yj = polygon[j]
        if ((yi > y) != (yj > y)) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def occupancy_interval(position: tuple[float, float], velocity: tuple[float, float],
                       polygon: tuple[tuple[float, float], ...], horizon_s: float) -> tuple[float, float] | None:
    """Return future entry/exit times for a constant-velocity ray through a polygon."""
    speed2 = velocity[0] ** 2 + velocity[1] ** 2
    if speed2 < 1e-10 or len(polygon) < 3:
        return None
    # Collect ray/edge crossing times, then test intervals between crossings.
    crossings: list[float] = [0.0, horizon_s]
    x, y = position
    vx, vy = velocity
    for i, a in enumerate(polygon):
        b = polygon[(i + 1) % len(polygon)]
        ex, ey = b[0] - a[0], b[1] - a[1]
        det = vx * (-ey) - vy * (-ex)
        if abs(det) < 1e-12:
            continue
        dx, dy = a[0] - x, a[1] - y
        t = (dx * (-ey) - dy * (-ex)) / det
        segment_u = (vx * dy - vy * dx) / det
        if -1e-9 <= t <= horizon_s + 1e-9 and -1e-9 <= segment_u <= 1 + 1e-9:
            crossings.append(max(0.0, min(horizon_s, t)))
    crossings = sorted(set(round(t, 9) for t in crossings))
    intervals: list[tuple[float, float]] = []
    for start, end in zip(crossings, crossings[1:]):
        probe = (start + end) / 2
        if point_in_polygon((x + vx * probe, y + vy * probe), polygon):
            intervals.append((start, end))
    if point_in_polygon(position, polygon):
        intervals.insert(0, (0.0, crossings[1] if len(crossings) > 1 else 0.0))
    if not intervals:
        return None
    return max(0.0, intervals[0][0]), intervals[-1][1]


def valid_ttc(a: MotionTrack, b: MotionTrack, config: RiskConfig) -> float | None:
    """TTC for a calibrated, near-collinear closing pair only; otherwise null."""
    rx, ry = b.position[0] - a.position[0], b.position[1] - a.position[1]
    distance = math.hypot(rx, ry)
    if distance <= 1e-6:
        return 0.0
    cross_track = abs(rx * a.velocity[1] - ry * a.velocity[0]) / distance
    cross_track_b = abs(rx * b.velocity[1] - ry * b.velocity[0]) / distance
    if max(cross_track, cross_track_b) > config.collinear_tolerance_m:
        return None
    relative = (b.velocity[0] - a.velocity[0], b.velocity[1] - a.velocity[1])
    closing = -(rx * relative[0] + ry * relative[1]) / distance
    if closing < config.min_closing_speed_mps:
        return None
    return distance / closing


def classify_risk(interval_a: tuple[float, float], interval_b: tuple[float, float],
                  config: RiskConfig) -> tuple[str, float, list[str]]:
    overlap = max(0.0, min(interval_a[1], interval_b[1]) - max(interval_a[0], interval_b[0]))
    gap = max(0.0, max(interval_a[0], interval_b[0]) - min(interval_a[1], interval_b[1]))
    if overlap > 0:
        level = "HIGH" if min(interval_a[0], interval_b[0]) <= config.high_lookahead_s else "MEDIUM"
        reasons = ["SAME_CONFLICT_ZONE", "PREDICTED_OCCUPANCY_OVERLAP"]
    elif gap <= config.occupancy_margin_s:
        level, reasons = "MEDIUM", ["SAME_CONFLICT_ZONE", "PREDICTED_OCCUPANCY_GAP_WITHIN_MARGIN"]
    else:
        level, reasons = "LOW", ["SAME_CONFLICT_ZONE", "PREDICTED_OCCUPANCY_SEPARATED"]
    return level, overlap, reasons


class RiskEngine:
    """Convert calibrated perception snapshots into backend-ready risk events."""

    def __init__(self, calibration: CameraCalibration, zones: Iterable[ConflictZone],
                 config: RiskConfig = RiskConfig(), intersection_id: str = "safephase-demo-01"):
        self.calibration = calibration
        self.zones = tuple(z for z in zones if len(z.polygon_xy_m) >= 3)
        self.config = config
        self.intersection_id = intersection_id
        self.history: dict[str, list[tuple[float, float, float]]] = {}
        self.active_visits: dict[tuple[str, str], float] = {}
        self.completed_visits: dict[tuple[str, str], tuple[float, float]] = {}
        self.last_event_at: dict[tuple[str, str, str], float] = {}
        self.last_event_level: dict[tuple[str, str, str], str] = {}
        self.track_metadata: dict[str, tuple[str, float]] = {}
        self.reported_pet: set[tuple[str, str, str]] = set()
        self.event_counter = 0

    @classmethod
    def from_yaml(cls, path: str) -> "RiskEngine":
        with open(path, "r", encoding="utf-8") as handle:
            raw = yaml.safe_load(handle) or {}
        intersection = raw.get("intersection", {})
        cal = CameraCalibration.from_mapping(intersection.get("calibration", {}))
        zones = [ConflictZone(str(z["zone_id"]), tuple(tuple(map(float, p)) for p in z.get("polygon_xy_m", [])),
                              tuple(z.get("eligible_classes", ("person", "bicycle", "motorcycle", "car", "bus", "truck"))))
                 for z in intersection.get("conflict_zones", []) if z.get("configured", False)]
        policy = raw.get("risk_policy", {})
        config = RiskConfig(
            max_frame_age_s=float(policy.get("maximum_frame_age_seconds", .5)),
            prediction_horizon_s=float(policy.get("prediction_horizon_seconds", 4)),
            occupancy_margin_s=float(policy.get("occupancy_margin_seconds", .75)),
            high_lookahead_s=float(policy.get("high_lookahead_seconds", 1.5)),
            min_detection_confidence=float(policy.get("minimum_detection_confidence", .4)),
            min_track_observations=int(policy.get("minimum_track_observations", 5)),
            velocity_window_s=float(policy.get("velocity_window_seconds", 1)),
            max_speed_mps=float(policy.get("maximum_speed_mps", 25)),
            min_closing_speed_mps=float(policy.get("minimum_closing_speed_mps", .25)),
            collinear_tolerance_m=float(policy.get("ttc_collinear_tolerance_m", .5)),
            event_cooldown_s=float(policy.get("event_cooldown_seconds", 5)),
        )
        return cls(cal, zones, config, str(intersection.get("intersection_id", "safephase-demo-01")))

    def _motion_tracks(self, snapshot: dict[str, Any]) -> tuple[list[MotionTrack], list[dict[str, Any]]]:
        now = float(snapshot.get("frame_timestamp_s", -1))
        suppression: list[dict[str, Any]] = []
        tracks: list[MotionTrack] = []
        for item in snapshot.get("tracks", []):
            tid = str(item.get("track_id", ""))
            if not tid:
                continue
            reasons = []
            ts = float(item.get("timestamp_s", now))
            confidence = float(item.get("confidence", 0))
            if item.get("track_state") != "CONFIRMED": reasons.append("TRACK_NOT_CONFIRMED")
            if confidence < self.config.min_detection_confidence: reasons.append("LOW_DETECTION_CONFIDENCE")
            if now < 0 or ts > now + 1e-6 or now - ts > self.config.max_frame_age_s: reasons.append("STALE_OR_INVALID_TIMESTAMP")
            if not self.calibration.valid: reasons.append("CALIBRATION_NOT_VALID")
            if reasons:
                suppression.append({"track_id": tid, "reason_codes": reasons})
                continue
            try:
                position = self.calibration.to_ground(item["footpoint_px"])
            except (KeyError, TypeError, ValueError):
                suppression.append({"track_id": tid, "reason_codes": ["INVALID_IMAGE_POINT"]})
                continue
            points = self.history.setdefault(tid, [])
            if not points or ts > points[-1][0]:
                points.append((ts, position[0], position[1]))
            points[:] = [p for p in points if ts - p[0] <= self.config.velocity_window_s]
            observations = len(points)
            if observations < self.config.min_track_observations or len(points) < 2:
                suppression.append({"track_id": tid, "reason_codes": ["INSUFFICIENT_STABLE_MOTION_HISTORY"]})
                continue
            first, last = points[0], points[-1]
            dt = last[0] - first[0]
            if dt <= 0:
                suppression.append({"track_id": tid, "reason_codes": ["INVALID_TIMESTAMP_ORDER"]})
                continue
            velocity = ((last[1] - first[1]) / dt, (last[2] - first[2]) / dt)
            speed = math.hypot(*velocity)
            if not math.isfinite(speed) or speed > self.config.max_speed_mps:
                suppression.append({"track_id": tid, "reason_codes": ["IMPLAUSIBLE_MOTION_SPEED"]})
                continue
            tracks.append(MotionTrack(tid, str(item.get("class_name", "unknown")), confidence,
                                      "CONFIRMED", ts, position, velocity, observations, list(points)))
        return tracks, suppression

    def _update_visits(self, tracks: list[MotionTrack], snapshot: dict[str, Any]) -> None:
        snapshot_time = float(snapshot.get("frame_timestamp_s", -1))
        for track in tracks:
            self.track_metadata[track.track_id] = (track.class_name, track.confidence)
            for zone in self.zones:
                key = (track.track_id, zone.zone_id)
                inside = point_in_polygon(track.position, zone.polygon_xy_m)
                if inside and key not in self.active_visits:
                    self.active_visits[key] = track.timestamp_s
                elif not inside and key in self.active_visits:
                    self.completed_visits[key] = (self.active_visits.pop(key), track.timestamp_s)
        for item in snapshot.get("tracks", []):
            if item.get("track_state") == "LOST":
                tid = str(item.get("track_id"))
                for key in [k for k in self.active_visits if k[0] == tid]:
                    start = self.active_visits.pop(key)
                    self.completed_visits[key] = (start, float(item.get("timestamp_s", snapshot_time)))

    @staticmethod
    def post_encroachment_time(a: tuple[float, float], b: tuple[float, float]) -> float | None:
        # Occupancy intervals must be completed and sequential for PET to be defined.
        if a[1] <= b[0]: return b[0] - a[1]
        if b[1] <= a[0]: return a[0] - b[1]
        return None

    def process(self, snapshot: dict[str, Any], session_id: str = "session-local",
                source_id: str = "camera-01", timestamp_utc: str | None = None) -> dict[str, Any]:
        """Return risk events plus suppression diagnostics; never commands hardware."""
        now = float(snapshot.get("frame_timestamp_s", -1))
        motion, suppressed = self._motion_tracks(snapshot)
        self._update_visits(motion, snapshot)
        stamp = timestamp_utc or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        events: list[dict[str, Any]] = []
        for zone in self.zones:
            eligible = [t for t in motion if t.class_name in zone.eligible_classes]
            occupancy = {t.track_id: occupancy_interval(t.position, t.velocity, zone.polygon_xy_m,
                                                        self.config.prediction_horizon_s) for t in eligible}
            for i, a in enumerate(eligible):
                ia = occupancy[a.track_id]
                if ia is None: continue
                for b in eligible[i + 1:]:
                    ib = occupancy[b.track_id]
                    if ib is None: continue
                    level, overlap, reasons = classify_risk(ia, ib, self.config)
                    ttc = valid_ttc(a, b, self.config)
                    if ttc is not None: reasons.append("COLLINEAR_CLOSING_TTC_VALID")
                    pair_key = (zone.zone_id, *sorted((a.track_id, b.track_id)))
                    last = self.last_event_at.get(pair_key)
                    rank = {"LOW": 0, "MEDIUM": 1, "HIGH": 2}
                    if (last is not None and now - last < self.config.event_cooldown_s
                            and rank[level] <= rank[self.last_event_level[pair_key]]):
                        continue
                    self.last_event_at[pair_key] = now
                    self.last_event_level[pair_key] = level
                    self.event_counter += 1
                    pet_a = self.completed_visits.get((a.track_id, zone.zone_id))
                    pet_b = self.completed_visits.get((b.track_id, zone.zone_id))
                    pet = self.post_encroachment_time(pet_a, pet_b) if pet_a and pet_b else None
                    confidence = min(a.confidence, b.confidence) * min(1.0, min(a.observations, b.observations) / self.config.min_track_observations)
                    events.append({
                        "schema_version": "1.0",
                        "event_id": f"risk-{self.event_counter:06d}",
                        "session_id": session_id,
                        "source_id": source_id,
                        "timestamp_utc": stamp,
                        "video_time_s": max(0.0, now),
                        "conflict_zone_id": zone.zone_id,
                        "track_ids": [a.track_id, b.track_id],
                        "class_names": [a.class_name, b.class_name],
                        "risk_level": level,
                        "risk_confidence": round(max(0.0, min(1.0, confidence)), 4),
                        "reason_codes": reasons,
                        "occupancy_overlap_s": round(overlap, 4),
                        "occupancy_intervals_s": {a.track_id: list(ia), b.track_id: list(ib)},
                        "earliest_entry_s": round(min(ia[0], ib[0]), 4),
                        "ttc_s": round(ttc, 4) if ttc is not None else None,
                        "pet_s": round(pet, 4) if pet is not None else None,
                        "calibration_status": "VALID",
                    })
                    if len(events) >= self.config.max_events_per_snapshot: break
                if len(events) >= self.config.max_events_per_snapshot: break
        # Completed, sequential visits yield retrospective PET records.
        for zone in self.zones:
            visitors = [(tid, interval) for (tid, zid), interval in self.completed_visits.items() if zid == zone.zone_id]
            for i, (a_id, a_visit) in enumerate(visitors):
                for b_id, b_visit in visitors[i + 1:]:
                    pair_key = (zone.zone_id, *sorted((a_id, b_id)))
                    if pair_key in self.reported_pet:
                        continue
                    pet = self.post_encroachment_time(a_visit, b_visit)
                    if pet is None:
                        continue
                    self.reported_pet.add(pair_key)
                    self.event_counter += 1
                    a_meta = self.track_metadata.get(a_id, ("unknown", 0.0))
                    b_meta = self.track_metadata.get(b_id, ("unknown", 0.0))
                    events.append({
                        "schema_version": "1.0", "event_id": f"risk-{self.event_counter:06d}",
                        "session_id": session_id, "source_id": source_id, "timestamp_utc": stamp,
                        "video_time_s": max(0.0, now), "conflict_zone_id": zone.zone_id,
                        "track_ids": [a_id, b_id], "class_names": [a_meta[0], b_meta[0]],
                        "risk_level": "MEDIUM" if pet <= self.config.occupancy_margin_s else "LOW",
                        "risk_confidence": round(max(0.0, min(1.0, min(a_meta[1], b_meta[1]))), 4),
                        "reason_codes": ["SAME_CONFLICT_ZONE", "RETROSPECTIVE_PET_AVAILABLE"],
                        "occupancy_overlap_s": 0.0, "occupancy_intervals_s": {},
                        "earliest_entry_s": None, "ttc_s": None, "pet_s": round(pet, 4),
                        "calibration_status": "VALID",
                    })
        return {"schema_version": "1.0", "events": events, "suppressed_tracks": suppressed,
                "calibration_status": "VALID" if self.calibration.valid else self.calibration.status}
