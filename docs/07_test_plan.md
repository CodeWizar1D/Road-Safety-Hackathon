# 07 — Test and Evaluation Plan

## 1. Purpose

This plan separates automated software checks from integration smoke checks and physical/field validation. Passing code tests does not prove detector accuracy, crash reduction or public-road safety.

## 2. Dataset separation

Prepare three disjoint sets by complete video or recording session:

- **Development:** debugging and tuning.
- **Validation:** choosing model and risk parameters.
- **Held-out test:** final reporting after configuration is frozen.

Do not randomly split adjacent frames from one clip across the three sets.

## 3. Annotation protocol

Two reviewers independently annotate a sample of fixed-camera clips. Labels include road-user class, track identity, conflict-zone ID, zone-entry timestamp, zone-exit timestamp, candidate event start/end and event status (`CONFLICT`, `NON_CONFLICT`, `UNCERTAIN`). Resolve disagreements and keep uncertain events in a separate review group.

## 4. Metrics

| Layer | Metric | Report by |
|---|---|---|
| Detection | Precision, recall, mAP50 and mAP50-95 where labels support it | Pedestrian, motorcycle, car and other selected class |
| Tracking | IDF1 or HOTA, ID switches, track fragmentation | Pedestrian and motorcycle separately |
| Occupancy | Entry/exit time absolute error | Road-user class and crossing |
| Event detection | Event precision, recall and F1 | Pedestrian–motorcycle and other pairs |
| Warning | Command-to-ack latency (ms) | LOW, MEDIUM and HIGH commands |
| Reliability | False warnings/hour and lost-device events | Full test clip duration |
| Signal safety | Prohibited phase transition count | Entire SUMO scenario; target = 0 |
| Simulation impact | Mean pedestrian wait, vehicle delay and queue length | Same demand seed across configurations |
| Exposure rate | Reviewed severe conflicts per 1,000 road-user passages | By location and road-user pair |

A risk score is not a crash probability. Do not present simulation conflict reductions as real crash reductions.

## 5. Functional test cases

| ID | Scenario | Expected behaviour | Evidence to save |
|---|---|---|---|
| F01 | Person and motorcycle enter same conflict zone at overlapping predicted times | Candidate HIGH event if quality gates pass | Overlay and event JSON |
| F02 | Two tracks are near each other but use non-intersecting paths | No high-risk event | Overlay and event log |
| F03 | Track is occluded briefly | Track confidence degrades; no indefinite extrapolation | Annotated clip and tracker log |
| F04 | Calibration missing/invalid | Metric TTC and automated requests suppressed | API event with `UNKNOWN` reason |
| F05 | Frame timestamp older than 0.50 s | New automated action suppressed | Stale-frame log |
| F06 | Same event is observed over consecutive frames | One active event; no alert flood | Event IDs and warning log |
| F07 | ESP32 receives valid LOW/MEDIUM/HIGH/CLEAR command | LED/buzzer state and matching acknowledgement follow the command | Serial log and hardware photo/video |
| F08 | ESP32 receives malformed, duplicate or out-of-range command | Command rejected safely and outputs do not enter a new state | Serial log |
| F13 | Serial link stops during an active warning | Firmware lease expires and outputs turn off; adapter reports timeout/offline | Serial log and physical test recording |
| F09 | Signal request during minimum vehicle green | Request queued or rejected; no phase skip | SUMO log |
| F10 | Signal request references unknown crossing | Rejected with reason | API/controller response |
| F11 | SUMO disconnects | Controller reports unavailable; no phase change claimed | Backend log |
| F12 | Dashboard receives event and acknowledgements | Event status and timestamps displayed consistently | Screenshot and API response |

## 6. Automated and local integration coverage

The repository's Python suite covers perception mapping, risk geometry and classification, API endpoints, processing lifecycle, perception-to-risk flow, SQLite event persistence, warning dispatch and mock serial acknowledgement/disconnection behavior. Run `python -m pytest -v` from the repository root. Run `npm ci` followed by `npm run build` for the frontend dependency/build check.

The FastAPI service can be smoke-checked locally at `/api/v1/health`, `/docs`, `/api/v1/processing/status`, `/api/v1/risk/events` and `/api/v1/devices`. A processing start/stop check requires available OpenCV and model dependencies for a successful real source run. Tests using fake runners or mock serial devices verify interfaces and error paths, not model quality or electrical behavior.

## 7. Real-video and physical validation (not established by automated tests)

1. Use an authorized fixed-camera clip and document its source/permissions.
2. Configure and independently validate camera-to-ground mapping and conflict polygons from measured data.
3. Start backend and dashboard; verify readiness and processing status.
4. Run the source and compare detections/tracks with independently reviewed labels.
5. Compare risk events, TTC/PET and occupancy against reviewed annotations; record missed and false events.
6. If the tabletop device has been assembled, test it separately with hardware enabled, then verify matching acknowledgement and disconnect-safe behavior.
7. Repeat with missing calibration, stale/missing tracks and backend/device errors.
8. Do not include SUMO or traffic-control behavior in the operational path. Any future SUMO experiment is a separate offline study.

## 8. Results record

The automated software tests use controlled inputs and a mock serial device. They do not establish physical warning response, serial latency, detector quality or real-video risk validity. Record any new measured test in a CSV or Markdown report with:

- test date and tester;
- machine CPU, GPU and RAM;
- operating system and package versions;
- video file ID, duration and permission status;
- model checkpoint name and SHA-256 hash;
- calibration file/version;
- configuration values;
- number of labelled objects, events and passages;
- confusion matrix and event-level metrics;
- warning latency sample count, mean, median and 95th percentile;
- signal safety test count and prohibited transitions;
- failed cases and known limitations.

## 9. Future acceptance criteria for a validated student PoC

- The baseline detector runs on one permitted fixed-camera clip.
- Tracking IDs and trajectory overlays are visible and timestamped.
- Metric distance/speed is displayed only after calibration is valid.
- At least one labelled candidate conflict is correctly represented in the event log; report all missed/false events, not only the successful sample.
- The tabletop LED responds to a valid command and returns an acknowledgement (physical test pending).
- Dashboard event and device status match backend responses; signal/SUMO status is labelled unavailable or separate offline research.
- The repository can be installed and launched using the documented commands.

These acceptance criteria describe what the team should demonstrate. They are not claims that the criteria have already passed.
