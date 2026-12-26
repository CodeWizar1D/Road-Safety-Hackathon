# JSON message schemas

The JSON schemas document planned module interfaces. They are contracts for future implementation, not proof that the corresponding API/device services are already running.

- `perception_snapshot.schema.json`: detector/tracker output to risk engine.
- `risk_event.schema.json`: explainable risk event.
- `warning_command.schema.json`: planned tabletop warning-device command.
- `device_ack.schema.json`: acknowledgement returned by the warning device.
- `signal_request.schema.json` and `signal_response.schema.json`: optional offline SUMO research artifacts only. They are not used to control public traffic signals and are not connected to the current browser dashboard.

Validate payloads against the matching schema before integrating modules. Missing metric values must remain `null` until valid camera calibration is available.
