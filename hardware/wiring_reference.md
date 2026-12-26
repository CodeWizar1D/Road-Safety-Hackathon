# SafePhase AI — ESP32 Tabletop Wiring Reference

## Selected parts

- ESP32-DevKitC V4-compatible ESP32-WROOM development board.
- MAX7219 4-in-1 8x32 LED matrix (5V module).
- 74AHCT125 logic-level buffer.
- 5mm amber LED and 330Ω resistor.
- Regulated 5V 2A supply for the display/logic buffer.
- USB data cable for the ESP32.
- Breadboard and jumper wires.

## Connections

### ESP32 to 74AHCT125 inputs

| ESP32 | Buffer input | Buffer output | Display |
|---|---|---|---|
| GPIO23 | 1A | 1Y | DIN |
| GPIO18 | 2A | 2Y | CLK |
| GPIO25 | 3A | 3Y | CS/LOAD |

Tie the active-low output-enable pins for these channels to GND. Power the 74AHCT125 from 5V and common GND. Add a 100nF bypass capacitor close to the IC supply pins.

### Display power

- MAX7219 VCC → regulated 5V supply.
- MAX7219 GND → supply GND.
- 74AHCT125 GND → same GND.
- ESP32 GND → same GND.
- ESP32 remains USB-powered for this reference build.

### Amber status LED

GPIO26 → 330Ω resistor → LED anode; LED cathode → GND. This is a small indicator only. A larger lamp requires a separately rated driver stage.

## Power and safety checks

1. Disconnect all power before wiring.
2. Confirm the exact module pin labels; clones may use different connector orientation.
3. Do not drive 5V logic signals directly into ESP32 GPIO pins.
4. Do not power the matrix from the ESP32 3.3V pin.
5. Use a regulated 5V supply with adequate current for the matrix.
6. Share ground between separately powered signal interfaces.
7. Keep the assembly on a tabletop. Never wire it to public traffic infrastructure or mains equipment.

## Serial protocol

115200 baud, newline-delimited JSON. Commands and acknowledgements follow `schemas/warning_command.schema.json` and `schemas/device_ack.schema.json`.
