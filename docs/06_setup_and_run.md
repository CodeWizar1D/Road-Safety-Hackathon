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

## 5. Run the current React/Vite dashboard

The website is located at the repository root (`src/`, `index.html`, `package.json`). It currently runs a browser-side synthetic simulation; it does not call the planned FastAPI backend or connect to live AI/hardware.

```powershell
npm ci
npm run dev
```

Open the localhost URL printed by Vite. For a production build run `npm run build`.

## 6. Node.js environment

Install the current Node.js LTS release from https://nodejs.org/ . Verify:

```powershell
node --version
npm --version
```

The website teammate supplies `frontend/package.json`. From the `frontend` folder:

```powershell
npm install
npm run dev
```

The frontend uses `VITE_API_BASE_URL=http://127.0.0.1:8000` for local development.

## 7. Verify YOLO detection and tracking baseline

Put a permitted clip at `data/samples/intersection-demo.mp4`:

```powershell
yolo predict model=yolo26n.pt source=data/samples/intersection-demo.mp4 classes=0,1,2,3,5,7 conf=0.40 save=True
yolo track model=yolo26n.pt source=data/samples/intersection-demo.mp4 tracker=bytetrack.yaml classes=0,1,2,3,5,7 conf=0.40 save=True
```

The model checkpoint is fetched by Ultralytics on first run if not cached. Outputs are written under the Ultralytics `runs/` directory. These commands are a baseline check, not the complete SafePhase application.

## 8. Planned application service commands

Once the team has implemented the listed application modules, use these agreed commands from the repository root:

```powershell
# Backend API
uvicorn safephase.api.main:app --app-dir src --host 127.0.0.1 --port 8000 --reload

# SUMO simulation
sumo-gui -c simulation/network/intersection.sumocfg

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

These are planned entry points only. The current repository includes the root-level Vite dashboard but does not include the FastAPI application, SUMO network or ESP32 firmware. Do not claim these services run until the corresponding implementation is added and tested.

## 9. ESP32 connection (after firmware is implemented)

- Connect the ESP32 by a USB data cable.
- In Windows Device Manager, identify the COM port under Ports (COM & LPT).
- Set `ESP32_SERIAL_PORT` in the local environment file (example: `COM5`).
- Use 115200 baud and newline-terminated JSON messages.
- Confirm the firmware returns a matching acknowledgement before the dashboard marks the device active.

## 10. Local configuration

Copy `config/.env.example` to `.env` at the repository root for local settings. Never commit `.env`. Keep `config/intersection.example.yaml` as the safe reference configuration; copy it to a private/local `config/intersection.local.yaml` before adding real camera calibration or hardware port values.

Safe defaults are `calibration.status: NOT_CONFIGURED`, hardware disabled and signal simulation disabled. Enable those modules only after their tests pass.

## 11. Troubleshooting

| Symptom | Check |
|---|---|
| `python` not found | Install Python 3.11 and select the Python interpreter in VS Code |
| Activation blocked | Use the process-scoped execution policy command above |
| Torch reports no CUDA | Check NVIDIA driver and install the matching PyTorch CUDA wheel; CPU mode still works |
| YOLO checkpoint missing | Check internet access for first download and model licence/terms |
| No track IDs | Confirm `tracker=bytetrack.yaml`, frame order and detector confidence |
| TTC unavailable | Confirm valid calibration, mapped coordinates and recent motion samples |
| COM port missing | Use a USB data cable, install the board USB driver if needed, check Device Manager |
| Matrix blank | Check 5V supply, common ground, level shifter OE pins and DIN/CLK/CS wiring |
| `sumo` not recognized | Add SUMO `bin` directory to PATH and reopen the terminal |
| TraCI mismatch | Match Python TraCI and SUMO release series |
| Frontend cannot connect | Check backend health endpoint and `VITE_API_BASE_URL` |

## 12. Clean-machine reproducibility

Before packaging, test the setup on a second computer or fresh virtual environment. Record the exact output of `python --version`, `pip freeze`, `sumo --version`, `node --version`, model checkpoint hash and the exact video/config used. The final README must contain commands that were actually executed successfully.
