# 08 — Data, Software and Component Inventory

## 1. Data resources

| Resource | Use in SafePhase AI | Limitations and access |
|---|---|---|
| [India Driving Datasets (IDD)](https://indiadrivingdata.org/) | Indian road-user perception research and model evaluation | Account registration and dataset-specific terms apply. Do not assume all variants are freely redistributable. |
| [IDD-2WD](https://indiadrivingdata.org/) | Two-wheeler detection/rider-scene research | Check labels and licence for the selected release. |
| [IDD-CRS](https://indiadrivingdata.org/) | Critical road-scenario research | Not automatically a fixed-CCTV near-miss event dataset. |
| Permissioned fixed-camera video | Camera calibration, trajectory and event testing | Record permission, source, date, retention and privacy handling. |
| Manually labelled conflict clips | Event precision/recall and timing evaluation | Two reviewers should label a subset. |
| SUMO-generated scenarios | Repeatable phase-control and demand experiments | Results are simulated, not field outcomes. |

## 2. Selected software stack

| Tool | Selected role | Design choice |
|---|---|---|
| Python | Main runtime | Python >=3.11 per `pyproject.toml`; report the actual tested interpreter version |
| Ultralytics | Detector/tracker interface | YOLO26n checkpoint; ByteTrack tracker |
| PyTorch | Model runtime | Install CUDA build through official selector when NVIDIA GPU is used |
| OpenCV | Video I/O and geometry | OpenCV-Python 4.x |
| NumPy | Numeric and geometry operations | NumPy 1.26+ compatible release |
| FastAPI | Backend API | FastAPI + Pydantic v2 + Uvicorn |
| SQLite | Event persistence | Local embedded database |
| Eclipse SUMO / TraCI | Optional future offline research | Not integrated or required to run this repository; no scenario/network included |
| pySerial | USB serial communication | JSON Lines at 115200 baud |
| React/Vite | Dashboard | API-driven local frontend connected to FastAPI |
| pytest | Tests | Unit and integration test runner |

The repository's `requirements.txt` contains compatible version ranges. After a successful installation, save the exact resolved versions using `pip freeze > requirements-lock.txt` and submit that lock file.

## 3. Hardware bill of materials — reference build

| Part | Qty | Reference specification | Planning range (INR) |
|---|---:|---|---:|
| ESP32 board | 1 | ESP32-DevKitC V4-compatible ESP32-WROOM board | 350–600 |
| Indicator LED | 1 | Low-current amber LED suitable for the selected GPIO | 5–20 |
| Series resistor | 1 | Select to suit LED current and GPIO limits | 2–5 |
| Optional buzzer | 1 | Low-current active buzzer or correctly rated driver | 20–100 |
| Breadboard and jumpers | 1 set | Standard solderless breadboard and male-male wires | 200–400 |
| Power supply | 1 | Board-supported USB supply; driver supply if required by selected buzzer | 100–300 |
| USB cable | 1 | Data-capable cable compatible with board connector | 100–200 |
| Enclosure/mounting | 1 | Small tabletop project enclosure | 150–350 |
| **Estimated total** | | | **927–1,975** |

These are rough planning ranges, not live vendor quotes. The optional buzzer and driver costs depend on the selected board and part. The current firmware does not drive the previously proposed MAX7219 matrix. Record actual model, vendor, purchase price and receipt after buying the parts. The camera and laptop are assumed to be already available; they are excluded from the total.

## 4. Data privacy and handling

- No facial recognition or number-plate recognition is used.
- Do not commit raw private CCTV footage, camera URLs, access tokens or personal information.
- Obtain permission for team-recorded video.
- Store only short sample clips needed for evaluation; keep the original private source separately.
- Blur faces and number plates in public demonstration exports when practical and appropriate.
- Record dataset licences and attribution in `data/README.md`.
- Use synthetic test records in the public repository if the original footage cannot be shared.

## 5. Checkpoint and dependency records

For each run, record:

- checkpoint filename (`yolo26n.pt` for the initial baseline);
- checkpoint SHA-256 hash;
- Ultralytics and PyTorch versions;
- selected COCO class IDs `0,1,2,3,5,7`;
- input dimensions and confidence threshold `0.40`;
- tracker `bytetrack.yaml` and its contents/version;
- camera calibration version;
- exact test-video identifier and permission status.

## 6. Licensing

Review Ultralytics' [AGPL-3.0 and Enterprise licensing terms](https://www.ultralytics.com/license) before distributing the source or using it beyond the hackathon. Review IDD's dataset-specific usage terms before copying data into the repository. SUMO, ESP32 framework libraries and frontend packages also have their own licence notices; retain required notices in the final source package.
