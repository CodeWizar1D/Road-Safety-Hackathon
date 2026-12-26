import pytest

from safephase.risk import (
    CameraCalibration,
    ConflictZone,
    MotionTrack,
    RiskConfig,
    RiskEngine,
    classify_risk,
    occupancy_interval,
    valid_ttc,
)


def identity_calibration():
    points = [[0, 0], [10, 0], [10, 10], [0, 10]]
    return CameraCalibration.from_mapping({
        "status": "VALID",
        "image_points_px": points,
        "ground_points_m": points,
        "validation_image_points_px": [[5, 5]],
        "validation_ground_points_m": [[5, 5]],
        "max_reprojection_error_px": 0.01,
    })


def track(track_id, position, velocity):
    return MotionTrack(track_id, "car", 0.9, "CONFIRMED", 1.0, position, velocity, 5, [])


def test_calibration_maps_image_to_ground_and_requires_valid_status():
    calibration = identity_calibration()
    assert calibration.valid
    assert calibration.to_ground((4, 7)) == pytest.approx((4, 7))
    with pytest.raises(ValueError, match="not valid"):
        CameraCalibration.from_mapping({"status": "NOT_CONFIGURED"}).to_ground((1, 2))


def test_calibration_requires_independent_check_point_and_rejects_bad_fit():
    with pytest.raises(ValueError, match="separate validation pair"):
        CameraCalibration.from_mapping({
            "status": "VALID", "image_points_px": [[0, 0], [1, 0], [1, 1], [0, 1]],
            "ground_points_m": [[0, 0], [1, 0], [1, 1], [0, 1]],
            "validation_image_points_px": [], "validation_ground_points_m": [],
        })
    with pytest.raises(ValueError, match="reprojection error"):
        CameraCalibration.from_mapping({
            "status": "VALID",
            "image_points_px": [[0, 0], [10, 0], [10, 10], [0, 10]],
            "ground_points_m": [[0, 0], [10, 0], [10, 10], [0, 10]],
            "validation_image_points_px": [[5, 5]],
            "validation_ground_points_m": [[8, 5]],
            "max_reprojection_error_px": 0.001,
        })


def test_occupancy_intersects_zone_and_rejects_miss_or_stationary_track():
    zone = ((4, -1), (6, -1), (6, 1), (4, 1))
    assert occupancy_interval((0, 0), (2, 0), zone, 5) == pytest.approx((2, 3))
    assert occupancy_interval((0, 5), (2, 0), zone, 5) is None
    assert occupancy_interval((5, 0), (0, 0), zone, 5) is None


def test_ttc_only_for_valid_collinear_closing_motion():
    cfg = RiskConfig()
    assert valid_ttc(track("a", (0, 0), (3, 0)), track("b", (10, 0), (1, 0)), cfg) == pytest.approx(5)
    assert valid_ttc(track("a", (0, 0), (1, 0)), track("b", (10, 0), (3, 0)), cfg) is None
    assert valid_ttc(track("a", (0, 0), (1, 0)), track("b", (5, 5), (0, -1)), cfg) is None


def test_risk_classification_is_explainable_and_uses_occupancy_margin():
    cfg = RiskConfig(high_lookahead_s=1.5, occupancy_margin_s=0.75)
    assert classify_risk((1, 2), (1.2, 2.2), cfg) == (
        "HIGH", pytest.approx(0.8), ["SAME_CONFLICT_ZONE", "PREDICTED_OCCUPANCY_OVERLAP"])
    level, overlap, reasons = classify_risk((1, 2), (2.5, 3.5), cfg)
    assert level == "MEDIUM" and overlap == 0
    assert reasons[-1] == "PREDICTED_OCCUPANCY_GAP_WITHIN_MARGIN"
    assert classify_risk((1, 2), (3, 4), cfg)[0] == "LOW"


def test_pet_is_only_defined_for_completed_sequential_zone_visits():
    assert RiskEngine.post_encroachment_time((1.0, 2.0), (2.6, 3.0)) == pytest.approx(0.6)
    assert RiskEngine.post_encroachment_time((2.6, 3.0), (1.0, 2.0)) == pytest.approx(0.6)
    assert RiskEngine.post_encroachment_time((1.0, 2.5), (2.0, 3.0)) is None


def test_engine_suppresses_unconfigured_calibration_without_metric_event():
    engine = RiskEngine(CameraCalibration.from_mapping({"status": "NOT_CONFIGURED"}),
                        [ConflictZone("zone", ((0, 0), (1, 0), (1, 1), (0, 1)))])
    result = engine.process({"frame_timestamp_s": 1.0, "tracks": [{
        "track_id": "p1", "class_name": "person", "confidence": .99,
        "track_state": "CONFIRMED", "timestamp_s": 1.0, "footpoint_px": [10, 10],
    }]})
    assert result["events"] == []
    assert result["calibration_status"] == "NOT_CONFIGURED"
    assert "CALIBRATION_NOT_VALID" in result["suppressed_tracks"][0]["reason_codes"]


def test_engine_emits_backend_ready_event_after_stable_calibrated_motion():
    zone = ConflictZone("crossing", ((4, -1), (6, -1), (6, 1), (4, 1)))
    engine = RiskEngine(identity_calibration(), [zone], RiskConfig(min_track_observations=3,
                        velocity_window_s=1.0, high_lookahead_s=2.0))
    result = None
    for t in (0.0, 0.25, 0.5):
        result = engine.process({"frame_timestamp_s": t, "tracks": [
            {"track_id": "ped-1", "class_name": "person", "confidence": .9,
             "track_state": "CONFIRMED", "timestamp_s": t, "footpoint_px": [t * 2, 0]},
            {"track_id": "car-2", "class_name": "car", "confidence": .95,
             "track_state": "CONFIRMED", "timestamp_s": t, "footpoint_px": [10 - t * 2, 0]},
        ]}, session_id="test-session", source_id="test-camera", timestamp_utc="2026-01-01T00:00:00Z")
    assert len(result["events"]) == 1
    event = result["events"][0]
    assert event["risk_level"] == "HIGH"
    assert event["conflict_zone_id"] == "crossing"
    assert event["track_ids"] == ["ped-1", "car-2"]
    assert event["occupancy_intervals_s"]
    assert "PREDICTED_OCCUPANCY_OVERLAP" in event["reason_codes"]
    assert event["calibration_status"] == "VALID"
