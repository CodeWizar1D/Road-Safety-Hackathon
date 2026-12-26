# 04 — Hardware: ESP32 Advisory Warning Demonstrator

## 1. Selected reference build

The hardware proof of concept is a low-voltage tabletop warning sign, not outdoor roadside equipment.

| Part | Selected reference | Function |
|---|---|---|
| Controller | ESP32-DevKitC V4-compatible ESP32-WROOM development board | Reads serial JSONL commands and controls outputs |
| Text display | MAX7219 4-in-1 8x32 LED matrix module | Scrolls advisory text such as `SLOW DOWN` |
| Logic level interface | 74AHCT125 quad buffer | Converts 3.3V ESP32 signals to 5V-compatible logic for the MAX7219 interface |
| Indicator | 5mm amber LED + 330Ω series resistor | Local warning-state indicator |
| Supply | Regulated 5V, 2A adapter for matrix/level shifter | Supplies display current |
| Programming | USB data cable | Powers/programs ESP32 and carries serial messages |
| Assembly | Breadboard, jumper wires, small enclosure | Tabletop build |

The ESP32 board is powered from USB. The LED matrix and level shifter use the separate 5V adapter. Join the grounds. Do not power the matrix from the ESP32 3.3V pin. Check the actual module pin labels and current rating before connecting power.

## 2. Wiring reference

### MAX7219 through 74AHCT125

| ESP32 pin | 74AHCT125 input | 74AHCT125 output | MAX7219 pin |
|---|---|---|---|
| GPIO23 (MOSI) | 1A | 1Y | DIN |
| GPIO18 (SCLK) | 2A | 2Y | CLK |
| GPIO25 (CS) | 3A | 3Y | CS/LOAD |
| 3.3V logic | Not connected to VCC | — | — |

- Power 74AHCT125 VCC from 5V and GND from common ground.
- Tie the output-enable pins for the three used channels to GND (enabled).
- Place a 0.1µF decoupling capacitor between 74AHCT125 VCC and GND near the IC.
- Power MAX7219 VCC from the regulated 5V supply and GND from common ground.
- Confirm the MAX7219 board's connector labels; module layouts vary.

### Amber indicator LED

Use ESP32 GPIO26 → 330Ω resistor → LED anode; LED cathode → GND. This is for a small indicator LED only. Do not connect a high-current beacon directly to a GPIO. If a larger lamp is later used, drive it through a correctly rated transistor/MOSFET and separate supply.

### Important electrical rules

- ESP32 GPIO is 3.3V logic and is not 5V tolerant.
- The level shifter protects the 3.3V-to-5V display interface.
- Do not connect external 5V to an ESP32 GPIO.
- Keep power off while wiring.
- Use one power source per ESP32 board; for this reference build, USB powers the ESP32 while the separate 5V supply powers the display/level shifter. Only the grounds are shared.
- Do not connect this tabletop assembly to mains wiring, roadside infrastructure or a real signal controller.

## 3. Firmware communication

Use USB serial at **115200 baud**, one JSON object per line (JSONL), UTF-8, newline terminated. The backend sends a warning command; firmware validates the schema, checks duplicate IDs and duration, activates the display, then replies with an acknowledgement line.

Command example:

```json
{"schema_version":"1.0","message_id":"cmd-0001","event_id":"evt-0001","command":"DISPLAY_WARNING","risk_level":"HIGH","approach":"NORTH","display_text":"SLOW DOWN","duration_ms":3000}
```

Acknowledgement example:

```json
{"schema_version":"1.0","message_id":"cmd-0001","device_id":"esp32-warning-01","status":"DISPLAY_ACTIVE","fault":null,"device_uptime_ms":18420}
```

Allowed `risk_level` values are `HIGH` and `CRITICAL`. Allowed commands are `DISPLAY_WARNING` and `CLEAR_WARNING`. Firmware must cap display duration at 3,000 ms for the first prototype and turn the display off automatically at expiry. Duplicate message IDs must not restart an active warning.

## 4. Display states

| Input state | Display action |
|---|---|
| `NORMAL` | Display off / neutral standby |
| `ELEVATED` | Dashboard only; no physical warning |
| `HIGH` | Amber scrolling `SLOW DOWN` |
| `CRITICAL` | Amber scrolling `PEDESTRIAN AHEAD` with faster indicator pattern |
| `UNKNOWN` or device fault | No active warning; report fault/degraded state to dashboard |

Do not use a red/amber/green traffic-light pattern. The device is an advisory message board, not a statutory traffic signal.

## 5. Firmware state machine

```mermaid
stateDiagram-v2
    [*] --> BOOT
    BOOT --> IDLE: self-check passes
    BOOT --> FAULT: self-check fails
    IDLE --> ACTIVE: valid non-expired command
    ACTIVE --> IDLE: duration expires / clear command
    IDLE --> IDLE: duplicate / invalid command rejected
    ACTIVE --> ACTIVE: new event ignored until current expires
    FAULT --> IDLE: reset and self-check passes
```

On reset or serial disconnect, the display defaults to off. The device must not retain a warning indefinitely.

## 6. Build and test sequence

1. Power the ESP32 by USB only and confirm its serial port.
2. Power the MAX7219 and 74AHCT125 from the regulated 5V supply with common ground.
3. Verify level-shifter wiring before connecting the matrix.
4. Flash firmware that prints a boot line and listens for JSONL.
5. Send a `HIGH` test command from a serial terminal.
6. Confirm the display scrolls `SLOW DOWN` and the amber LED turns on.
7. Confirm a matching JSON acknowledgement is returned.
8. Send a duplicate and malformed command; confirm both are rejected safely.
9. Confirm the display turns off after the duration expires.
10. Disconnect serial and confirm the system reports the device offline.

## 7. Acceptance tests

| Test | Pass condition |
|---|---|
| Power-up | Board boots and prints device ID without repeated resets |
| Valid command | Display and indicator activate within the measured response time |
| Invalid JSON | No display activation; firmware reports `INVALID_MESSAGE` |
| Duplicate ID | Command ignored and logged |
| Expiry | Display clears at configured timeout |
| Serial disconnect | Backend marks device offline; no false acknowledgement |
| Reconnect | Device reports ready and accepts a new command |

Measured values belong in `docs/07_test_plan.md` after physical testing.

## 8. Safety boundary

This build is not weatherproof, road-certified or tested for EMC, surge, visibility, driver comprehension or outdoor operation. It must remain a tabletop demonstration unless separately engineered and approved by the responsible road authority.
