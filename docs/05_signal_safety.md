# 05 - Traffic Signal Scope and Optional Offline SUMO Evaluation

## 1. Scope decision for this hackathon submission

SafePhase AI does **not** control public traffic signals or vehicles. The proposed intervention in the current idea is a local advisory warning (LED, buzzer or screen) for an approaching road user. Existing statutory signals remain unchanged.

The integrated dashboard labels signal phase as unavailable and unconnected. Older illustrative signal components remain in the repository but are not rendered by the main app. SUMO may be used later as an offline research tool to compare hypothetical pedestrian timing scenarios, but it is not part of the integrated processing pipeline.

## 2. Why signal safety is documented

Signal timing is relevant context for pedestrian safety. Any future experiment involving pedestrian phases must respect the existing controller's phase sequence and be designed with qualified traffic engineers. This document records the boundary so that the prototype is not mistaken for a signal-control system.

## 3. Optional offline SUMO study (future work)

If the team later conducts an offline simulation, use Eclipse SUMO with a documented intersection network and repeatable random seeds. Compare:

- A: fixed-time signal baseline;
- B: pedestrian-actuated baseline, if configured;
- C: a research-only pedestrian demand scenario designed and reviewed by the team.

Report pedestrian waiting time, vehicle delay, queue length and any surrogate safety measure separately. Label all outputs as simulation, not field results. Do not use simulated results to claim a reduction in real accidents.

Useful official references:
- [SUMO downloads](https://eclipse.dev/sumo/docs/Downloads.html)
- [TraCI pedestrian crossing tutorial](https://eclipse.dev/sumo/docs/Tutorials/TraCIPedCrossing.html)
- [TraCI traffic-light tutorial](https://eclipse.dev/sumo/docs/Tutorials/TraCI4Traffic_Lights.html)

## 4. Non-negotiable safety boundary

- No connection to public traffic-signal cabinets or controller networks.
- No direct signal-phase commands from the AI prototype.
- No modification of statutory signal indications.
- No shortening or bypassing of clearance intervals in any future offline scenario.
- A real signal-control study would require approval and supervision by the relevant road authority and qualified traffic engineers; it is outside this hackathon prototype.
