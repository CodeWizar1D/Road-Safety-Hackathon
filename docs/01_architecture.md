# 01 - SafePhase AI System Architecture

## 1. Design objective

SafePhase AI is designed as a single-intersection advisory warning demonstrator for pedestrians and two-wheeler riders. It analyses a fixed-camera or permitted video feed, identifies road users, assesses whether their paths may enter a shared conflict zone at close times, and provides an explainable local warning. It does not control public traffic signals or vehicles.

**Current repository status:** Stage 1–4 code now includes a local perception runner, calibrated risk engine, optional ESP32 serial adapter, FastAPI/SQLite backend and a dashboard that polls the API. Calibration, zone data, real-video inference, GPU behavior and physical hardware remain unverified. Implementation status is tracked in `docs/implementation_status.md`.

## 2. Selected technical baseline

| Layer | Baseline | Responsibility |
|---|---|---|
| Runtime | Python >=3.11 (`pyproject.toml`) | AI and backend; report the interpreter actually tested |
| Video | OpenCV | Read and timestamp video frames |
| Detector | Ultralytics YOLO26n candidate | Detect supported road-user classes |
| Tracker | ByteTrack | Maintain temporary track IDs |
| Geometry | NumPy + OpenCV homography | Map image points to road-plane coordinates after calibration |
| Risk engine | Deterministic Python rules | Predict conflict-zone occupancy overlap and classify risk |
| Warning device | ESP32 status LED + optional buzzer firmware source | Tabletop advisory warning; no matrix support in current firmware |
| Backend | FastAPI + Pydantic + SQLite | Local processing controls, detections, events, hardware status and warning command API |
| Dashboard | Existing React/Vite app at repository root | Polls local backend; no fabricated detections/events and no video preview |
| Optional research | Eclipse SUMO | Offline experiments only; no public signal control |

## 3. Logical architecture

```mermaid
flowchart TD
    A[Permitted MP4 / fixed camera] --> B[OpenCV frame reader]
    B --> C[YOLO-family detector]
    C --> D[ByteTrack]
    D --> E[Track history and footpoints]
    E --> F[Ground-plane mapping after calibration]
    F --> G[Approach and conflict-zone association]
    G --> H[Time-to-zone and occupancy intervals]
    H --> I[Quality gates and risk rules]
    I --> J[Explainable risk event]
    J --> K[Local advisory warning command]
    K --> L[ESP32 tabletop LED / buzzer]
    J --> M[FastAPI event store]
    L --> M
    M --> N[React dashboard]
    O[Optional offline SUMO study] -. separate research only .-> P[Scenario metrics]
```

The optional SUMO study is not in the operational warning path. The main dashboard uses API data. Older synthetic components remain in the repository but are no longer rendered by the main app.

## 4. Runtime sequence (implemented code path; real-media validation pending)

1. `VideoSource` reads a frame and records frame index and source timestamp.
2. The detector returns supported road-user classes, confidence and bounding boxes.
3. The tracker associates detections across adjacent frames and assigns temporary IDs.
4. A bottom-centre footpoint is calculated for each tracked road user.
5. If camera calibration is valid, the footpoint and track history are mapped into the road plane. Without calibration, keep pixel coordinates only.
6. The geometry module associates the track with configured approaches and conflict zones.
7. The risk engine estimates time-to-zone and predicted occupancy intervals. TTC is used only where the relative-motion assumptions apply. PET is recorded retrospectively after both road users have traversed the conflict area.
8. Quality gates suppress metric risk decisions when calibration, freshness, track confidence or geometry is insufficient.
9. The Stage 4 manager stores events and sends only MEDIUM/HIGH events to an enabled Stage 3 serial adapter; LOW events remain logged without automatic hardware dispatch.
10. Matching device acknowledgements or delivery failures are stored and exposed to the dashboard.

## 5. Risk data-quality gates

Return `UNKNOWN` and do not issue an automatic warning when a required input is stale, unconfirmed, uncalibrated, implausible or not associated with a configured conflict zone. Missing metric values remain `null`; they are never treated as zero. A detector confidence score is not a crash probability.

## 6. Current dashboard behavior

The main Vite dashboard polls `/api/v1/health`, processing status, detections, risk history and device status. It provides local source start/stop controls. It shows unavailable states when the backend is offline and does not claim a live annotated video preview. Legacy synthetic UI files remain but are not rendered by `src/App.jsx`.

## 7. Failure handling

| Failure | Required behavior |
|---|---|
| Camera/video unavailable | Stop perception and show source unavailable |
| Stale or lost track | Do not extrapolate stale movement |
| Calibration missing/invalid | Keep pixel-space visualization; suppress metric speed/TTC and automatic warning |
| Conflict zone unknown | Return `UNKNOWN`; no automatic warning |
| Risk data too old | Expire the candidate event |
| ESP32 disconnected | Record device offline; do not claim the warning was delivered |
| Backend unavailable | Keep local processing isolated; log locally if implemented; do not imply persistence |
| Optional SUMO unavailable | Skip the offline experiment; no effect on advisory-warning scope |

## 8. Safety and privacy boundaries

- The warning unit is a low-voltage tabletop demonstrator, not a certified roadside sign.
- No public traffic signal or vehicle is controlled.
- No face recognition or number-plate recognition is in scope.
- Obtain permission for video recording; blur identifying details in shared clips where practical.
- Do not publish raw private CCTV footage, credentials, camera URLs, model weights or local homography files.
- Real deployment would require road-authority approval, traffic-engineering review, privacy assessment and controlled validation.
