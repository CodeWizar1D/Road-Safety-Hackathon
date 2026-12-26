# ESP32 LED and optional buzzer wiring reference

This is a pin-selection guide, not a tested board-specific wiring diagram. Select GPIOs only after checking the exact ESP32 board pinout. Firmware requires `SAFEPHASE_LED_PIN`; `SAFEPHASE_BUZZER_PIN` may stay `-1` to disable the buzzer.

## Indicator LED

Selected ESP32 GPIO → current-limiting resistor → LED anode; LED cathode → GND. Choose the resistor for the LED and GPIO current limits. For a lamp or LED assembly that exceeds the GPIO rating, use a correctly rated transistor/MOSFET driver and separate supply. Never connect a high-current roadside beacon directly to a GPIO.

## Optional buzzer

If used, connect only a low-current active buzzer compatible with the selected GPIO, with its return to GND. Use a transistor driver for a load above the GPIO current rating. Configure the matching `SAFEPHASE_BUZZER_PIN`; leave it at `-1` when omitted.

## Power and safety

- Power the ESP32 through its supported USB input for the tabletop test.
- Check the board pinout and logic voltage before wiring.
- Keep exposed conductors and the assembly away from road equipment, mains and outdoor use.
- Do not connect to traffic signals, vehicles or other infrastructure.
- The current firmware drives only the status LED and optional buzzer. It does not drive the previously proposed MAX7219 matrix display.

## Serial protocol

USB serial at 115200 baud; newline-delimited UTF-8 JSON. Commands and acknowledgements are defined in `schemas/warning_command.schema.json` and `schemas/device_ack.schema.json`. The ESP32 warning lease expires after at most 5 seconds and leaves outputs off if new valid commands stop.
