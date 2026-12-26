# 06 — Setup and Run Guide (Windows 11)

## 1. Computer requirements

Recommended development environment for the team's primary machine:

- Windows 11 64-bit.
- Python 3.11.x.
- 16 GB RAM recommended for the complete development environment.
- NVIDIA GPU with CUDA-compatible PyTorch for faster detection; CPU mode is acceptable for initial functional checks.
- 5 GB free space for the code environment and model cache, excluding datasets and output videos.
- VS Code and Git.
- Node.js LTS for the React dashboard.
- Eclipse SUMO 1.29.x for the traffic simulation.
- USB port for the ESP32.

These are recommended development requirements, not measured minimum system requirements.

## 2. Install Python environment

In PowerShell, from the repository root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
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

## 4. Install/verify SUMO

Install the official Windows SUMO distribution (1.29.x) from https://eclipse.dev/sumo/docs/Downloads.html and add the SUMO `bin` directory to the Windows PATH. Install a matching TraCI Python package in the virtual environment:

```powershell
pip install "traci>=1.29,<1.30"
sumo --version
sumo-gui --version
python -c "import traci; print('TraCI import OK')"
```

The SUMO executable and the Python TraCI library should be from matching release series. If a matching TraCI wheel is unavailable, use the `tools` directory supplied with the installed SUMO distribution as described in the official TraCI documentation.

## 5. Run the FastAPI backend

From the repository root in an activated Python environment:

```powershell
Copy-Item config/.env.example .env
uvicorn safephase.api.main:app --app-dir src --host 127.0.0.1 --port 8000 --reload --env-file .env
```

The example keeps hardware disabled and camera calibration/zones unconfigured. API docs are at `http://127.0.0.1:8000/docs`; status is at `/api/v1/health`. Start a local video path or webcam index through the dashboard or `POST /api/v1/processing/start` with `{"source":"0"}`. Video paths refer to backend-readable local files; uploads are not supported.

## 6. Run the React/Vite dashboard (separate terminal)

The website is located at the repository root and polls the API. Start the backend first for processing data; otherwise the UI shows unavailable states.

```powershell
npm ci
npm run dev
```

Open the URL printed by Vite. The configured base path may include `/Road-Safety-Hackathon/`. For a production build run `npm run build`.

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

For a webcam, use `--source 0`. The model checkpoint is fetched by Ultralytics on first run if not cached. The command writes the requested annotated video and JSONL snapshots. The risk engine, backend and hardware are not invoked. Run unit tests with `python -m pytest` from the repository root.

## 9. Current integration boundaries

The backend connects OpenCV, Stage 1 perception, Stage 2 risk analysis, SQLite and the optional Stage 3 serial adapter. SUMO has no network here and remains offline research only. The dashboard does not display camera video or connect to traffic control.

## 10. ESP32 connection (firmware source implemented; physical test pending)

- Connect the ESP32 by a USB data cable.
- In Windows Device Manager, identify the COM port under Ports (COM & LPT).
- Set `hardware.serial_port` in `config/hardware.example.yaml` (example: `COM5`).
- Use 115200 baud and newline-terminated JSON messages.
- The Python serial adapter requires a matching acknowledgement before returning a successful send.
- The current dashboard is not integrated with the serial adapter.
- See `hardware/README.md` for firmware build and physical tabletop test steps.

## 11. Local configuration

Copy `config/.env.example` to `.env` at the repository root for local settings. Never commit `.env`. Keep `config/intersection.example.yaml` as the safe reference configuration; copy it to a private/local `config/intersection.local.yaml` before adding real camera calibration or hardware port values.

Safe defaults are `calibration.status: NOT_CONFIGURED`, hardware disabled and signal simulation disabled. Enable those modules only after their tests pass.

## 12. Troubleshooting

| Symptom | Check |
|---|---|
| `python` not found | Install Python 3.11 and select the Python interpreter in VS Code |
| Activation blocked | Use the process-scoped execution policy command above |
| Torch reports no CUDA | Check NVIDIA driver and install the matching PyTorch CUDA wheel; CPU mode still works |
| YOLO checkpoint missing | Check internet access for first download and model licence/terms |
| No track IDs | Confirm `tracker=bytetrack.yaml`, frame order and detector confidence |
| TTC unavailable | Confirm valid calibration, mapped coordinates and recent motion samples |
| COM port missing | Use a USB data cable, install the board USB driver if needed, check Device Manager |
| LED/buzzer does not respond | Check selected GPIO defines, LED polarity/resistor, selected board pinout and optional buzzer driver |
| `sumo` not recognized | Add SUMO `bin` directory to PATH and reopen the terminal |
| TraCI mismatch | Match Python TraCI and SUMO release series |
| Frontend cannot connect | Check backend health endpoint and `VITE_API_BASE_URL` |

## 13. Clean-machine reproducibility

Before packaging, test the setup on a second computer or fresh virtual environment. Record the exact output of `python --version`, `pip freeze`, `sumo --version`, `node --version`, model checkpoint hash and the exact video/config used. The final README must contain commands that were actually executed successfully.
