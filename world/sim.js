// Robot physics + a port of the control law in simulation/sketch.ino.
// Masses and heights (above the motor axle, metres) are estimates from the CAD and product listings.
const G = 9.81, R = 0.046;                       // wheel radius incl. rubber band
const BODY = [                                   // [mass kg, height m]
  [0.70, 0.000], [0.04, 0.028], [0.033, 0.092], [0.033, 0.156],
  [0.10, 0.095], [0.06, 0.100], [0.17, 0.171]];  // motors, shelves, rods+posts, electronics, battery
const M = BODY.reduce((s, b) => s + b[0], 0);
const L = BODY.reduce((s, b) => s + b[0] * b[1], 0) / M;
const I = BODY.reduce((s, b) => s + b[0] * b[1] * b[1], 0) + 0.0005; // about the axle
const WHEELS = 0.08;
const A_MAX = 2 * 0.30 / (R * (M + WHEELS));     // stepper torque limit

function makeRobot(p) {
  return { p, th: 0, w: 0, v: 0, est: 0, integ: 0, cmd: 0, vf: 0, t: 0, ctrl: 0, fallen: false, seed: 1 };
}
function noise(r) { r.seed = (r.seed * 16807) % 2147483647; return r.seed / 2147483647 - 0.5; }

// one 1 ms step; slope = ground angle along the heading (rad), drive = wanted speed (m/s)
function step(r, slope, drive) {
  const dt = 0.001, p = r.p, D = 180 / Math.PI;
  const mps = 2 * Math.PI * R / (200 * p.micro);   // metres per step
  // wheel follows the commanded speed as fast as motor torque allows
  let a = (r.cmd * mps - r.v) / 0.004;
  a = Math.max(-A_MAX, Math.min(A_MAX, a));
  r.v += a * dt;
  const ax = a * Math.cos(slope), az = a * Math.sin(slope);
  const alpha = M * L * ((G + az) * Math.sin(r.th) - ax * Math.cos(r.th)) / I - 0.05 * r.w;
  if (!r.fallen) { r.w += alpha * dt; r.th += r.w * dt; }
  if (Math.abs(r.th) > 1.45) { r.th = Math.sign(r.th) * 1.45; r.w = 0; r.fallen = true; }

  r.ctrl += 1;
  if (r.ctrl >= 5) {                               // 200 Hz, as in the sketch
    r.ctrl = 0;
    const h = 0.005;
    const gyro = r.w * D + noise(r) * 0.3;
    const acc = (r.th - Math.atan2(ax, G + az)) * D + noise(r) * 1.5;
    r.est = 0.98 * (r.est + gyro * h) + 0.02 * acc;
    // hold-position outer loop (NOT in the sketch yet)
    r.vf += 0.05 * (r.v - r.vf);
    const sp = p.hold ? Math.max(-6, Math.min(6, p.kv * (drive - r.vf))) : 0;
    const e = r.est - sp;
    if (Math.abs(e) > 45) { r.cmd = 0; r.integ = 0; }
    else {
      r.integ += e * h;
      const lim = p.max;
      if (p.ki > 0) r.integ = Math.max(-lim / p.ki, Math.min(lim / p.ki, r.integ));
      r.cmd = Math.max(-lim, Math.min(lim, p.kp * e + p.ki * r.integ + p.kd * gyro));
    }
  }
  r.t += dt;
}
if (typeof module !== 'undefined') module.exports = { makeRobot, step, M, L, I, A_MAX, R };
