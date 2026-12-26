# SafePhase AI - Idea Submission

**Hackathon:** Road Safety Hackathon 2027  
**Selected theme:** Theme 02 - Protecting Two-Wheeler Riders and Pedestrians  
**Team:** Quantum Forge  
**Project tagline:** Predict. Protect. Coordinate.

## 1. Theme

**Theme 02: Protecting Two-Wheeler Riders and Pedestrians.** SafePhase AI focuses on early local warnings at mixed-traffic intersections, especially where pedestrian crossings and two-wheeler movements intersect.

## 2. Problem definition

At busy mixed-traffic intersections, pedestrians and two-wheeler riders may not see a turning or approaching road user in time because of traffic density, large-vehicle occlusion and roadside sightline obstructions. An affordable system is needed to identify developing path conflicts and provide an explainable local warning without replacing existing traffic signals or taking control of vehicles.

## 3. Road users and place

The initial scope is one representative Indian mixed-traffic intersection. Primary road users are pedestrians at marked or informal crossings and two-wheeler riders moving through or turning across those crossings. The initial observation focus is the evening period, 6:00-9:00 PM. The Ministry of Road Transport and Highways (MoRTH) 2025 report records 106,981 accidents (21.2% of the annual total) during this time window across all road users and locations; this statistic is context, not an intersection-specific estimate.

## 4. Proposed solution

A fixed camera or permitted video observes the intersection. A YOLO-family detector identifies road users and a multi-object tracker follows their movement. The system checks whether trajectories enter the same configured conflict zone at close times, using time-to-collision (TTC) where the motion geometry supports it and post-encroachment time (PET) for retrospective conflict assessment. When a configured risk rule is met and input quality is sufficient, the prototype requests an advisory warning on a local LED, buzzer or screen and records an explainable event. The system does not control public traffic signals or vehicles.

## 5. Novelty

Computer-vision traffic analysis is an active research area; SafePhase AI does not claim to invent AI traffic monitoring or near-miss analysis. The project explores a low-cost, locally explainable warning demonstrator that identifies which road users and which conflict zone triggered an alert. The system is designed for a single mixed-traffic intersection and can be recalibrated for controlled tests at another location. Its alert logic includes data-quality checks so uncertain tracks do not automatically produce a warning.

## 6. Road safety impact

The target outcome is timely warnings in controlled tests at one intersection. The prototype evaluation targets are:

- Detection precision and recall: at least 80% each on a manually labelled test set.
- Tracking continuity: at least 80% of reviewed clips meet the defined continuity criterion.
- Scripted conflict detection: at least 80% of annotated conflict scenarios flagged.
- Warning lead time: at least 2 seconds before the closest-approach point in eligible scenarios.
- False warnings: no more than one alert in ten reviewed no-conflict clips.
- Processing delay: below 0.5 seconds from frame capture to warning command in the test setup.

These are proposed targets, not measured results. The project will report precision, recall, tracking continuity, lead time, false alerts and latency. A prototype test does not prove a reduction in real-world crashes.

## 7. Evidence

The MoRTH *Road Accidents in India 2025* report, as cited in the team's pitch deck, reports that two-wheeler occupants represented 47.7% of road deaths and pedestrians 20.4%, together 68.1%. It also reports 106,981 accidents (21.2%) in the 6:00-9:00 PM period across all road users and locations, and 19.4% of deaths at specified junctions. These national statistics establish the importance of the selected road-user group; they do not by themselves establish the risk at the team's eventual test site. Patel, Hosseini and Jalayer (2023) describe proactive intersection safety evaluation using surrogate safety measures and non-compliance behaviour.

## 8. Feasibility

A student team can build a controlled demonstration using an existing laptop, a webcam or permitted recorded video, an open-source computer-vision workflow, and a low-voltage warning device. The pitch-deck planning estimate is INR 2,350-4,750, with an allowance up to INR 6,000; local prices must be confirmed before purchase. The estimate assumes an existing laptop and excludes cloud services, professional camera equipment, roadworks and permissions. Deployment beyond controlled testing would require site permission, privacy review, engineering validation and supervision by the relevant authorities.

## Safety and privacy boundaries

The prototype is advisory only. It does not control public traffic signals or vehicles. It does not use face recognition or number-plate recognition. Shared footage should be permissioned and blurred where practical. Night, rain, glare, occlusion, camera movement, false alarms and driver response remain limitations to evaluate.

## References

1. Ministry of Road Transport and Highways (MoRTH), *Road Accidents in India 2025*, official report: https://morth.gov.in/backend/documents/uploaded/Road%20Accidents%20in%20India%202025.pdf
2. Patel, D., Hosseini, P., & Jalayer, M. (2023). “A framework for proactive safety evaluation of intersection using surrogate safety measures and non-compliance behavior.” *Accident Analysis & Prevention*, 192, 107264. https://doi.org/10.1016/j.aap.2023.107264
3. MoRTH road-safety publications: https://morth.nic.in/
