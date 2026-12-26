# SafePhase AI — Repository and Submission Scope

## Project scope

SafePhase AI is a local advisory road-user conflict prototype for pedestrians, two-wheelers and other supported classes. Its code path accepts a local video or webcam source, detects and tracks objects, passes track snapshots to a calibrated-geometry risk engine, stores events in SQLite, and can send eligible warnings through a USB-serial adapter to an ESP32. The React/Vite dashboard reads backend status and event APIs. It does not control traffic signals, vehicles or public infrastructure.

## Implemented components and evidence

| Component | Repository status | Evidence and limits |
|---|---|---|
| React/Vite dashboard | Implemented; API-driven | `src/App.jsx` polls FastAPI and shows unavailable/empty states; older synthetic components remain unused by the main app |
| YOLO detection and ByteTrack | Implemented local runner | `src/safephase/perception.py`; runtime requires OpenCV, Ultralytics and model weights; accuracy on project footage is not established |
| Video/webcam input and track histories | Implemented in code | OpenCV source and track snapshots; actual camera/device validation remains outstanding |
| Calibration and conflict zones | Implemented configuration and checks; example is unconfigured | `src/safephase/risk.py` and `config/intersection.example.yaml`; no site measurements are supplied |
| Occupancy, TTC, PET and risk levels | Implemented local risk module | Metric calculations are gated by valid calibration and geometry; no validated safety thresholds or road-performance claim |
| FastAPI and SQLite | Implemented local service | `src/safephase/api/`; processing, status, detection, event and device endpoints |
| ESP32 firmware and serial adapter | Firmware source and mock-tested adapter | Configurable pins, command validation, acknowledgements and timeout/reset logic; physical board behavior is unverified |
| Automatic warning dispatch | Implemented with safe defaults | Hardware is disabled by default; when enabled, only valid MEDIUM/HIGH events are eligible; LOW remains log-only |
| SUMO/TraCI | Not integrated; optional offline research only | No scenario/network or operational signal interface is included |

## Tests and validation

Automated tests cover perception mapping, risk geometry and classification, API contracts, processing lifecycle, SQLite persistence, warning dispatch and mock serial failure behavior. These tests do not establish detector accuracy, real-video risk validity, GPU operation, physical hardware behavior or field safety. Report only test results actually produced by the current checkout and environment. Do not treat mock serial acknowledgements as electrical or firmware verification.

## Safety and limitations

- This is an advisory prototype, not a certified road-safety product.
- Do not claim real-world detection accuracy or safety performance without controlled, documented evaluation.
- Do not interpret pixel distances or speeds as physical measurements. Metric analysis requires valid, measured camera calibration and configured conflict zones.
- Facial recognition and number-plate recognition are not part of the project.
- The ESP32 has not been physically validated; hardware remains disabled by default.
- SUMO is not integrated as a working traffic simulation in this repository and must remain offline research only if added later.
- No traffic signals, vehicles or public road infrastructure are controlled.

## Remaining work

Provide and validate an authorized road video, measured calibration and conflict-zone polygons; evaluate detector/tracker and risk outputs against reviewed labels; install and verify model/GPU dependencies on the target machine; compile and flash firmware and perform tabletop wiring, warning, acknowledgement and disconnect tests; and record a genuine demo if required. Keep any demo separate from simulated or mock results and label each clearly.

Keep `.env`, credentials, local databases, model weights, private CCTV and generated caches out of Git. `submission/` currently includes the idea-card PDF/source and pitch deck; `demo/` contains preparation materials, not a confirmed recorded demo video.
