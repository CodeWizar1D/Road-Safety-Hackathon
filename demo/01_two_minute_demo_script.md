# SafePhase AI — Two-Minute Demo Script

**Maximum duration:** 120 seconds.  
**Style:** show the working product, not presentation slides.  
**Honesty rule:** use genuine recordings for software, hardware and simulation. AI-generated footage may only serve as a labelled illustration.

| Time | Visual | Narration |
|---|---|---|
| 0:00–0:12 | AI-generated illustrative Indian intersection, clearly labelled `ILLUSTRATIVE SCENE` | “At busy mixed-traffic intersections, pedestrians and two-wheeler riders can face dangerous interactions with approaching vehicles.” |
| 0:12–0:30 | Real app loading a permitted road clip; show actual YOLO boxes and ByteTrack IDs | “SafePhase AI detects supported road users and tracks their movement through a fixed-camera view.” |
| 0:30–0:52 | Show calibrated crossing/conflict polygon and trajectory view; show one recorded risk event | “The risk engine estimates when road users may occupy the same conflict zone. It checks timing overlap and data quality instead of treating simple closeness as a collision.” |
| 0:52–1:12 | Phone camera recording of the real ESP32/LED matrix responding to a real app command | “For a high-risk event, the system sends an advisory warning to our low-voltage LED demonstrator and records the device acknowledgement.” |
| 1:12–1:32 | SUMO GUI with a visible `SIMULATION` label; show request queued/accepted/rejected | “A separate request is evaluated by our SUMO traffic simulation. The controller preserves its configured yellow, all-red and pedestrian-clearance phases.” |
| 1:32–1:50 | Website dashboard showing same event ID and device/signal status | “The dashboard brings the risk event, warning response and simulation response together for review.” |
| 1:50–2:00 | Project title and team | “SafePhase AI: predict, protect and coordinate for safer intersections.” |

## Production using AI assistance

1. Generate only the 0:00–0:12 illustrative opening with an AI video generator. Prompt: “A wide, realistic but fictional street-level view of a busy Indian urban intersection in daylight, motorcycles and pedestrians approaching a zebra crossing, no accident, no visible faces, no readable number plates, documentary camera framing.” Add an on-screen label `ILLUSTRATIVE AI-GENERATED SCENE` for the entire clip.
2. Record the actual dashboard and AI pipeline with OBS Studio or Windows screen recording.
3. Record the actual ESP32 display with a phone camera. Keep the command and acknowledgement visible in a terminal or UI if possible.
4. Capture the actual SUMO simulation and keep `SIMULATION` visible.
5. Record narration in a quiet room. AI noise reduction or voice cleanup may be used; do not generate fake claims or results.
6. Edit in a video editor, add concise captions (`DETECT → TRACK → PREDICT → WARN → REQUEST → VERIFY`) and remove dead time.
7. Export MP4 at 1080p or 720p, 16:9, and check that the duration is no more than 120 seconds.

## If a module is not ready

Show it separately and label it accurately as `DETECTION PROTOTYPE`, `HARDWARE TEST`, `SUMO SIMULATION`, or `DASHBOARD SAMPLE DATA`. Do not edit a video to imply the full end-to-end system works if it does not.
