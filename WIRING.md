# Wiring

Planned wiring for the real robot. Not yet built or tested.

```mermaid
flowchart LR
  BAT[Battery 11.1 V 3S] --> SW[Power switch]
  SW --> DRV[2x A4988 drivers]
  SW --> BUCK[LM2596 buck, set to 5 V]
  BUCK --> ESP[ESP32]
  MPU[MPU-6050] <--> ESP
  ESP --> DRV
  DRV --> MOT[2x NEMA 17 motors]
```

## Signals (match `simulation/sketch.ino`)

| From | To ESP32 |
|---|---|
| MPU VCC, GND | 3V3, GND |
| MPU SDA, SCL | GPIO 21, GPIO 22 |
| Left driver STEP, DIR | GPIO 25, GPIO 26 |
| Right driver STEP, DIR | GPIO 32, GPIO 33 |

## Each A4988 driver

| Pin | Connect to |
|---|---|
| VMOT and the GND next to it | Battery through the switch, 100 uF capacitor across them |
| VDD and the GND next to it | ESP32 3V3, GND |
| MS1, MS2 | 3V3 |
| MS3 | GND |
| RESET, SLEEP | Joined to each other |
| 1A, 1B | One motor coil |
| 2A, 2B | The other motor coil |

## Before powering on
- Set the buck to 5 V with a multimeter **before** connecting it to the ESP32 5V/VIN pin.
- Join all grounds: battery, buck, ESP32, sensor and both drivers.
- The capacitor's striped side goes to GND.
- Find each motor coil with a continuity test; wire colours vary.
- Disconnect the buck from the ESP32 while USB is plugged in.
- Never unplug a motor while powered.
- Set each driver's current limit before running a motor for long.
