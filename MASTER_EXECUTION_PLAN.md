# SafePhase AI - Master Execution Plan

## Project objective

Build a single-intersection demonstrator that analyses permitted road video, identifies pedestrian/two-wheeler conflict situations and produces explainable local advisory warnings. The project does not control public traffic signals or vehicles. The current repository includes a browser-side synthetic dashboard simulation; the real video/AI/backend/hardware pipeline is the planned implementation work.

## Selected technical baseline

- Python 3.11 for the planned AI and backend services.
- OpenCV for video ingestion and annotation.
- Ultralytics YOLO26n as the initial detector candidate, subject to compatibility and licence review.
- ByteTrack for temporary multi-object tracking IDs.
- NumPy/OpenCV for coordinate transforms after fixed-camera calibration.
- A deterministic risk engine using conflict-zone occupancy overlap, TTC only where its assumptions are valid, and PET retrospectively.
- ESP32 + LED matrix as a low-voltage tabletop warning reference build; actual hardware/firmware must be verified before claiming it works.
- FastAPI + SQLite as the planned backend interface.
- Existing React/Vite dashboard at repository root; it currently uses synthetic browser simulation data.
- SUMO is optional offline research only. It is not an operational product component and no public traffic signal is controlled.

## Stage 1 - Project setup

Use the repository root, preserve the existing Git history, install the Node dependencies for the current dashboard, create a Python virtual environment for later AI/backend work, validate configuration and JSON schemas, and make a clean initial commit. Keep large/private video and model files out of Git.

**Exit condition:** the dashboard starts with `npm ci` and `npm run dev`; configuration parses; schema JSON validates; local secrets and private data are excluded.

## Stage 2 - Detection

Run the selected YOLO-family detector on a permitted test clip. Start with supported COCO labels for person, bicycle, car, motorcycle, bus and truck. Save detections and annotated video. Review pedestrian and motorcycle misses and false positives. The pretrained COCO model does not provide a dedicated auto-rickshaw class.

**Exit condition:** detections and per-frame structured output are saved for a permissioned sample clip.

## Stage 3 - Tracking

Use ByteTrack, maintain temporary IDs and short track histories, derive bottom-centre footpoints and mark stale/lost tracks. Do not extrapolate unreliable tracks.

**Exit condition:** IDs and paths are visible on a labelled clip; ID switches and track breaks are reviewed.

## Stage 4 - Calibration and risk engine

Mark one intersection's approaches and conflict polygons. Calibrate the fixed camera using measured road-plane points before computing metres or m/s. Estimate time-to-zone and occupancy intervals. Apply data-quality gates and classify NORMAL/ELEVATED/HIGH/CRITICAL/UNKNOWN using documented demonstration thresholds.

**Exit condition:** a labelled clip produces traceable risk-event JSON; missing calibration suppresses metric risk estimates and automatic warning commands.

## Stage 5 - Local warning demonstrator

Build the low-voltage tabletop reference hardware. Implement JSONL serial parsing, message-ID validation, duration expiry, display activation and device acknowledgement. Keep the device physically separate from roadside or mains-powered equipment.

**Exit condition:** a real test command from the local application activates the tabletop display and a matching acknowledgement is recorded.

## Stage 6 - Optional offline traffic simulation

SUMO may be used as an independent research tool to examine pedestrian waiting times and hypothetical timing scenarios. This is optional future work, not part of the current public-facing product claim. It must not be connected to a public signal controller.

**Exit condition if pursued:** all outputs are labelled as simulated; scenario files, seeds and assumptions are recorded; no public signal or vehicle is controlled.

## Stage 7 - Backend and storage

Implement FastAPI endpoints from `docs/09_integration_contract.md`, validate payloads with Pydantic/JSON Schema, persist events to SQLite and expose health/status/event APIs. Device acknowledgements must be distinguished from commands sent.

**Exit condition:** a test event can be followed through API receipt, event storage and device acknowledgement when real test hardware is connected.

## Stage 8 - Website integration

The current React/Vite website is at the repository root (`src/`, `index.html`, `package.json`). It currently runs a local synthetic simulation. Once the backend is implemented, the website teammate can connect the dashboard to the backend using the agreed API contract. The frontend must not connect directly to ESP32 or any road controller.

**Exit condition:** the dashboard clearly distinguishes sample/simulated values from backend-fed events and device status.

## Stage 9 - Testing

Run the tests in `docs/07_test_plan.md`: detection, tracking, calibration, conflict-event detection, warning latency, false alerts, device disconnect and data-quality failure handling. Signal-specific tests apply only if the optional offline SUMO experiment is actually built. Record failures as well as passes.

**Exit condition:** reproducible test report with dataset description, configuration, metrics and evidence.

## Stage 10 - PoC documentation and ZIP

Update the README with implemented/simulated/designed status. Record exact package versions, checkpoint hash, run commands, actual hardware purchases and measured values. Exclude raw private footage, credentials, virtual environments and caches. Package the complete source repository.

**Exit condition:** a teammate can extract the repository, install dependencies and run the documented demonstrator on a second machine.

## Stage 11 - Combine team deliverables

- Idea submission and pitch deck: placed in `submission/`; the current combined repository includes the Card 01 idea PDF and the team pitch deck.
- Website: current Vite source remains at repository root and is included.
- Demo video: record a maximum-two-minute video after the working prototype is ready. Add the real video link to the README or submission folder after uploading it with view access.

## Demo video production with AI assistance

The maximum duration is two minutes. Use genuine screen recording for the actual dashboard and any real detector output; record the physical LED prototype with a phone camera if it has been assembled. AI generation may be used for a short illustrative opening, voice cleanup, captions and editing assistance. Generated road scenes must be labelled as illustrations/reenactments and must not be passed off as real CCTV or an actual accident. Do not use generated visuals to fake detections, hardware activation or test metrics.

Suggested workflow:

1. Create a 6-8 second illustrative opening with an AI video generator showing a generic Indian intersection without identifiable people or number plates.
2. Record the actual browser dashboard with OBS Studio or Windows screen recording; visibly label the current browser simulation as a simulation.
3. Record real hardware activation only after the ESP32 device has been assembled and tested. Otherwise show a clearly labelled wiring/model illustration, not a claimed hardware result.
4. Capture any SUMO scene only if the team actually builds and runs an offline SUMO scenario; label it SIMULATION.
5. Record narration in a quiet room; use AI audio cleanup only to improve clarity.
6. Assemble and caption the clips in a video editor. Keep the export at or below 120 seconds.
7. Review every statement against the repository's implementation-status table before sharing.

## Team interfaces

The research/document teammate provides official evidence, the Idea PDF and pitch deck. The website teammate owns the dashboard UI and provides API requirements. The technical lead maintains the AI/risk/hardware/backend interface and integration. All team members review final claims for consistency.
