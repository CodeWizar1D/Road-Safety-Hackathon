# 01 - SafePhase AI System Architecture

## 1. Design objective

SafePhase AI is designed as a single-intersection advisory warning demonstrator for pedestrians and two-wheeler riders. It analyses a fixed-camera or permitted video feed, identifies road users, assesses whether their paths may enter a shared conflict zone at close times, and provides an explainable local warning. It does not control public traffic signals or vehicles.

**Current repository status:** the included React/Vite dashboard is a browser-side synthetic simulation. It is not connected to a live camera, YOLO inference, ESP32 firmware, FastAPI or SUMO. The architecture below describes the proposed technical pipeline; implementation status is tracked in `docs/implementation_status.md`.

## 2. Selected technical baseline

| Layer | Baseline | Responsibility |
|---|---|---|
| Runtime | Python 3.11 | Planned AI and backend services |
| Video | OpenCV | Read and timestamp video frames |
| Detector | Ultralytics YOLO26n candidate | Detect supported road-user classes |
| Tracker | ByteTrack | Maintain temporary track IDs |
| Geometry | NumPy + OpenCV homography | Map image points to road-plane coordinates after calibration |
| Risk engine | Deterministic Python rules | Predict conflict-zone occupancy overlap and classify risk |
| Warning device | ESP32 + MAX7219 matrix reference build | Tabletop advisory warning |
| Backend | FastAPI + Pydantic + SQLite | Planned event validation, persistence and API |
| Dashboard | Existing React/Vite app at repository root | Currently renders synthetic browser simulation; later may consume backend API |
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

The optional SUMO study is not in the operational warning path. The current website uses its own local JavaScript simulation and does not run this diagram's AI/backend/device modules.

## 4. Runtime sequence (planned AI pipeline)

1. `VideoSource` reads a frame and records frame index and source timestamp.
2. The detector returns supported road-user classes, confidence and bounding boxes.
3. The tracker associates detections across adjacent frames and assigns temporary IDs.
4. A bottom-centre footpoint is calculated for each tracked road user.
5. If camera calibration is valid, the footpoint and track history are mapped into the road plane. Without calibration, keep pixel coordinates only.
6. The geometry module associates the track with configured approaches and conflict zones.
7. The risk engine estimates time-to-zone and predicted occupancy intervals. TTC is used only where the relative-motion assumptions apply. PET is recorded retrospectively after both road users have traversed the conflict area.
8. Quality gates suppress metric risk decisions when calibration, freshness, track confidence or geometry is insufficient.
9. An eligible HIGH/CRITICAL event may create a short-lived advisory command for the tabletop warning device.
10. The event and device acknowledgement (if received) are recorded for display and review.

## 5. Risk data-quality gates

Return `UNKNOWN` and do not issue an automatic warning when a required input is stale, unconfirmed, uncalibrated, implausible or not associated with a configured conflict zone. Missing metric values remain `null`; they are never treated as zero. A detector confidence score is not a crash probability.

## 6. Current dashboard behavior

The current Vite dashboard:

- creates synthetic road users in `src/sim.js`;
- animates a four-way intersection in `src/components/IntersectionView.jsx`;
- displays simulated risk, warning previews and illustrative phase information;
- records synthetic demo events in an in-memory session;
- displays hard-coded sample analytics in `src/components/Analytics.jsx`.

It is useful for explaining the planned interaction and recording an honest interface demo. It is not a real detector, live camera, physical LED or SUMO display. The UI labels were updated to make this distinction explicit.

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
