# SafePhase AI — Master Execution Plan

## Project objective

This plan contains early-stage planning material. The current repository has Stage 1–4 code integration for detection/tracking, calibrated-geometry risk analysis, optional advisory ESP32 warnings, FastAPI/SQLite and an API-driven dashboard. SUMO phase requests are not implemented; SUMO remains optional offline research only. See `implementation_status.md` for current evidence and limitations.

## Chosen baseline

- Python 3.11.
- YOLO26n + ByteTrack.
- OpenCV and NumPy.
- FastAPI + Pydantic + SQLite.
- ESP32-DevKitC V4-compatible board + MAX7219 8x32 matrix + 74AHCT125.
- Eclipse SUMO 1.29.x + matching TraCI.
- React/Vite dashboard from the website teammate.

## Stage 1 — Project setup

Create the repository structure shown in `README.md`, add Python virtual environment, install dependencies, add the schemas and reference intersection configuration, and make the initial Git commit. Keep large/private video and model files out of Git.

**Exit condition:** Python imports succeed; configuration parses; schema JSON validates; Git repository is clean and reproducible.

## Stage 2 — Detection

Run YOLO26n on a permitted test clip. Filter COCO classes 0, 1, 2, 3, 5 and 7. Save detections and annotated video. Review pedestrian and motorcycle false positives/misses.

**Exit condition:** detections visible and per-frame structured output saved.

## Stage 3 — Tracking

Use ByteTrack, maintain temporary IDs and 2-second track histories, derive bottom-centre footpoints and mark lost/stale tracks.

**Exit condition:** tracking IDs/paths visible and stale tracks are not extrapolated.

## Stage 4 — Calibration and risk engine

Mark one intersection's approaches and conflict polygons. Calibrate the fixed camera using measured ground-plane points. Estimate path-aligned speed, time-to-zone and occupancy intervals. Run quality gates and classify NORMAL/ELEVATED/HIGH/CRITICAL/UNKNOWN using the configured demo thresholds.

**Exit condition:** labelled test clip produces traceable event JSON; missing calibration suppresses metric actions.

## Stage 5 — ESP32 warning device

Build the low-voltage reference hardware. Implement JSONL serial parsing, message ID validation, duration expiry, display activation and acknowledgement.

**Exit condition:** a real command from the risk/backend process activates the display and a matching acknowledgement is recorded.

## Stage 6 — SUMO signal simulation

Build one four-way junction with a pedestrian crossing. Define a baseline phase program with vehicle green, yellow, all-red, pedestrian walk, pedestrian clearance and all-red. Implement a request queue that respects minimum green and never skips clearance phases.

**Exit condition:** queued, accepted, rejected and executed request paths are demonstrated; prohibited phase transitions remain zero in the test suite.

## Stage 7 — Backend and storage

Implement FastAPI endpoints in `docs/09_integration_contract.md`, validate incoming payloads with Pydantic/JSON Schema, persist events and linked actions to SQLite, and expose health/status APIs.

**Exit condition:** a single event ID can be followed through risk event, warning command, device acknowledgement and signal response.

## Stage 8 — Website integration

The website teammate supplies the React/Vite frontend in `frontend/`. Configure its API base URL as `http://127.0.0.1:8000`. The frontend consumes the backend; it does not connect directly to ESP32 or SUMO.

**Exit condition:** dashboard displays genuine backend events and subsystem statuses, not just mock data.

## Stage 9 — Testing

Run the test cases in `docs/07_test_plan.md`, including invalid calibration, stale tracks, false-nearby cases, duplicate requests, device disconnect and unsafe signal phase requests. Record failures as well as passes.

**Exit condition:** reproducible test report with dataset description, configuration and evidence.

## Stage 10 — PoC documentation and ZIP

Update README with implemented/simulated/not-implemented status. Record exact package versions, checkpoint hash, run commands, hardware purchases and measurements. Exclude raw private footage, credentials, virtual environments and caches. ZIP the complete reproducible source repository.

**Exit condition:** a teammate can extract the ZIP, install dependencies and run the documented demonstration on a second machine.

## Stage 11 — Combine other teammate deliverables

- Idea document and pitch deck: place final PDF exports in `submission/`; keep editable source files in the team's shared drive or a separate source folder.
- Website: place complete frontend source in `frontend/`, including package manifest, lock file, `.env.example`, assets and setup instructions.
- Demo video: store the final MP4 in Google Drive; add its real view link to README. The video must show the real working prototype and label simulation clearly.

## Demo video production with AI assistance

The maximum duration is two minutes. Use a genuine screen recording for detector output, risk event, ESP32 response, SUMO response and dashboard. AI generation may be used for a short illustrative opening, voice cleanup, captions and editing assistance. Any generated road scene must be labelled as an illustration/reenactment and must not be passed off as real CCTV or a real accident. Do not use generated visuals to fake model boxes, device activation, signal changes or test metrics.

Suggested tool workflow:

1. Create a 6–8 second illustrative opening with an AI video generator using a prompt that depicts a generic Indian intersection without recognizable people or number plates.
2. Capture the real application with OBS Studio or the built-in Windows screen recorder.
3. Record the physical LED display with a phone camera.
4. Capture SUMO GUI and show an on-screen `SIMULATION` label.
5. Record narration in a quiet room; use an AI audio-cleanup tool only to improve clarity.
6. Assemble and caption the clips in a video editor. Keep total exported duration at or below 120 seconds.
7. Review the final video against the recording checklist before sharing.

## Team interfaces

The research/document teammate provides official evidence, the Idea PDF and pitch deck. The website teammate provides the frontend and API requirements. The technical lead maintains the API contract and integrates all modules. All team members review the final claims for consistency.
