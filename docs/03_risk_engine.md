# 03 — Risk Engine: Conflict-Zone Prediction and Risk Classification

## 1. Purpose

The risk engine evaluates whether road users may enter the same configured conflict zone at overlapping times. It does not treat simple proximity as a collision, and it does not claim to predict crashes with certainty.

## 2. Geometry model

Each intersection configuration defines:

- approaches (for example NORTH, SOUTH, EAST and WEST);
- movement paths for vehicles and pedestrians;
- conflict-zone polygons, usually around a crossing or turning-path intersection;
- a coordinate system in metres;
- a camera homography linking image pixels to the ground plane.

The initial prototype uses one manually configured four-way intersection in SUMO and one matching fixed-camera test view. The actual polygon coordinates must be measured from the selected video/site before metric analysis is enabled.

## 3. Motion and occupancy estimation

For each confirmed track:

1. Read the latest mapped ground-plane positions and timestamps.
2. Estimate velocity from a short rolling window (initial window: 0.5–1.0 seconds).
3. Project motion along the configured path using a constant-velocity model over a maximum 4-second horizon.
4. Determine whether the predicted path intersects a conflict-zone polygon.
5. Estimate time of entry `t_enter` and time of exit `t_exit` relative to the current frame.
6. Store the occupancy interval `[t_enter, t_exit]` and an uncertainty margin.

For two tracks A and B in the same zone, interval overlap exists when:

`max(A.enter, B.enter) <= min(A.exit, B.exit) + margin`

The initial demonstrator uses a 0.75-second timing margin. This is a tunable simulation/video-analysis parameter, not a validated safety standard.

## 4. TTC and PET

### Time-to-Collision (TTC)

For a suitable one-dimensional closing interaction:

`TTC = separation_distance / relative_closing_speed`

Compute it only when the objects' projected paths are relevant, separation is decreasing and the relative closing speed is positive. Use calibrated metres and recent velocity estimates. If those conditions are not met, set TTC to null rather than generating a misleading value.

### Post-Encroachment Time (PET)

PET is measured retrospectively as the time from the first road user's exit from a shared conflict area to the second road user's entry. It is used to label and review a near-miss after the interaction. PET is not the prospective trigger for the initial warning.

## 5. Quality gates

Return `UNKNOWN` and send no automatic warning if any relevant condition fails:

- frame is older than 0.50 seconds;
- camera calibration is not `VALID`;
- track is not `CONFIRMED`;
- track has fewer than 5 stable observations;
- track has a stale gap greater than 0.50 seconds;
- road-plane velocity is unavailable or physically implausible;
- path/zone association is undefined;
- detector confidence is below 0.40;
- timestamp order is invalid.

A missing value is not interpreted as zero.

## 6. Baseline risk categories

These are starting rules for a labelled-data and SUMO demonstrator. They are not public-road operating thresholds and must be tuned and evaluated before any real-world use.

| Category | Rule | Prototype action |
|---|---|---|
| `NORMAL` | No common zone or occupancy intervals separated by more than the margin | Log/continue |
| `ELEVATED` | Same zone and predicted occupancy gap is within 0.75 seconds but intervals do not overlap | Dashboard notice only |
| `HIGH` | Predicted occupancy intervals overlap and earliest entry is within 3.0 seconds | Advisory LED warning request |
| `CRITICAL` | Predicted occupancy intervals overlap and earliest entry is within 1.5 seconds | Urgent advisory LED pattern in a controlled tabletop demonstration |
| `UNKNOWN` | Any required quality gate fails | No automatic action; show degraded state |

Risk confidence is a data-quality indicator derived from detector confidence, track stability and calibration state. It is not a statistically calibrated crash probability.

## 7. Event de-duplication

Create one event per pair of tracks and conflict zone. Keep the event active while the same encounter continues. Apply a 5-second cooldown after the event closes before creating another warning for the same zone/pair. Every command receives a unique ID and a 3-second validity duration. Expired commands are rejected by the device adapter.

## 8. Warning policy

- `ELEVATED`: dashboard-only indication.
- `HIGH`: amber advisory display message `SLOW DOWN`.
- `CRITICAL`: amber advisory display message `PEDESTRIAN AHEAD` and optional faster flash pattern.
- `UNKNOWN`: no warning command; indicate degraded input state in dashboard.

The prototype warning display is not a legally approved road sign and must be used only in a controlled demonstration.

## 9. Signal-control exclusion

The risk engine does not issue commands to public traffic signals. The project proposal is an advisory local warning system. Any SUMO work is an optional offline research activity and is not part of the operational risk-to-action loop.

## 10. Event data

Each risk event records: event ID, UTC time, video time, source/camera ID, two or more track IDs, class names, conflict zone, occupancy intervals, interval overlap, TTC where applicable, PET when later available, risk category, reason codes, data-quality flags, warning command ID, hardware acknowledgement (when a device is actually connected).

## 11. Validation

Two reviewers should label a held-out set of clips for conflict-zone entry and exit. Compare the engine's candidate events against the reviewed labels. Report event precision, recall, F1, onset-time error and false warnings per hour. Review all missed pedestrian/motorcycle events individually. Do not treat the heuristic risk label as a crash-probability estimate.
