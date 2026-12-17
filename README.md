# Self-Balancing Robot

A two-wheeled inverted pendulum robot built on an ESP32. An MPU6050 measures tilt,
a PID controller decides how fast to drive two stepper motors, and the wheels move
under the falling body to catch it.

**Status:** designed and simulated. Hardware not built or test-printed yet.

![Blender design render of the robot](render/robot-hero.png)

![Robot climbing a ramp in the MuJoCo simulation](media/portfolio/sim-ramp.png)

## Files
- `simulation/` - ESP32 firmware and Wokwi circuit
- `WIRING.md` - wiring diagram and pin tables
- `stl/` - printable parts (see print list below)
- `sim-mujoco/` - physics simulation running the same control law as the firmware
- `world/` - earlier browser simulation (older controller, simplified physics)
- `media/` - CAD progress screenshots and simulation clips
- `render/` - Blender design render and the script that builds it

To run the circuit: create an ESP32 project on https://wokwi.com, paste in `sketch.ino`
and `diagram.json`, press Play, then drag the MPU6050 Acceleration Y slider.

To run the physics simulation on macOS: `pip install mujoco`, then `mjpython sim-mujoco/run.py`
(`python3 sim-mujoco/run.py --test` for the automated checks).

## Print list
| File | Copies |
|---|---|
| shelf.stl | 2 |
| bottom-shelf.stl | 1 |
| post.stl | 8 |
| motor-mount.stl | 2 |
| wheel.stl | 2 |

## Parts (about $60-80)
| Part | Notes |
|---|---|
| ESP32 dev board | Bluetooth and Wi-Fi for later |
| MPU6050 | Tilt sensor |
| 2x NEMA 17 stepper motors | |
| 2x A4988 or TMC2209 drivers | |
| 3S LiPo or 3x 18650, plus charger | 11.1V |
| Buck converter, power switch, XT60 | 12V to 5V |
| Breadboard, perfboard, wires, M3 screws, 4x M3 threaded rod, 100uF capacitors | |
| 3D-printed chassis and wheels | TPU or O-ring tyres |

On the real robot each A4988 also needs battery power on VMOT and GND, with a
100uF capacitor across those pins.

## Timeline
- [ ] Week 1: order parts, sketch chassis, read IMU angles
- [ ] Week 2: first chassis print, spin motors, tilt filter
- [ ] Week 3: assemble, first PID loop
- [ ] Week 4: tune PID, fix mechanical problems
- [ ] Week 5: Bluetooth control
- [ ] Week 6: final print, demo video, write-up

## Build log
- Simulation working: motors respond to tilt in Wokwi ([v0 clip](media/v0-simulation.mov)).

- CAD: shelves, posts, motor mounts and wheels modelled in Onshape.
- Simulation: with `Ki = 0` the robot fell in about 1 s; adding integral gain and a
  drift correction made it balance, take pushes and climb a ramp (in simulation only).

## To document
- [ ] Photos of each CAD version and print, including failures
- [ ] Wiring diagram
- [ ] Tilt-angle graph before and after tuning
- [ ] Clips of early failures and the final balancing robot
- [ ] 1-2 minute demo video
