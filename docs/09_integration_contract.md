# 09 - Integration Contract Between Project Modules

## 1. Current integration status

The repository currently contains a React/Vite dashboard driven by the local `src/sim.js` browser simulation. It does not currently receive a FastAPI feed, live camera detections, YOLO/ByteTrack tracks, ESP32 acknowledgements or SUMO messages. The contracts below define the intended interfaces for future implementation; they are not evidence that those services exist.

## 2. Shared data rules

- Use JSON for HTTP API messages and UTF-8 JSON Lines over USB serial for the tabletop warning device.
- Include `schema_version: "1.0"` in every versioned message.
- Use unique session-scoped IDs for `event_id`, `message_id` and `track_id`.
- Video-relative timestamps use seconds from clip start. Wall-clock timestamps use ISO-8601 UTC.
- Pixel coordinates end in `_px`; ground-plane coordinates use `_m`; speed uses `_mps`.
- Missing or uncalibrated metric values are `null`, not zero.
- The frontend reads future API data from the backend. It must not connect directly to an ESP32 or any road controller.

## 3. Perception to risk engine (planned)

Proposed internal interface: `POST /api/v1/perception/snapshots`.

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

## 4. Risk engine to backend (planned)

Proposed interface: `POST /api/v1/risk/events`.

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

## 5. Backend to ESP32 warning device (planned)

Transport: USB serial, 115200 baud, one JSON object per line.

```json
{
  "schema_version": "1.0",
  "message_id": "cmd-0001",
  "event_id": "evt-0001",
  "command": "DISPLAY_WARNING",
  "risk_level": "HIGH",
  "approach": "NORTH",
  "display_text": "SLOW DOWN",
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
  "fault": null,
  "device_uptime_ms": 18420
}
```

The backend must show a warning as device-acknowledged only after receiving a matching acknowledgement. The current dashboard's LED panel is a browser simulation and does not send this serial message.

## 6. Backend to dashboard (planned)

Proposed read-only API endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/health` | Backend health and subsystem readiness |
| GET | `/api/v1/events` | Recent warning/conflict events |
| GET | `/api/v1/events/{event_id}` | Event details and reason codes |
| GET | `/api/v1/devices` | Warning-device connection and last acknowledgement |
| GET | `/api/v1/analytics/summary` | Summary derived from stored events |
| GET | `/api/v1/analytics/hotspots` | Aggregated conflict zones |

The React dashboard may later poll these endpoints or subscribe through a WebSocket. Do not display sample values as measured field data. The current frontend uses hard-coded synthetic simulation data.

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
- Verify that dashboard labels distinguish live data, browser simulation and sample analytics.
