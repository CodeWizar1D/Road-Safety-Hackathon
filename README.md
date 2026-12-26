# SafePhase AI

**Predict. Protect. Coordinate.**  
Road Safety Hackathon 2027 | Theme 02: Protecting Two-Wheeler Riders and Pedestrians  
Team: **Quantum Forge**

SafePhase AI is a proposed low-cost, camera-based road-user conflict warning demonstrator for a single mixed-traffic intersection. Its intended flow is to observe permitted video, detect and track road users, assess whether their paths may enter the same conflict zone at similar times, and issue an explainable local advisory warning. The system does **not** control public traffic signals or vehicles.

> **Current repository status:** The React/Vite dashboard is an interactive browser-side intersection simulation. It uses synthetic traffic entities and illustrative analytics. It is not currently connected to a live camera, YOLO inference, a FastAPI backend, an ESP32 board, or SUMO. The AI, risk-engine and hardware documents describe the planned technical implementation and test method; they must not be mistaken for completed or measured functionality.

## What is included

- Existing React 19 + Vite dashboard with intersection animation, risk panel, warning preview, illustrative phase panel, event log and sample analytics.
- Technical architecture, AI-perception, risk-engine, hardware, safety, setup, testing, dataset and integration documentation under `docs/`.
- JSON interface schemas under `schemas/` and example configuration under `config/`.
- ESP32 tabletop wiring reference under `hardware/`.
- SUMO offline research/simulation notes under `simulation/`. No SUMO network or live signal controller integration is included.
- Required Card 01 Idea Submission PDF and its editable Markdown source under `submission/`.
- Team pitch deck under `submission/`.
- Two-minute demo script and recording checklist under `demo/`.

## Run the current dashboard

Requirements: Node.js compatible with the Vite version in `package.json` and npm.

From the repository root:

```powershell
npm ci
npm run dev
```

Open the local URL printed by Vite (normally `http://localhost:5173`). The dashboard is a synthetic browser simulation. Use the **Simulate conflict** button to trigger a demonstration scenario.

To create a production build:

```powershell
npm run build
npm run preview
```

The Python `requirements.txt` is for the planned AI/backend development workflow; it is not needed to run the current browser dashboard.

## Repository map

```text
Road-Safety-Hackathon/
├── .github/workflows/       # GitHub Pages build/deploy workflow
├── src/                     # Current React dashboard and synthetic simulation
│   └── components/
├── docs/                    # Technical documentation
├── config/                  # Example intersection/model configuration
├── schemas/                 # JSON message contracts
├── hardware/                # ESP32 tabletop wiring reference
├── simulation/              # Offline SUMO research notes
├── backend/                 # Backend implementation guidance; code not yet included
├── data/                    # Dataset handling notes; no private video included
├── tests/                   # Test plan and guidance
├── demo/                    # Two-minute script and recording checklist
├── submission/              # Card 01 PDF, editable source and pitch deck
├── package.json             # Current dashboard dependencies and scripts
├── requirements.txt         # Planned Python AI/backend dependencies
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
- The current dashboard is simulated and cannot prevent real collisions.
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

See `docs/implementation_status.md` and `SUBMISSION_SCOPE.md` for the distinction between implemented, simulated, designed and not-yet-implemented components.
