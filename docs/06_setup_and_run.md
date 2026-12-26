# 06 — Setup and Run Guide (Windows 11)

## 1. Computer requirements

Recommended development environment for the team's primary machine:

- Windows 11 64-bit.
- Python 3.11 or later (`pyproject.toml`); record the interpreter version actually used for each test run.
- 16 GB RAM recommended for the complete development environment.
- NVIDIA GPU with CUDA-compatible PyTorch for faster detection; CPU mode is acceptable for initial functional checks.
- 5 GB free space for the code environment and model cache, excluding datasets and output videos.
- VS Code and Git.
- Node.js LTS for the React dashboard.
- Optional USB data port and ESP32 board for physical tabletop testing.

These are recommended development requirements, not measured minimum system requirements.

## 2. Install Python environment

In PowerShell, from the repository root:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

If PowerShell blocks virtual-environment activation, run this once in the current terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Check:

```powershell
python --version
python -m pip --version
```

## 3. NVIDIA GPU setup

Install the PyTorch build recommended by the official selector for Windows, Pip and the CUDA option compatible with the installed NVIDIA driver: https://pytorch.org/get-started/locally/ . Then check CUDA availability:

```powershell
python -c "import torch; print('torch:', torch.__version__); print('cuda available:', torch.cuda.is_available()); print('gpu:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU mode')"
```

If CUDA is unavailable, the code may run on CPU but at lower throughput. Do not copy a CUDA installation command from another machine without checking driver compatibility.

## 4. Run the backend and dashboard

Copy the example settings once. The generated `.env` stays local; the example disables hardware and leaves calibration/zones unconfigured.

```powershell
Copy-Item config/.env.example .env
uvicorn safephase.api.main:app --app-dir src --host 127.0.0.1 --port 8000 --reload --env-file .env
```

In a second PowerShell terminal at the repository root:

```powershell
npm ci
npm run dev
```

Open the Vite URL printed in the terminal (normally `http://localhost:5173/Road-Safety-Hackathon/`). Backend health/readiness is at `http://127.0.0.1:8000/api/v1/health`; API docs are at `http://127.0.0.1:8000/docs`. The frontend uses `VITE_API_BASE_URL`; backend CORS origins use `CORS_ORIGINS`. The dashboard does not access the ESP32 serial port directly.

## 5. Start and stop processing

Use the dashboard controls or `POST /api/v1/processing/start` with `{"source":"0"}` for webcam index zero, or a local video path accessible to the backend. Video upload is not implemented. Check `/api/v1/processing/status`; stop through the dashboard or `POST /api/v1/processing/stop`. Successful inference requires OpenCV, Ultralytics, model weights and a usable source.

## 6. Optional offline SUMO research

SUMO and TraCI are not integrated into the runtime path and are not required to run the project. If conducting a separate offline research experiment, install matching SUMO/TraCI versions independently. Label any results as simulation and never connect it to public traffic-control equipment.

## 7. Node.js environment

Install the current Node.js LTS release from https://nodejs.org/ . Verify:

```powershell
node --version
npm --version
```

The frontend uses `VITE_API_BASE_URL=http://127.0.0.1:8000` by default. Set it in the environment if the backend address differs.

## 8. Run the Stage 1 perception runner independently

Install the local package and put a permitted clip at `data/samples/intersection-demo.mp4`:

```powershell
python -m pip install -e .
safephase-perception --source data/samples/intersection-demo.mp4 --config config/model.example.yaml --output outputs/annotated.mp4 --jsonl outputs/perception.jsonl
```

For a webcam, use `--source 0`. The model checkpoint is fetched by Ultralytics on first run if not cached. The standalone command writes annotated video and JSONL snapshots; it does not invoke the backend or hardware. Install test clients with `python -m pip install pytest httpx`, then run `python -m pytest -v` from the repository root.

## 9. Current integration boundaries

The backend connects OpenCV, Stage 1 perception, Stage 2 risk analysis, SQLite and the optional Stage 3 serial adapter. The dashboard does not display camera video or connect to traffic control. GitHub Pages, if deployed, hosts only the static frontend; it does not host FastAPI. A backend bound to `127.0.0.1` is reachable only on that machine, so a public Pages site cannot use it. Full public live functionality requires a separately deployed backend and suitable `VITE_API_BASE_URL`/CORS settings; no cloud deployment is included.

## 10. ESP32 connection (firmware source implemented; physical test pending)

- Connect the ESP32 by a USB data cable.
- In Windows Device Manager, identify the COM port under Ports (COM & LPT).
- Set `hardware.serial_port` in `config/hardware.example.yaml` (example: `COM5`).
- Use 115200 baud and newline-terminated JSON messages.
- The Python serial adapter requires a matching acknowledgement before returning a successful send.
- The dashboard reads device status from FastAPI; only the backend manages the serial adapter.
- See `hardware/README.md` for firmware build and physical tabletop test steps.

## 11. Local configuration

Copy `config/.env.example` to `.env` at the repository root for local settings. Never commit `.env`. Keep `config/intersection.example.yaml` as the safe reference configuration; copy it to a private/local `config/intersection.local.yaml` before adding real camera calibration or hardware port values.

Safe defaults are `calibration.status: NOT_CONFIGURED`, hardware disabled and signal simulation disabled. Enable those modules only after their tests pass.

## 12. Troubleshooting

| Symptom | Check |
|---|---|
| `python` not found | Install Python 3.11 or later and select the Python interpreter in VS Code |
| Activation blocked | Use the process-scoped execution policy command above |
| Torch reports no CUDA | Check NVIDIA driver and install the matching PyTorch CUDA wheel; CPU mode still works |
| YOLO checkpoint missing | Check internet access for first download and model licence/terms |
| No track IDs | Confirm `tracker=bytetrack.yaml`, frame order and detector confidence |
| TTC unavailable | Confirm valid calibration, mapped coordinates and recent motion samples |
| COM port missing | Use a USB data cable, install the board USB driver if needed, check Device Manager |
| LED/buzzer does not respond | Check selected GPIO defines, LED polarity/resistor, selected board pinout and optional buzzer driver |
| Missing OpenCV/Ultralytics at processing start | Install project dependencies with `python -m pip install -e .` and check `/api/v1/health` readiness |
| Frontend cannot connect | Check backend health endpoint and `VITE_API_BASE_URL` |

## 13. Clean-machine reproducibility

Before packaging, test the setup on a second computer or fresh virtual environment. Record `python --version`, `python -m pip freeze`, `node --version`, model checkpoint hash and the exact video/config used. Distinguish successful API/build checks from model, hardware and field validation.
