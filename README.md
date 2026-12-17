# Self-Balancing Robot

A two-wheeled robot that stays upright by driving its wheels under itself whenever it starts to fall.
Built solo around an ESP32, an MPU-6050 tilt sensor and two NEMA 17 stepper motors, with a 3D-printed frame.

<p align="center">
  <img src="render/robot-hero.png" width="480" alt="Blender design render of the robot">
  <br><em>Design render (Blender), not a photo of a finished build</em>
</p>

[10-second animation](render/robot-anim.mp4) (hand animated in Blender, not a physics test)

[15-second design film](render/robot-film.mp4) (also animated by hand)

**Status:** designed and simulated. The physical robot is not assembled or tested yet.

## How it works

200 times a second the ESP32:

1. **Reads the tilt** from the MPU-6050, blending gyroscope and accelerometer with a complementary filter.
2. **Decides a wheel speed** with a PID controller.
3. **Drives both motors** with step pulses through A4988 drivers.

A second, gentler correction leans the robot against drift so it stays in place and can climb slopes.
The gyroscope is calibrated at startup.

## Simulation

<p align="center">
  <img src="media/portfolio/sim-ramp.png" width="560" alt="The robot on a ramp in MuJoCo">
</p>

The controller was tested in [MuJoCo](https://mujoco.org) before any hardware:

| Test | Result in simulation |
|---|---|
| First settings (Kp 60, Ki 0, Kd 2) | Fell after 1 s |
| Current settings (Kp 200, Ki 3000, Kd 10) | Stays up and holds position |
| Pushes up to 3 N, front and back | Recovers |
| 10% ramp | Climbs and comes down |

**What I learned:** because the code sets wheel *speed* from tilt, it cannot balance without integral gain.
Weights and motor strength in the model are estimates, so the real robot will need retuning.

```bash
pip install mujoco
mjpython sim-mujoco/run.py          # 3D window (macOS): arrows drive, Enter pushes
python3 sim-mujoco/run.py --test    # automated checks, no window
```

## Design

Three shelves on posts, motors underneath and the battery on top. Modelled in Onshape.

| Wheel | Motor mount | Bottom shelf |
|---|---|---|
| <img src="media/portfolio/wheel.png" width="230" alt="Wheel"> | <img src="media/portfolio/motor-mount.png" width="200" alt="Motor mount"> | <img src="media/portfolio/bottom-shelf.png" width="300" alt="Bottom shelf"> |

| File in `stl/` | Copies |
|---|---|
| `shelf.stl` | 2 |
| `bottom-shelf.stl` | 1 |
| `post.stl` | 8 |
| `motor-mount.stl` | 2 |
| `wheel.stl` | 2 |

PLA, 0.2 mm layers, 30% infill, 3 walls. Test-print one mount and one wheel first: the fit is unproven.

## Electronics

| Part | Qty |
|---|---|
| ESP32 dev board | 1 |
| MPU-6050 | 1 |
| NEMA 17 stepper motor | 2 |
| A4988 driver (1/8 microstepping) | 2 |
| 3S Li-ion battery and matching charger | 1 |
| LM2596 buck converter (set to 5 V) | 1 |
| 100 uF capacitor | 2 |
| Power switch, battery connector, breadboard, jumper wires | |
| 150 mm M3 threaded rod and nuts, M3 x 8 screws, 2 O-rings for tyres | |

Pin connections and safety checks are in [WIRING.md](WIRING.md).

## Try the circuit

Create an ESP32 project on [Wokwi](https://wokwi.com), paste in `simulation/sketch.ino` and
`simulation/diagram.json`, press Play, then move the MPU6050's sliders. Wokwi checks the code and wiring
only; it has no physics. [First run](media/v0-simulation.mov).

## Roadmap

- [x] Firmware and circuit in Wokwi
- [x] CAD and STL export
- [x] Physics simulation
- [ ] Test prints and fit check
- [ ] Wire and test the electronics
- [ ] Assemble and tune
- [ ] Phone control
- [ ] Demo video

## Repository

| Folder | Contents |
|---|---|
| `simulation/` | ESP32 firmware and Wokwi circuit |
| `stl/` | Printable parts |
| `sim-mujoco/` | Physics simulation running the same control law |
| `world/` | Earlier browser simulation (older controller, simplified physics) |
| `render/` | Blender script, scene and renders |
| `media/` | CAD progress screenshots and clips |
