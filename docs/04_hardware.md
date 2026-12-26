# 04 — Stage 3 ESP32 Advisory Warning System

## 1. Implemented software

`hardware/esp32_warning/esp32_warning.ino` contains ESP32 firmware source for one status LED and an optional buzzer. It accepts UTF-8 JSONL at 115200 baud, validates `LOW`, `MEDIUM`, `HIGH` and `CLEAR`, rejects invalid/duplicate/cooldown commands, sends matching acknowledgements and uses a short warning lease. The lease expires with outputs off if serial communication stops. GPIO choices are compile-time configuration; no board pin is assumed. The optional buzzer is disabled by default.

`src/safephase/hardware.py` defines the matching Python adapter and `MockSerialDevice`. It maps Stage 2 `risk_level` values to the same warning state, sends one command, validates the acknowledgement ID/device/state/status, and reports timeout or disconnect as unconfirmed. `consume()` sends only the highest event in a Stage 2 result. Empty results do not automatically clear the warning; `clear()` is explicit.

## 2. Protocol

Each command and acknowledgement is one newline-terminated JSON object. Schemas are `schemas/warning_command.schema.json` and `schemas/device_ack.schema.json`.

```json
{"schema_version":"1.0","message_id":"unique-id","event_id":"risk-000123","state":"HIGH","duration_ms":3000}
```

```json
{"schema_version":"1.0","message_id":"unique-id","device_id":"esp32-warning-01","status":"DISPLAY_ACTIVE","state":"HIGH","fault":null,"device_uptime_ms":18420}
```

The warning state lease must be 250–5000 ms; CLEAR requires zero. LOW produces a slow LED pulse, MEDIUM a faster pulse and HIGH a steady LED with optional buzzer beeps. The firmware has no text display output.

## 3. Configuration and setup

Serial settings are in `config/hardware.example.yaml`. Before building firmware, set `SAFEPHASE_LED_PIN` in the `.ino` file to a suitable GPIO on the exact board. Set `SAFEPHASE_BUZZER_PIN` only when a compatible optional buzzer/driver is wired; `-1` disables it. Firmware refuses to compile until the LED pin is selected.

For a local serial adapter after installing the package:

```python
from safephase.hardware import HardwareConfig, WarningSerialAdapter

adapter = WarningSerialAdapter.open(HardwareConfig.from_yaml("config/hardware.example.yaml"))
result = adapter.consume(stage2_result)
adapter.close()
```

During a real session, use `try/finally` and close the adapter. The mock serial device is used in unit tests and does not simulate electrical or firmware behavior.

## 4. Safe behavior and limitations

- The device is an advisory tabletop indicator only. It cannot affect traffic lights, vehicles or road infrastructure.
- Outputs start off and invalid input leaves the current state unchanged.
- A valid warning expires after its duration, at most 5 seconds; CLEAR turns outputs off immediately.
- Serial open/write/read failures or missing/mismatched acknowledgements are not treated as successful delivery. Reopen the port explicitly after a failure.
- The Python repeat cooldown suppresses duplicate same-state sends; state changes and explicit CLEAR are allowed immediately.
- Firmware source has not been compiled or flashed to a physical ESP32. LED/buzzer operation, serial disconnect behavior and electrical safety remain physically unverified.

See `hardware/README.md` for the physical test checklist and `hardware/wiring_reference.md` for pin-selection and low-voltage wiring guidance.
