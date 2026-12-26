# JSON message schemas

The JSON schemas document message contracts used by implemented perception/risk/hardware modules and related project interfaces. They do not prove that physical devices, field behavior or every optional interface are validated.

- `perception_snapshot.schema.json`: detector/tracker output to risk engine.
- `risk_event.schema.json`: explainable risk event.
- `warning_command.schema.json`: tabletop warning-device command contract used by the serial adapter/firmware path.
- `device_ack.schema.json`: acknowledgement returned by the warning device.
- `signal_request.schema.json` and `signal_response.schema.json`: optional research artifacts only; no SUMO integration is implemented. They do not control public traffic signals and are not connected to the dashboard.

Validate payloads against the matching schema before integrating modules. Missing metric values must remain `null` until valid camera calibration is available.
