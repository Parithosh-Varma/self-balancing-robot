# 15 s vertical "product film" of the robot, cut to a 0.557 s beat. Hand animated, not physics.
#   Blender --background --python film.py -- OUTDIR [frame frame ...]
import bpy, math, os, sys, random
from mathutils import Matrix, Vector

__here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(__here, "scene.py")).read()
exec(src[:src.index('shot("robot-hero"')])          # same parts and layout as the stills
FPS, R = 30, 48.7 * S
pivot = Vector((0, 0, AXLE * S))
random.seed(3)

# ---------------- realism: surfaces ------------------------------------------------
def nodes(m): return m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]

def grain(m, scale, rough_lo, rough_hi, bump=0.0, stretch=(1, 1, 1)):
    N, L, b = nodes(m)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch
    no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = scale; no.inputs["Detail"].default_value = 6
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = rough_lo; mr.inputs["To Max"].default_value = rough_hi
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], no.inputs["Vector"])
    L.new(no.outputs["Fac"], mr.inputs["Value"]); L.new(mr.outputs["Result"], b.inputs["Roughness"])
    if bump:
        bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.01
        L.new(no.outputs["Fac"], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    return no

def layer_lines(m):                                  # 3D-print layers, stacked in Z
    N, L, b = nodes(m)
    g = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ")
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 2 * math.pi / (0.45 * S)
    sn = N.new("ShaderNodeMath"); sn.operation = "SINE"
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.22; bp.inputs["Distance"].default_value = 0.0012
    L.new(g.outputs["Position"], sp.inputs[0]); L.new(sp.outputs["Z"], mul.inputs[0]); L.new(mul.outputs[0], sn.inputs[0])
    L.new(sn.outputs[0], bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])

grain(RED, 9, 0.30, 0.46); layer_lines(RED)
grain(BLACK, 40, 0.34, 0.55, 0.05); grain(RUBBER, 60, 0.62, 0.9, 0.25)
grain(STEEL, 6, 0.18, 0.38, stretch=(1, 14, 14)); grain(PCB, 30, 0.3, 0.55, 0.05)
grain(CELL, 50, 0.45, 0.65, 0.1)

floor = next(o for o in scene.collection.objects if o.type == "MESH" and max(o.dimensions) > 100)
wood = mat("walnut bench", (70, 45, 30), 0.35)
floor.data.materials[0] = wood
no = grain(wood, 2.2, 0.22, 0.42, 0.12, stretch=(0.35, 7, 1))
N, L, b = nodes(wood)
ramp = N.new("ShaderNodeValToRGB")
for el, pos, col in zip(ramp.color_ramp.elements, (0.35, 0.68), ((0.016, 0.007, 0.003, 1), (0.14, 0.066, 0.028, 1))):
    el.position, el.color = pos, col
L.new(no.outputs["Fac"], ramp.inputs["Fac"]); L.new(ramp.outputs["Color"], b.inputs["Base Color"])

# room light from Blender's bundled HDRI; the camera itself sees a dark backdrop
W = scene.world; WN, WL = W.node_tree.nodes, W.node_tree.links
env = WN.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(bpy.utils.system_resource("DATAFILES"), "studiolights", "world", "interior.exr"))
bg = WN["Background"]; WL.new(env.outputs["Color"], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.35
dark = WN.new("ShaderNodeBackground"); dark.inputs["Color"].default_value = (0.012, 0.013, 0.017, 1)
lp = WN.new("ShaderNodeLightPath"); mix = WN.new("ShaderNodeMixShader")
WL.new(lp.outputs["Is Camera Ray"], mix.inputs[0]); WL.new(bg.outputs[0], mix.inputs[1])
WL.new(dark.outputs[0], mix.inputs[2]); WL.new(mix.outputs[0], WN["World Output"].inputs["Surface"])

for o in [o for o in scene.collection.objects if o.type == "LIGHT"]: bpy.data.objects.remove(o)
def area(loc, power, size, color, look=(0, 0, 0.3)):
    l = bpy.data.lights.new("l", "AREA"); l.energy, l.size, l.color = power, size, color
    o = bpy.data.objects.new("l", l); scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); return o
