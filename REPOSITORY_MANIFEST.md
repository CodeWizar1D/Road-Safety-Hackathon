# Repository manifest

# SafePhase AI Repository Manifest

This repository contains the implemented local Stage 1–4 software path and the hackathon submission materials. Preserve Git history when working from an exported source folder; this manifest describes contents and does not imply a deployment.

| Folder/file | Purpose and current status |
|---|---|
| `.github/workflows/deploy.yml` | Builds and deploys the static Vite frontend to GitHub Pages; it does not run FastAPI |
| `src/` | React/Vite dashboard, API client, Python perception/risk/hardware modules and FastAPI/SQLite package |
| `tests/` | Python unit/API/integration tests; hardware uses a mock transport |
| `config/` | Safe example model, intersection and hardware configuration; calibration/zones are unconfigured and hardware is disabled by default |
| `schemas/` | JSON contracts for perception, risk and warning/device messages; optional signal artifacts are not runtime integration |
| `hardware/` | ESP32 firmware source and wiring/build notes; no physical test claim |
| `docs/` | Architecture, setup, risk, hardware, safety, test and integration documentation |
| `simulation/` | SUMO future/offline research notes only; no working SUMO integration or scenario files |
| `submission/` | Idea card PDF and editable source, pitch deck and submission notes |
| `demo/` | Demo script and recording checklist; no confirmed recorded demo video |
| Root `README.md`, `pyproject.toml`, `requirements.txt`, `package.json` | Project overview, Python package/dependencies and dashboard scripts |

The browser dashboard is API-driven and shows unavailable states rather than fabricated live events. Real-video accuracy, calibration, GPU operation, physical ESP32 behavior and field safety are not validated. The project does not control signals or vehicles and does not include face or number-plate recognition.
