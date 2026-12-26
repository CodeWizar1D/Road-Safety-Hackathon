# SafePhase AI

**Predict. Protect. Coordinate.**  
Road Safety Hackathon 2027 | Theme 02: Protecting Two-Wheeler Riders and Pedestrians  
Team: **Quantum Forge**

SafePhase AI is a proposed low-cost, camera-based road-user conflict warning demonstrator for a single mixed-traffic intersection. Its intended flow is to observe permitted video, detect and track road users, assess whether their paths may enter the same conflict zone at similar times, and issue an explainable local advisory warning. The system does **not** control public traffic signals or vehicles.

> **Current repository status:** Stages 1–4 include the local YOLO/ByteTrack runner, calibration-gated risk engine, ESP32 serial adapter/firmware source, FastAPI/SQLite backend and API-driven React dashboard. Hardware is disabled by default; example calibration and conflict zones are intentionally unconfigured. Model accuracy on project footage, GPU operation and physical ESP32 operation are unverified. No road-safety accuracy is claimed.

## What is included

- React 19 + Vite dashboard polling backend status, current tracked observations, risk history and device status; no fabricated detections/events are shown when unavailable.
- Stage 1 Python perception runner in `src/safephase/perception.py` using YOLO and persistent ByteTrack tracking.
- Stage 2 local risk engine in `src/safephase/risk.py` with calibration gates and configurable conflict zones.
- Stage 3 advisory serial adapter in `src/safephase/hardware.py` and configurable ESP32 LED/optional buzzer firmware under `hardware/esp32_warning/`.
- Stage 4 FastAPI API, threaded processing manager and SQLite persistence under `src/safephase/api/`.
- Technical architecture, AI-perception, risk-engine, hardware, safety, setup, testing, dataset and integration documentation under `docs/`.
- JSON interface schemas under `schemas/` and example configuration under `config/`.
- ESP32 tabletop wiring reference under `hardware/`.
- SUMO offline research/simulation notes under `simulation/`. No SUMO network or live signal controller integration is included.
- Required Card 01 Idea Submission PDF and its editable Markdown source under `submission/`.
- Team pitch deck under `submission/`.
- Two-minute demo script and recording checklist under `demo/`.

## Run the backend

From PowerShell in the repository root, create the Python environment and install the package:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
Copy-Item config/.env.example .env
```

The example environment keeps hardware disabled. The intersection example also leaves calibration and zone polygons unconfigured, so the risk engine will suppress metric events until real measured configuration is supplied.

Run the backend:

```powershell
uvicorn safephase.api.main:app --app-dir src --host 127.0.0.1 --port 8000 --reload --env-file .env
```

Open the API status at `http://127.0.0.1:8000/api/v1/health` and interactive API documentation at `http://127.0.0.1:8000/docs`.

Start a source through the dashboard or API. `source` may be a local video path or a webcam index such as `0`. Video paths refer to files accessible to the backend process; video upload is not implemented. The first YOLO run may download the configured checkpoint.

## Run the dashboard

In a second PowerShell window, from the repository root:

```powershell
npm ci
npm run dev
```

Open the Vite URL (normally `http://localhost:5173/Road-Safety-Hackathon/`). The dashboard polls the local API and shows empty/unavailable states when the backend has no current data. Its signal section remains clearly labeled as unconnected; SUMO is not part of the processing pipeline. Check the health endpoint's `readiness` fields before starting inference: they report missing perception dependencies, model configuration and whether calibrated metric risk is available.

To create a production build:

```powershell
npm run build
npm run preview
```

Set `VITE_API_BASE_URL` in the environment if the backend uses a different address; local development defaults to `http://127.0.0.1:8000`.

## Run Stage 1 perception

Create/activate a Python 3.11+ environment and install `requirements.txt`. This requirement does not assert that a particular Python minor version was tested. Use the example model configuration or make a private copy to change the confidence threshold and device. `device: auto` selects CUDA when PyTorch reports it available and falls back to CPU.

```powershell
python -m pip install -r requirements.txt
python -m pip install -e .
safephase-perception --source data/samples/intersection-demo.mp4 --config config/model.example.yaml --output outputs/annotated.mp4 --jsonl outputs/perception.jsonl
```

For a webcam, use `--source 0`. The first run may download the configured YOLO checkpoint. Use only permitted video. Outputs are local and ignored by Git. The standalone CLI reports image-space tracks. Ground-plane position and metric velocity remain unavailable without valid calibration. The integrated backend additionally passes Stage 1 snapshots to the Stage 2 risk engine and can dispatch eligible MEDIUM/HIGH events to the optional advisory device.

## Run the full test suite

Install the test clients, then run all Stage 1–4 Python tests:

```powershell
python -m pip install pytest httpx
python -m pytest
npm run build
```