area((-3.5, -3, 3.5), 170, 1.6, (1.0, 0.86, 0.72))       # warm key
area((3.5, 2.5, 2.2), 240, 0.8, (0.55, 0.72, 1.0))       # cool rim
area((-2.5, 3.5, 1.2), 90, 1.0, (1.0, 0.55, 0.35))       # warm kicker
area((3, -3.5, 0.8), 25, 3.0, (0.8, 0.85, 1.0))          # soft fill

# ---------------- details: wiring, lettering, dust ----------------------------------
WIRE = {n: mat("wire " + n, c, 0.35) for n, c in
        {"r": (190, 20, 20), "k": (15, 15, 15), "y": (230, 180, 20), "b": (30, 80, 200), "g": (30, 140, 60), "w": (225, 225, 225)}.items()}
extra = []
def wire(points, colour, radius=0.7):
    cu = bpy.data.curves.new("wire", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = radius * S
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(points) - 1)
    for p, co in zip(sp.bezier_points, points):
        p.co = Vector(co) * S; p.handle_left_type = p.handle_right_type = "AUTO"
    cu.materials.append(WIRE[colour]); o = bpy.data.objects.new("wire", cu); scene.collection.objects.link(o); extra.append(o)

for i, c in enumerate("rkyb"):                                   # tilt sensor to ESP32
    d = i * 2.2
    wire([(-9 + d, 7, 6.5), (-14 + d, 34, 12), (-22 + d, 42, 45), (-30 + d, 38, 76), (-29 + d, 26, 79)], c)
for s, x in ((-1, 12), (1, 34)):                                 # motor cables
    for i, c in enumerate("rbgk"):
        d = i * 2.0
        wire([(s * (32 + d), 20, -13), (s * (30 + d), 36, -4), (s * 20 + d, 41, 30), (x - 5 + d, 40, 72), (x - 4 + d, 10, 79)], c)
for i, c in enumerate("ygwb"):                                   # ESP32 to drivers
    x = 9 if i < 2 else 31
    wire([(-12, -16 + i * 7, 80), (-1, -20 + i * 7, 90 + i * 2), (x + (i % 2) * 5, -9, 80)], c, 0.6)
for c, d in (("r", 0), ("k", 4)):                                # battery leads
    wire([(-36, 6 + d, 143), (-52 - d, 20 + d, 140), (-56 - d, 41 + d, 112), (-14 + d, 44 + d, 84), (8 + d, 11, 77)], c, 1.3)

def label(text, at, size, material, rot=(0, 0, 0)):
    cu = bpy.data.curves.new(text, "FONT"); cu.body = text; cu.size = size * S
    cu.align_x = cu.align_y = "CENTER"; cu.materials.append(material)
    o = bpy.data.objects.new(text, cu); scene.collection.objects.link(o)
    o.location = Vector(at) * S; o.rotation_euler = rot; extra.append(o)
INK = mat("ink", (20, 20, 20), 0.5); SILK = mat("silk", (225, 225, 220), 0.6)
label("ESP32", (-24, -10, 79.0), 4.2, INK, (0, 0, math.pi / 2))
label("MPU-6050", (0, -5.5, 5.95), 2.6, SILK)
label("11.1V 3S", (0, -19.45, 147), 6.2, INK, (math.pi / 2, 0, 0))
label("2000mAh Li-ion", (0, -19.45, 139), 3.6, INK, (math.pi / 2, 0, 0))

dust = mat("dust", (210, 190, 160), 0.9)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1); seed = bpy.context.object
seed.data.materials.append(dust); motes = []
for i in range(130):
    o = seed.copy(); scene.collection.objects.link(o)
    o.scale = [random.uniform(0.0016, 0.0045)] * 3
    motes.append((o, Vector((random.uniform(-2.5, 2.5), random.uniform(-2.5, 2.5), random.uniform(-0.6, 2.4)))))
