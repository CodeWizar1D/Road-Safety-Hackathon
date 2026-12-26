# 09 - Integration Contract Between Project Modules

## 1. Current integration status

The root React/Vite dashboard polls the local FastAPI service for processing status, current tracks, risk-event history and device status. A threaded backend pipeline consumes Stage 1 snapshots in Stage 2 and stores events in SQLite; when hardware is explicitly enabled, valid MEDIUM/HIGH events reach the Stage 3 serial adapter. The dashboard does not render old synthetic simulation data, and it does not show a camera image. Example calibration/zones remain unconfigured and physical hardware is unverified.

## 2. Shared data rules

- Use JSON for HTTP API messages and UTF-8 JSON Lines over USB serial for the tabletop warning device.
- Include `schema_version: "1.0"` in every versioned message.
- Use unique session-scoped IDs for `event_id`, `message_id` and `track_id`.
- Video-relative timestamps use seconds from clip start. Wall-clock timestamps use ISO-8601 UTC.
- Pixel coordinates end in `_px`; ground-plane coordinates use `_m`; speed uses `_mps`.
- Missing or uncalibrated metric values are `null`, not zero.
- The frontend reads API data from the backend. It must not connect directly to an ESP32 or any road controller.

## 3. Perception to risk engine (implemented in-process)

The processing manager calls the Stage 2 engine directly for every Stage 1 frame snapshot. There is no public perception-snapshot ingestion route.

```json
{
  "schema_version": "1.0",
  "session_id": "session-demo-01",
  "source_id": "camera-01",
  "frame_id": 372,
  "frame_timestamp_s": 12.4,
  "capture_time_utc": "2026-12-26T12:30:12.400Z",
  "calibration_status": "NOT_CONFIGURED",
  "coordinate_system": "IMAGE_PIXELS",
  "tracks": [
    {
      "track_id": "P01",
      "class_name": "person",
      "confidence": 0.93,
      "bbox_xyxy": [100, 120, 150, 300],
      "footpoint_px": [125, 300],
      "ground_xy_m": null,
      "velocity_xy_mps": null,
      "track_state": "CONFIRMED"
    }
  ]
}
```

Until a fixed camera is calibrated, the risk engine must not infer real-world metres, speed or metric TTC from pixel displacement.

## 4. Risk engine to SQLite/API (implemented)

The processing manager stores each risk event in SQLite and exposes it through `GET /api/v1/risk/events` and `GET /api/v1/risk/events/{event_id}`.

```json
{
  "schema_version": "1.0",
  "event_id": "evt-0001",
  "session_id": "session-demo-01",
  "source_id": "camera-01",
  "timestamp_utc": "2026-12-26T12:30:12.500Z",
  "video_time_s": 12.5,
  "conflict_zone_id": "crossing-east",
  "track_ids": ["P01", "V12"],
  "class_names": ["person", "motorcycle"],
  "risk_level": "HIGH",
  "risk_confidence": 0.88,
  "reason_codes": ["SAME_CONFLICT_ZONE", "OCCUPANCY_INTERVAL_OVERLAP"],
  "occupancy_overlap_s": 0.42,
  "earliest_entry_s": 2.4,
  "ttc_s": null,
  "pet_s": null,
  "calibration_status": "VALID"
}
```

`risk_confidence` is a data-quality indicator, not a statistically calibrated crash probability. PET is a retrospective value and may be `null` until both road users have passed through the conflict area.

## 5. Python serial adapter to ESP32 warning device (implemented; physical verification pending)

Transport: USB serial, 115200 baud, one JSON object per line.

```json
{
  "schema_version": "1.0",
  "message_id": "cmd-0001",
  "event_id": "evt-0001",
  "state": "HIGH",
  "duration_ms": 3000
}
```

Expected acknowledgement:

```json
{
  "schema_version": "1.0",
  "message_id": "cmd-0001",
  "device_id": "esp32-warning-01",
  "status": "DISPLAY_ACTIVE",
  "state": "HIGH",
  "fault": null,
  "device_uptime_ms": 18420
}
```

`src/safephase/hardware.py` implements this serial contract and a mock transport. The processing manager and warning API call the adapter when hardware is explicitly enabled. Acknowledgement requires matching `message_id`, `device_id`, `state` and status. LOW events are log-only at the backend; eligible automatic warnings require MEDIUM/HIGH risk and are not sent when hardware is disabled. Physical firmware/device behavior remains unverified.

## 6. Implemented backend API

Implemented local API endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Backend health and subsystem readiness |
| POST | `/api/v1/processing/start` | Start local video path or webcam index |
| POST | `/api/v1/processing/stop` | Request worker stop |
| GET | `/api/v1/processing/status` | Processing lifecycle and current snapshot summary |
| GET | `/api/v1/detections` | Latest tracked observations and class counts |
| GET | `/api/v1/risk/events` | Recent persisted risk events |
| GET | `/api/v1/risk/events/{event_id}` | Event details and reason codes |
| POST | `/api/v1/warnings/commands` | Explicit CLEAR, or command matching a persisted risk event |
| GET | `/api/v1/devices` | Warning-device connection and last acknowledgement |
| GET | `/api/v1/devices/acknowledgements` | Persisted command acknowledgements and failures |

The React dashboard polls these routes. Interactive API documentation is available at `/docs`. No analytics/hotspot API, video upload, WebSocket or camera preview endpoint is implemented. No detections/events are fabricated when the API is unavailable.

## 7. Offline SUMO (optional future research)

No operational traffic-signal interface is part of this submission. If SUMO is later used for offline experiments, keep its messages and outputs in a separate simulation-only namespace and label them as simulated. Do not connect the risk engine to public traffic-signal hardware.

## 8. Failure-handling rules

- Stale or low-confidence perception data produces `UNKNOWN`, not a warning.
- Invalid or uncalibrated geometry blocks metric risk estimates.
- Expired or duplicate device commands are rejected.
- A missing hardware acknowledgement is reported as device-offline/unconfirmed; it is not treated as successful warning delivery.
- Backend or frontend failure must not cause any traffic-control action.
- No module in this project may send commands to public traffic signals or vehicles.

## 9. Contract validation checklist

- Validate each payload against its matching JSON Schema in `schemas/`.
- Reject missing IDs, invalid timestamps, unknown risk enums and out-of-range confidence values.
- Check that `null` metric values remain null until valid calibration is available.
- Verify that an ESP32 acknowledgement references the exact command `message_id`.
- Verify that dashboard labels distinguish backend-provided observations from unavailable data; legacy synthetic UI components are not rendered by the main app.
