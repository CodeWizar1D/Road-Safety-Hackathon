# SafePhase AI - Repository and Submission Scope

## Included and currently present

- A Vite/React browser dashboard with an in-browser synthetic intersection simulation.
- Dashboard components for intersection view, risk display, warning preview, illustrative signal-phase panel, event log and sample analytics.
- Pitch presentation and Card 01 idea-submission PDF.
- Technical specifications, JSON schemas, example configurations, wiring reference, setup guide, test plan and demo preparation materials.

## Implemented versus designed

| Component | Current repository status | Evidence / limitation |
|---|---|---|
| React/Vite dashboard | Implemented as a browser-only synthetic simulation | `src/App.jsx`, `src/sim.js`, `src/components/`; no live data feed |
| Dashboard analytics | Illustrative sample data | Static sample arrays in `src/components/Analytics.jsx`; not field data |
| YOLO road-user detection | Designed, not implemented in this repository | Commands/model configuration documented; no integrated inference service |
| ByteTrack tracking | Designed, not implemented in this repository | Tracker configuration documented; no track stream wired to dashboard |
| Ground-plane calibration | Designed, not configured | No camera homography file included |
| TTC / occupancy / PET risk engine | Method documented, not implemented in this repository | No measured event output |
| ESP32 warning hardware | Reference design documented, not verified | No firmware source or physical test evidence included |
| SUMO | Offline simulation approach documented, not implemented | No SUMO network or TraCI application included; no public signal is controlled |
| FastAPI / SQLite backend | Interface documented, not implemented | No API application/database included |
| Test results | Not measured | Targets and test protocol are documented; no performance claims are made |

## Prototype safety boundary

The current web dashboard demonstrates a synthetic scenario only. It does not ingest a camera, run YOLO, connect to an ESP32 or send commands to a public traffic signal. The proposed real-world concept is an advisory local warning system; no traffic-signal or vehicle control is part of the submitted scope.

## Final PoC packaging checklist

Before claiming a working PoC, the repository must also contain (when actually implemented):

- Reproducible AI source code and the exact model/dependency setup.
- Backend source and a clean setup/run procedure.
- ESP32 firmware and wiring/build photos if the hardware is part of the demo.
- SUMO scenario files only if a SUMO experiment is actually conducted; mark results as simulation.
- Test inputs that may lawfully be redistributed, or instructions for obtaining licensed datasets.
- Actual test logs, metrics, screenshots and known failure cases.
- A recorded two-minute demo video and the final pitch/idea links where required.

Exclude `.venv`, `node_modules`, generated build caches, credentials, `.env`, private CCTV and large datasets that cannot be redistributed.