bpy.data.objects.remove(seed)
ball = None
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=11 * S); ball = bpy.context.object
bpy.ops.object.shade_smooth(); ball.data.materials.append(mat("chrome", (225, 225, 230), 0.08, 1.0))

# ---------------- rig ----------------------------------------------------------------
def empty(name, parent=None):
    e = bpy.data.objects.new(name, None); scene.collection.objects.link(e)
    if parent is None: e.location = pivot
    e.parent = parent; return e
root = empty("root"); body = empty("body", root); wheels = {s: empty(f"wheel{s}", root) for s in (-1, 1)}
bpy.context.view_layer.update()
skip = {floor, ball} | {o for o, _ in motes}
for o in [o for o in scene.collection.objects if o.type in ("MESH", "CURVE", "FONT") and o not in skip]:
    if o in extra: target = body
    else:
        centre = sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8
        spins = o.name.startswith(("wheel", "Torus")) or (abs(centre.x) > 70 * S and max(o.dimensions) < 30 * S)
        target = wheels[1 if centre.x > 0 else -1] if spins else body
    world = o.matrix_world.copy(); o.parent = target
    o.matrix_parent_inverse = Matrix.Translation(-pivot); o.matrix_basis = world

# ---------------- animation -----------------------------------------------------------
CUTS = [0.0, 2.81, 5.04, 7.27, 9.47, 11.73, 15.0]
HIT = 8.41
def ease(x):
    x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def bump(a, b, t): return math.sin(math.pi * (t - a) / (b - a)) if a < t < b else 0.0

def pose(t):                       # travel toward the front, lean (deg, + forward), heading
    travel = 1.5 * min(t, 2.81) / 2.81 - 1.5
    lean = 1.6 * math.sin(2 * math.pi * 0.55 * t) * (1 if t < HIT else 0.4)
    heading = 0.0
    if 5.04 <= t < 7.27: heading = 0.55 * ease((t - 5.04) / 2.23) - 0.2
    if t >= HIT:
        d = t - HIT
        lean -= 17 * math.exp(-1.5 * d) * math.sin(3.6 * d)
        travel -= 0.75 * bump(HIT, HIT + 2.0, t) ** 2
    if t >= 11.73: heading = 2 * math.pi * ease((t - 11.73) / 2.23)
    return travel, lean, heading

c = scene.camera                                     # the wiring loops above reused the name
cam_data = c.data; cam_data.dof.use_dof = True
focus = bpy.data.objects.new("focus", None); scene.collection.objects.link(focus); cam_data.dof.focus_object = focus

def V(*a): return Vector(a)
# per shot: camera from/to, look-at from/to, lens from/to, f-stop, focus from/to
SHOTS = [
    (V(2.9, -1.9, -0.45), V(2.3, -1.3, -0.3), V(0.75, 0, -0.35), V(0.7, 0, -0.15), 70, 95, 0.28, V(0.8, -0.3, -0.5), V(0.8, -0.1, -0.2)),
    (V(-1.5, -2.6, 1.55), V(0.9, -2.3, 1.3), V(-0.25, 0, 0.75), V(0.18, 0, 0.75), 95, 130, 0.55, V(-0.24, -0.1, 0.78), V(0.2, -0.1, 0.78)),
    (V(2.7, -2.7, -0.55), V(1.5, -3.2, -0.2), V(0.3, 0, -0.2), V(0.1, 0, 0.1), 80, 72, 0.3, V(0.6, -0.25, -0.26), V(0.4, -0.25, -0.2)),
    (V(6.6, -2.2, 0.8), V(6.1, -1.4, 0.7), V(0, -0.35, 0.55), V(0, 0.1, 0.45), 74, 82, 0.55, V(0.4, -0.4, 1.2), V(0.4, 0.2, 1.0)),
    (V(1.2, -2.2, 3.9), V(-1.9, -3.4, 2.7), V(0, 0, 1.3), V(0, 0, 0.7), 100, 70, 0.32, V(0, -0.1, 1.55), V(0, -0.2, 1.1)),
    (V(3.8, -7.2, 0.9), V(2.9, -9.6, 1.6), V(0, 0, 0.45), V(0, 0, 0.4), 82, 76, 0.75, V(0, -0.3, 0.6), V(0, -0.3, 0.5)),
]

