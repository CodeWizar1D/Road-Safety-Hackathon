# Folder purpose

Store unit, integration and held-out evaluation tests here. Save evidence and actual measured results. Never enter invented metrics.

Stage 1 unit tests are in `test_perception.py`. Run them from the repository root with `python -m pytest`. They mock the YOLO result object and cover config parsing/validation, tracked observation fields, trajectory window, stale state and CPU fallback. They do not test model accuracy, real video decoding, a webcam, GPU inference or measured throughput.

Stage 2 geometry and risk tests are in `test_risk.py`. They use synthetic coordinate correspondences and trajectories to cover homography mapping/rejection, conflict-zone occupancy, TTC validity, risk classification, calibration fail-safe suppression and structured event output. They do not validate any real intersection calibration or risk performance.

Stage 3 serial tests are in `test_hardware.py`. They use `MockSerialDevice` to check structured states, acknowledgements, invalid messages, disconnect/timeout, reconnect, cooldown and risk-level mapping. They do not verify ESP32 firmware compilation or electrical behavior.