The serial tests use a mock device. To enable a physical serial port, set `HARDWARE_ENABLED=true` in the local `.env`, configure `config/hardware.example.yaml`, choose firmware GPIOs for the exact board, and follow `hardware/README.md`. No physical operation is claimed until tested.

## Repository map

```text
Road-Safety-Hackathon/
├── .github/workflows/       # GitHub Pages build/deploy workflow
├── src/                     # React dashboard and safephase Python packages
│   └── components/
├── docs/                    # Technical documentation
├── config/                  # Example intersection/model configuration
├── schemas/                 # JSON message contracts
├── hardware/                # ESP32 tabletop wiring reference
├── simulation/              # Offline SUMO research notes
├── backend/                 # Existing backend planning notes
├── data/                    # Dataset handling notes; no private video included
├── tests/                   # Perception unit tests and test guidance
├── demo/                    # Two-minute script and recording checklist
├── submission/              # Card 01 PDF, editable source and pitch deck
├── package.json             # Current dashboard dependencies and scripts
├── requirements.txt         # Python runtime and test dependencies
├── MASTER_EXECUTION_PLAN.md
└── SUBMISSION_SCOPE.md
```

## Intended AI pipeline

1. **Video input:** a fixed camera or permissioned recording.
2. **Detection:** a compact YOLO-family model identifies people, bicycles, cars, motorcycles, buses and trucks supported by the selected pretrained label set.
3. **Tracking:** ByteTrack maintains temporary object IDs across frames.
4. **Geometry and conflict analysis:** after fixed-camera ground-plane calibration, track motion is mapped into configured conflict zones. Predicted zone-occupancy overlap is used prospectively; TTC is used only where its motion assumptions are valid; PET is calculated retrospectively after road users pass the conflict area.
5. **Quality gates:** stale tracks, missing calibration, implausible speed or uncertain path association result in `UNKNOWN` and no automatic warning.
6. **Local advisory warning:** a low-voltage tabletop ESP32/LED/buzzer demonstrator may receive a short-lived warning command. This hardware is a reference design and is not included as verified working hardware in this repository.
7. **Event log:** record the reason for a warning and its evidence for later review.

The project intentionally excludes facial recognition and number-plate recognition. Do not commit private CCTV footage, credentials, model weights or local calibration data.

## Safety boundaries

- This is a student demonstrator, not a certified collision-avoidance or traffic-control product.
- The dashboard displays backend data and unavailable states; it is not a validated collision-warning product and cannot prevent real collisions.
- The warning display is an advisory tabletop prototype, not a legally approved roadside sign.
- No public traffic signal or vehicle is controlled.
- Any field recording requires permission and privacy safeguards. A real pilot would require authority approval, site assessment and engineering validation.
- No accuracy, warning latency, reduction in near-misses or reduction in crashes is claimed until measured tests are completed.

## Evaluation targets

The pitch deck proposes these controlled-test targets (not achieved results): detection precision/recall of at least 80% each; at least 80% of reviewed clips meeting the tracking-continuity criterion; at least 80% of scripted conflicts flagged; at least 2 seconds warning lead time in eligible cases; no more than one false warning in ten no-conflict clips; and processing delay under 0.5 seconds. The team must publish actual test conditions and measured results, including failures.

## Submission files

- `submission/Idea_Submission_Card_01.pdf` — required eight-point idea submission.
- `submission/SafePhase_AI_Pitch_Deck.pptx` — team pitch presentation.
- `demo/01_two_minute_demo_script.md` and `demo/02_demo_recording_checklist.md` — preparation materials. The final recorded video is not included yet.

Before final submission, verify that the idea PDF and pitch deck match the actual project status, record the demo using genuine product footage, and test every shared Drive link in an incognito browser window.

## Useful references

- [MoRTH - Road Accidents in India 2025](https://morth.gov.in/backend/documents/uploaded/Road%20Accidents%20in%20India%202025.pdf)
- [Patel et al. (2023), proactive intersection safety evaluation](https://doi.org/10.1016/j.aap.2023.107264)
- [India Driving Datasets (IDD)](https://indiadrivingdata.org/)
- [Ultralytics YOLO documentation](https://docs.ultralytics.com/)
- [Ultralytics tracking documentation](https://docs.ultralytics.com/modes/track/)
- [Eclipse SUMO documentation](https://eclipse.dev/sumo/docs/)
- [ESP32-DevKitC documentation](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32/esp32-devkitc/user_guide.html)

GitHub Pages, if deployed by the workflow, hosts only the static frontend; it does not run FastAPI or access a developer's `127.0.0.1` backend. Full public live functionality requires a separately deployed backend and suitable `VITE_API_BASE_URL` and CORS configuration; no cloud deployment is included. See `docs/implementation_status.md` and `SUBMISSION_SCOPE.md` for implemented, mock-tested, unverified and future-work distinctions.