def place(t):
    travel, lean, heading = pose(t)
    y = -travel
    root.location = (0, y, AXLE * S); root.rotation_euler = (0, 0, heading)
    body.rotation_euler = (math.radians(lean), 0, 0)
    for s, w in wheels.items(): w.rotation_euler = (travel / R - s * 77 * S * heading / R, 0, 0)
    i = max(k for k in range(6) if t >= CUTS[k] - 1e-6); t0, t1 = CUTS[i], CUTS[i + 1]
    u = (t - t0) / (t1 - t0); u = 0.65 * ease(u) + 0.35 * u
    p0, p1, a0, a1, l0, l1, fstop, f0, f1 = SHOTS[i]
    off = Vector((0, y, 0))
    look = a0.lerp(a1, u) + off; pos = p0.lerp(p1, u) + off
    punch = 0.0                                   # quick zoom kick on the strong beats
    for beat in (CUTS[1:-1] + [HIT, 12.84, 13.96]):
        if 0 <= t - beat < 0.45: punch = max(punch, 0.09 * (1 - (t - beat) / 0.45) ** 3)
    c.location = pos; c.rotation_euler = (look - pos).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = (l0 + (l1 - l0) * u) * (1 + punch); cam_data.dof.aperture_fstop = fstop
    focus.location = f0.lerp(f1, u) + off
    # steel ball: flies in slowly, strikes the top shelf, drops away
    strike = Vector((0.18, -0.47, 1.33)); d = t - HIT
    if d < 0: b = strike + Vector((0.12 * -d, 1.25 * d, -0.1 * d - 0.12 * d * d))
    else: b = strike + Vector((0.14 * d, -0.55 * d, 0.3 * d - 0.62 * d * d))
    b.z = max(b.z, AXLE * S - R + 11 * S)
    ball.location = b; ball.hide_render = not (7.27 <= t < 9.47)
    for k, (o, base) in enumerate(motes):
        o.location = base + Vector((0.035 * math.sin(t * 0.7 + k), 0.03 * math.cos(t * 0.5 + k * 2), -0.018 * t + 0.02 * math.sin(t + k)))

total = 450
everything = [root, body, wheels[-1], wheels[1], c, focus, ball] + [o for o, _ in motes]
for f in range(1, total + 1):
    t = (f - 1) / FPS
    place(t)
    for o in everything:
        o.keyframe_insert("location", frame=f)
        if o in (root, body, wheels[-1], wheels[1], c): o.keyframe_insert("rotation_euler", frame=f)
    cam_data.keyframe_insert("lens", frame=f); cam_data.dof.keyframe_insert("aperture_fstop", frame=f)
    ball.keyframe_insert("hide_render", frame=f)

scene.frame_start, scene.frame_end, scene.render.fps = 1, total, FPS
scene.render.resolution_x, scene.render.resolution_y = 720, 1280
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "METAL"; prefs.get_devices()
for d in prefs.devices: d.use = True
scene.cycles.device = "GPU"; scene.cycles.samples = 24; scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.03; scene.cycles.use_denoising = True
scene.render.use_persistent_data = True
scene.render.use_motion_blur = True; scene.render.motion_blur_shutter = 0.4
scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.25

args = sys.argv[sys.argv.index("--") + 1:]
out, picks = args[0], [int(a) for a in args[1:]]
for f in picks or range(1, total + 1):
    path = os.path.join(out, f"f{f:04d}.png")
    if not picks and os.path.exists(path): continue
    scene.frame_set(f); scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("DONE", f, flush=True)
