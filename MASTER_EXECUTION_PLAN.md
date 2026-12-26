# SafePhase AI - Master Execution Plan

## Project objective

Build a single-intersection advisory demonstrator that analyses permitted road video, identifies pedestrian/two-wheeler conflict situations and records explainable risk events. The repository now contains Stage 1–4 source integration. The system does not control public traffic signals, vehicles or public infrastructure.

## Selected technical baseline

- Python >=3.11 according to `pyproject.toml`; the tested interpreter version must be reported from the actual run.
- OpenCV for video ingestion and annotation.
- Ultralytics YOLO26n as the initial detector candidate, subject to compatibility and licence review.
- ByteTrack for temporary multi-object tracking IDs.
- NumPy/OpenCV for coordinate transforms after fixed-camera calibration.
- A deterministic risk engine using conflict-zone occupancy overlap, TTC only where its assumptions are valid, and PET retrospectively.
- ESP32 + LED matrix as a low-voltage tabletop warning reference build; actual hardware/firmware must be verified before claiming it works.
- FastAPI + SQLite local backend, connected to perception, risk and optional serial warning adapter.
- React/Vite dashboard at repository root, polling backend APIs and showing unavailable states when data is absent.
- SUMO is optional offline research only. It is not an operational product component and no public traffic signal is controlled.

## Completed implementation stages

### Stage 1 — Perception

Local OpenCV video/webcam input, YOLO detection, ByteTrack IDs, track histories, annotated output and configurable thresholds are implemented. Runtime inference depends on installed packages and weights and has not been validated for road-user accuracy on project footage.

### Stage 2 — Risk analysis

Calibration mapping checks, configurable conflict zones, occupancy estimates, gated TTC/PET analysis, LOW/MEDIUM/HIGH classification and explainable event output are implemented. Example calibration/zones are unconfigured; no physical measurements or safety thresholds are claimed.

### Stage 3 — Advisory hardware

Configurable ESP32 firmware source and Python USB-serial adapter are implemented, including JSON-line validation, acknowledgement matching, timeouts, cooldown/reset and mock transport tests. Physical compilation, flashing, wiring and operation remain unverified. Hardware is disabled by default.

### Stage 4 — Backend/dashboard integration

FastAPI and SQLite expose health/readiness, processing lifecycle, detections, risk events and device/acknowledgement state. The processing manager connects perception to risk and eligible MEDIUM/HIGH events to the optional adapter. The dashboard polls the backend and avoids fabricated live detections/events. Successful inference on authorized road video remains unverified.

## Remaining work — validated perception and risk evaluation

Run the implemented detector on permitted, representative clips; review class-specific misses, false positives, tracker continuity and runtime behavior. Report test conditions and limitations. The pretrained COCO model does not provide a dedicated auto-rickshaw class.

**Exit condition:** detections and per-frame structured output are saved for a permissioned sample clip.

## Remaining work — calibration and event evaluation

Provide independent measured calibration and conflict-zone polygons for a selected camera. Compare predicted events against reviewed labels and record false positives, misses and uncertainty. Keep metric output unavailable unless calibration validates.

## Remaining work — physical warning device

On a known ESP32 board, compile/flash the supplied firmware, confirm wiring and pin configuration, then test valid/invalid commands, cooldown, acknowledgement, timeout and disconnect on a low-voltage tabletop setup. Do not connect to roadside infrastructure.

## Stage 6 - Optional offline traffic simulation

SUMO may be used as an independent research tool to examine pedestrian waiting times and hypothetical timing scenarios. This is optional future work, not part of the current public-facing product claim. It must not be connected to a public signal controller.

**Exit condition if pursued:** all outputs are labelled as simulated; scenario files, seeds and assumptions are recorded; no public signal or vehicle is controlled.

## Remaining work — testing and packaging

Re-run automated tests/build from a clean environment and perform authorized real-video, physical ESP32 and field-independent validation where available. Report failures and exact environment. Do not infer field safety from unit tests.

**Exit condition:** reproducible test report with dataset description, configuration, metrics and evidence.

## Submission deliverables

- Idea submission and pitch deck: placed in `submission/`; the current combined repository includes the Card 01 idea PDF and the team pitch deck.
- Website: current Vite source remains at repository root and is included.
- Demo video: preparation script/checklist are present; a confirmed recorded demo is not included. Record a genuine maximum-two-minute video if required and label any mock, simulation or unverified hardware clearly.

## Demo video production with AI assistance

The maximum duration is two minutes. Use genuine screen recording for the actual dashboard and any real detector output; record the physical LED prototype with a phone camera if it has been assembled. AI generation may be used for a short illustrative opening, voice cleanup, captions and editing assistance. Generated road scenes must be labelled as illustrations/reenactments and must not be passed off as real CCTV or an actual accident. Do not use generated visuals to fake detections, hardware activation or test metrics.

Suggested workflow:

1. Create a 6-8 second illustrative opening with an AI video generator showing a generic Indian intersection without identifiable people or number plates.
2. Record the actual browser dashboard with OBS Studio or Windows screen recording; show API data only when it is genuinely available and label unavailable states.
3. Record real hardware activation only after the ESP32 device has been assembled and tested. Otherwise show a clearly labelled wiring/model illustration, not a claimed hardware result.
4. Do not show SUMO as an implemented integration. If an offline SUMO study is later built, label it SIMULATION.
5. Record narration in a quiet room; use AI audio cleanup only to improve clarity.
6. Assemble and caption the clips in a video editor. Keep the export at or below 120 seconds.
7. Review every statement against the repository's implementation-status table before sharing.

## Team interfaces

The research/document teammate provides official evidence, the Idea PDF and pitch deck. The website teammate owns the dashboard UI and provides API requirements. The technical lead maintains the AI/risk/hardware/backend interface and integration. All team members review final claims for consistency.
