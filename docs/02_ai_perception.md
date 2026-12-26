# 02 — AI Perception: Detection, Tracking and Trajectory Data

## 1. Selected baseline

- **Detector:** Ultralytics YOLO26n pretrained on COCO.
- **Tracker:** ByteTrack using the Ultralytics `bytetrack.yaml` tracker configuration.
- **Video reader:** OpenCV `VideoCapture`.
- **Initial input:** MP4, 1280×720 or 1920×1080, preferably 25–30 FPS, from one fixed camera.
- **Compute:** use CUDA when a compatible PyTorch build and NVIDIA driver are available; otherwise use CPU mode for functional tests.

YOLO26n is the compact nano model selected for the first single-camera baseline. Model choice is a starting point, not a claim that it is the most accurate model for every Indian road scene.

## 2. COCO classes used in the first version

| COCO class ID | Class name | SafePhase meaning |
|---:|---|---|
| 0 | person | pedestrian candidate |
| 1 | bicycle | bicycle |
| 2 | car | car |
| 3 | motorcycle | motorcycle / scooter detection class |
| 5 | bus | bus |
| 7 | truck | truck / heavy vehicle |

**Auto-rickshaw limitation:** the baseline COCO class set does not provide a dedicated auto-rickshaw class. Do not label an auto-rickshaw as reliably detected by this baseline. Add a custom class only after obtaining permitted annotated Indian-road training images and evaluating the custom model.

## 3. Processing pipeline

1. Open the video and read FPS, frame count, width and height.
2. For each frame, calculate `timestamp_s = frame_index / source_fps`. If source FPS is missing or variable, use decoded presentation timestamps where available and record the method.
3. Run YOLO26n detection with a starting confidence threshold of `0.40` and class filter `[0, 1, 2, 3, 5, 7]`.
4. Pass frame detections to ByteTrack. Keep the tracker configuration in version control.
5. Extract track ID, class, confidence and bounding box.
6. Calculate the bottom-centre footpoint: `x = (x1 + x2) / 2`, `y = y2`.
7. Keep a rolling 2-second history for each active track.
8. Mark a track `CONFIRMED` after 5 consecutive successful updates; mark it `LOST` when no valid update is received for 0.5 seconds.
9. Apply a ground-plane homography only after a fixed camera is calibrated with known ground-plane points.
10. Pass the structured snapshot to the risk engine.

## 4. Detection and tracking output

Each observation uses these fields:

| Field | Type / unit | Definition |
|---|---|---|
| `track_id` | string | Temporary ID within a video session |
| `class_name` | string | One of the supported labels above |
| `confidence` | float 0–1 | Detector confidence; not event probability |
| `bbox_xyxy` | four pixels | `[x1, y1, x2, y2]` |
| `footpoint_px` | two pixels | Bottom-centre of the box |
| `ground_xy_m` | pair of metres or `null` | Mapped road-plane point; `null` until valid calibration |
| `velocity_xy_mps` | pair of m/s or `null` | Filtered road-plane velocity; `null` until valid calibration |
| `track_state` | enum | `TENTATIVE`, `CONFIRMED`, `LOST` |
| `timestamp_s` | seconds | Time from clip start |

Example:

```json
{
  "track_id": "trk-0007",
  "class_name": "motorcycle",
  "confidence": 0.91,
  "bbox_xyxy": [410, 250, 505, 420],
  "footpoint_px": [457.5, 420.0],
  "ground_xy_m": null,
  "velocity_xy_mps": null,
  "track_state": "CONFIRMED",
  "timestamp_s": 14.2
}
```

This example intentionally uses null metric fields because no camera calibration has been supplied.

## 5. Calibration requirements

A pixel displacement is not a real-world distance. To estimate metres and m/s:

1. Keep the camera fixed; document its mounting position and angle.
2. Select at least four non-collinear reference points on the road plane.
3. Measure their real-world coordinates in metres.
4. Compute a planar homography from image coordinates to road-plane coordinates.
5. Calculate and record reprojection error and visually inspect the mapped points.
6. Store the calibration transform and reference coordinates in a local calibration file.
7. Recalibrate after the camera moves, zooms or changes orientation.

Until this is done, the pipeline may show bounding boxes and pixel-space trajectories but must not display metric speed, metric distance or metric TTC. The configuration keeps calibration `NOT_CONFIGURED` by default.

## 6. Model command examples

Detection:

```powershell
yolo predict model=yolo26n.pt source=data/samples/intersection-demo.mp4 classes=0,1,2,3,5,7 conf=0.40 save=True
```

Tracking:

```powershell
yolo track model=yolo26n.pt source=data/samples/intersection-demo.mp4 tracker=bytetrack.yaml classes=0,1,2,3,5,7 conf=0.40 save=True
```

These commands validate detection/tracking independently. The risk engine and hardware are not invoked by these commands.

## 7. Data plan

Use the [IDD portal](https://indiadrivingdata.org/) for Indian-road perception research and check the terms for each dataset before downloading or redistributing it. IDD material is not automatically labelled for fixed-camera intersection near-miss prediction. For the target scenario, obtain permission for a fixed-camera clip and manually annotate relevant trajectories and conflict events.

Recommended separation:

- development clips for debugging;
- validation clips for tuning detector and tracking settings;
- held-out clips from different recording sessions for final reported results.

Do not randomly split adjacent frames from one video across train and test because this can leak nearly identical frames into both sets.

## 8. Evaluation

Report precision, recall and mAP where ground-truth boxes exist. Report IDF1/HOTA or ID switches where identity labels exist. Show pedestrian and motorcycle results separately. Review missed road users, occlusion, low-light, glare and crowded scenes. Record the checkpoint filename, SHA-256 hash, package version, class mapping, image resolution and confidence threshold.

## 9. Licence note

Ultralytics documents AGPL-3.0 and Enterprise licensing options. For a public/open-source hackathon repository, review the AGPL terms and ensure the project's distribution model is compatible. A closed-source or commercial deployment may require a different licence. See the official [Ultralytics licence page](https://www.ultralytics.com/license).

## 10. Implemented Stage 1 runner and current limits

`src/safephase/perception.py` implements the local YOLO + persistent ByteTrack runner. It accepts an OpenCV video path or webcam index, loads thresholds/classes/device/tracker settings from `config/model.example.yaml`, writes optional annotated MP4 and per-frame JSONL snapshots, and maintains a rolling pixel-space footpoint history. IDs become confirmed after the configured update count and are marked lost after the configured stale timeout. `device: auto` resolves to CUDA when PyTorch reports CUDA available and CPU otherwise. Track IDs are session-local.

Run after installing dependencies and the local package:

```powershell
python -m pip install -r requirements.txt
python -m pip install -e .
safephase-perception --source data/samples/intersection-demo.mp4 --config config/model.example.yaml --output outputs/annotated.mp4 --jsonl outputs/perception.jsonl
```

The standalone CLI output uses pixel-space observations and leaves metric fields null. The integrated backend passes its Stage 1 track snapshots to the Stage 2 risk engine; valid calibration and configured zones are still required before metric analysis. No accuracy, throughput, GPU, webcam or project-footage result is claimed by this guide. Unit tests use mocked inference and do not replace a run with an authorized sample clip.
