"""Balance bot in MuJoCo, running the same control law as simulation/sketch.ino.

  mjpython run.py          open the 3D window
  python3 run.py --test    run the checks without a window
"""
import math, os, sys, time
import numpy as np
import mujoco

HERE = os.path.dirname(os.path.abspath(__file__))
KP, KI, KD, KV = 200.0, 3000.0, 10.0, 8.0
KVI = 8.0                                        # extra lean that builds up on slopes
MAX_SPEED = 6000.0                               # steps per second
RAD_PER_STEP = 2 * math.pi / (200 * 8)           # 1/8 microstepping
METRES_PER_STEP = RAD_PER_STEP * 0.046


class Bot:
    def __init__(self, kp=KP, ki=KI, kd=KD, kv=KV):
        self.m = mujoco.MjModel.from_xml_path(os.path.join(HERE, "robot.xml"))
        self.d = mujoco.MjData(self.m)
        self.chassis = self.m.body("chassis").id
        self.gains = kp, ki, kd, kv
        self.rng = np.random.default_rng(1)
        self.reset()

    def reset(self):
        mujoco.mj_resetData(self.m, self.d)
        a = 0.035                                # start leaning 2 degrees
        root = self.m.joint("root").qposadr[0]
        self.d.qpos[root + 3:root + 7] = [math.cos(a / 2), 0, math.sin(a / 2), 0]
        mujoco.mj_forward(self.m, self.d)
        self.angle, self.integral, self.speed, self.wheel = 2.0, 0.0, 0.0, 0.0
        self.drive, self.turn, self.push_left, self.n = 0.0, 0.0, 0, 0
        self.trim = 0.0

    def tilt(self):
        """True forward lean in degrees."""
        R = self.d.xmat[self.chassis].reshape(3, 3)
        fwd = np.array([R[1, 1], -R[0, 1], 0.0])  # horizontal, square to the axle
        fwd /= np.linalg.norm(fwd) or 1.0
        return math.degrees(math.atan2(R[:, 2] @ fwd, R[2, 2]))

    def control(self, dt=0.005):
        kp, ki, kd, kv = self.gains
        gyro = math.degrees(self.d.sensor("gyro").data[1]) + self.rng.normal(0, 0.1)
        ax, _, az = self.d.sensor("acc").data
        acc = math.degrees(math.atan2(-ax, az)) + self.rng.normal(0, 0.5)
        self.angle = 0.98 * (self.angle + gyro * dt) + 0.02 * acc
        self.wheel += 0.05 * (self.speed * METRES_PER_STEP - self.wheel)
        slow = self.drive - self.wheel            # positive: slower than asked
        self.trim = max(-10.0, min(10.0, self.trim + KVI * slow * dt)) if kv else 0.0
        lean = max(-12.0, min(12.0, kv * slow + self.trim))
        error = self.angle - lean
        if abs(error) > 45:
            self.speed, self.integral, self.trim = 0.0, 0.0, 0.0
        else:
            self.integral += error * dt
            if ki > 0:
                self.integral = max(-MAX_SPEED / ki, min(MAX_SPEED / ki, self.integral))
            self.speed = kp * error + ki * self.integral + kd * gyro
            self.speed = max(-MAX_SPEED, min(MAX_SPEED, self.speed))
        base = self.speed * RAD_PER_STEP
        self.d.ctrl[:] = [base - self.turn, base + self.turn]

    def push(self, newtons=1.5):
        self.push_force, self.push_left = newtons, 100   # for 0.1 s

    def step(self):
        if self.n % 5 == 0:                      # 200 Hz, as in the sketch
            self.control()
        self.d.xfrc_applied[self.chassis, :] = 0
        if self.push_left > 0:
            fwd = self.d.xmat[self.chassis].reshape(3, 3)[:, 0]
            self.d.xfrc_applied[self.chassis, :3] = fwd * self.push_force
            self.push_left -= 1
        mujoco.mj_step(self.m, self.d)
        self.n += 1


def trial(seconds=10, push=0.0, drive=0.0, **gains):
    b = Bot(**gains)
    worst = 0.0
    for i in range(int(seconds * 1000)):
        if i == 2000:
            b.drive = drive
        if i == 5000 and push:
            b.push(push)
        b.step()
        worst = max(worst, abs(b.tilt()))
        if abs(b.tilt()) > 45:
            return f"FELL at {i / 1000:.1f} s"
    x, y = b.d.body("chassis").xpos[:2]
    return f"stayed up, worst tilt {worst:.1f} deg, ended {x:+.2f} m from start"


def test():
    print("old sketch (60, 0, 2) :", trial(kp=60, ki=0, kd=2, kv=0))
    print("tuned, standing       :", trial())
    for f in (0.5, 1, 1.5, 2, 3):
        print(f"tuned, {f} N push      :", trial(push=f), "| backwards:", trial(push=-f))
    print("tuned, drive 0.15 m/s :", trial(drive=0.15))
    b, top = Bot(), 0.0
    b.drive = 0.15
    for i in range(30000):
        b.step()
        x, _, z = b.d.body("chassis").xpos
        top = max(top, z)
        if x > 3.4:
            b.drive = 0.0
        if abs(b.tilt()) > 45:
            break
    print("ramp                  :", "climbed and came down" if x > 3.2 and top > 0.12 and abs(b.tilt()) < 45 else "FAILED")


def window():
    import mujoco.viewer
    b = Bot()

    def key(k):
        if k == 265: b.drive = min(0.15, b.drive + 0.05)      # up
        elif k == 264: b.drive = max(-0.15, b.drive - 0.05)   # down
        elif k == 263: b.turn = min(6.0, b.turn + 1.5)        # left
        elif k == 262: b.turn = max(-6.0, b.turn - 1.5)       # right
        elif k == 257: b.push()                               # enter
        elif k == 259: b.reset()                              # backspace

    print("Up/Down: speed   Left/Right: turn   Enter: push   Backspace: reset")
    with mujoco.viewer.launch_passive(b.m, b.d, key_callback=key,
                                      show_left_ui=False, show_right_ui=False) as v:
        v.cam.type = mujoco.mjtCamera.mjCAMERA_TRACKING
        v.cam.trackbodyid = b.chassis
        v.cam.distance, v.cam.azimuth, v.cam.elevation = 0.9, 55, -20
        while v.is_running():
            start = time.time()
            with v.lock():
                for _ in range(16):
                    b.step()
            v.sync()
            time.sleep(max(0, 0.016 - (time.time() - start)))


if __name__ == "__main__":
    test() if "--test" in sys.argv else window()
