# ESP32 advisory warning prototype

Stage 3 adds firmware source for one low-current indicator LED and an optional buzzer, plus a Python USB-serial adapter. The firmware and adapter have not been compiled/flashed or tested on a physical board. This is an advisory tabletop device only; it cannot control signals, vehicles or roadside equipment.

## Parts and wiring

- ESP32 development board with USB data connection.
- Amber LED and series resistor sized for the selected GPIO, or a transistor driver for a higher-current LED.
- Optional low-current active buzzer, or a suitable transistor driver if its current exceeds the GPIO rating.
- Jumper wires and breadboard for a tabletop test.

Choose GPIOs for the exact board and wiring. The firmware intentionally fails to compile until `SAFEPHASE_LED_PIN` is defined. `SAFEPHASE_BUZZER_PIN` is optional and defaults to `-1` (disabled). Do not wire a high-current lamp or buzzer directly to a GPIO. Follow `wiring_reference.md`; do not connect this prototype to public infrastructure.

## Firmware build

Use Arduino IDE or Arduino CLI with an ESP32 board package and ArduinoJson 6.x installed. Set the LED GPIO in `esp32_warning.ino`; set the buzzer GPIO or leave it disabled. Select the exact ESP32 board and its USB serial port before compiling and flashing. The firmware listens at 115200 baud for one UTF-8 JSON object per line.

Commands use `schemas/warning_command.schema.json`: `LOW`, `MEDIUM`, `HIGH` and `CLEAR`. The device returns a matching acknowledgement using `schemas/device_ack.schema.json`. Warning leases are limited to 5 seconds and expire with outputs off, so loss of serial communication cannot leave an alert latched indefinitely. `CLEAR` always turns outputs off. Invalid commands are rejected and do not change outputs.

The LED patterns are slow pulse (LOW), faster pulse (MEDIUM) and steady on (HIGH). The optional buzzer beeps only for HIGH. No display matrix is driven by this firmware.

## Python serial adapter

Install the project dependencies, configure the serial port in `config/hardware.example.yaml`, and explicitly open the device in a caller:

```python
from safephase.hardware import HardwareConfig, WarningSerialAdapter

adapter = WarningSerialAdapter.open(HardwareConfig.from_yaml("config/hardware.example.yaml"))
try:
    response = adapter.consume(stage2_result)
    # Call adapter.clear() only on an explicit clear decision.
finally:
    adapter.close()
```

`MockSerialDevice` supports automated tests without a board. Empty Stage 2 event lists do not imply CLEAR. Missing, malformed or mismatched acknowledgements are not reported as successful activation; an explicitly reopened port is needed after a disconnect/timeout.

## Physical test checklist

1. Keep the board and outputs on a tabletop, away from traffic equipment.
2. Verify selected GPIOs, LED polarity/resistor and buzzer current before powering.
3. Flash firmware and check the selected COM port at 115200 baud.
4. Send one command for each of LOW, MEDIUM, HIGH and CLEAR; verify the LED/buzzer pattern and matching acknowledgement.
5. Try malformed JSON, invalid state, invalid duration and duplicate message ID; verify rejection and safe output behavior.
6. Stop sending commands during an active warning and verify outputs turn off when the lease expires.
7. Unplug USB during an active warning; verify the output lease expires and the Python adapter marks the connection offline.
8. Record board model, pin wiring, firmware/library versions and observed results before describing any physical functionality as tested.

No physical test has been completed or claimed in this repository.
