# 10 s hand-animated clip of the robot (not a physics simulation).
#   Blender --background --python animate.py            full video -> robot-anim.mp4
#   Blender --background --python animate.py -- DIR     a few test stills into DIR
import bpy, math, os, sys
from mathutils import Matrix, Vector

__here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(__here, "scene.py")).read()
exec(src[:src.index('shot("robot-hero"')])          # build the same scene as the stills

FPS, SECONDS = 30, 10
R = 48.7 * S                                        # tyre radius
pivot = Vector((0, 0, AXLE * S))

def empty(name, parent=None, at=pivot):
    e = bpy.data.objects.new(name, None); scene.collection.objects.link(e)
    e.location = at if parent is None else (0, 0, 0)
    e.parent = parent
    return e

root = empty("root")
body = empty("body", root)
wheels = {s: empty(f"wheel{s}", root) for s in (-1, 1)}
bpy.context.view_layer.update()

parts = [o for o in scene.collection.objects if o.type == "MESH"]
for o in parts:
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    centre = sum(pts, Vector()) / 8
    if max(o.dimensions) > 100:                     # the floor
        continue
    spins = o.name.startswith(("wheel", "Torus")) or (abs(centre.x) > 70 * S and max(o.dimensions) < 30 * S)
    target_empty = wheels[1 if centre.x > 0 else -1] if spins else body
    world = o.matrix_world.copy()
    o.parent = target_empty
    o.matrix_parent_inverse = Matrix.Translation(-pivot)
    o.matrix_basis = world

def ease(a, b, t):                                  # 0..1 smoothly between times a and b
    x = min(1, max(0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)

def bump(a, b, t):                                  # 0 -> 1 -> 0
    return math.sin(math.pi * (t - a) / (b - a)) if a < t < b else 0.0

def pose(t):
    # distance travelled toward the front (-Y), lean (deg, + = forward), heading (rad)
    y = 3.2 * (1 - ease(0.0, 2.8, t))
    lean = 7 * bump(0.0, 1.1, t) - 7 * bump(1.7, 3.0, t)
    lean += 0.8 * math.sin(2 * math.pi * 1.3 * t) * ease(2.8, 3.3, t) * (1 - ease(6.0, 6.5, t))
    if t > 4.0:                                     # nudge forward, roll under it, come back
        d = t - 4.0
        lean += 13 * math.exp(-2.6 * d) * math.sin(5.5 * d)
        y -= 0.9 * bump(4.05, 5.9, t) ** 2
    heading = 2 * math.pi * ease(6.4, 9.4, t)
    return y, lean, heading

for f in range(1, FPS * SECONDS + 1):
    t = (f - 1) / FPS
    y, lean, heading = pose(t)
    travel = 3.2 - y
    root.location = (0, y, AXLE * S); root.rotation_euler = (0, 0, heading)
    body.rotation_euler = (math.radians(lean), 0, 0)
    for s, w in wheels.items():
        w.rotation_euler = (travel / R - s * 77 * S * heading / R, 0, 0)
    look = Vector((0, y * 0.75, 34 * S))
    az, el = math.radians(52 - 40 * ease(0, 10, t)), math.radians(15)
    c.location = look + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * 10.5
    c.rotation_euler = (look - c.location).to_track_quat("-Z", "Y").to_euler()
    for o, paths in [(root, ("location", "rotation_euler")), (body, ("rotation_euler",)),
                     (wheels[-1], ("rotation_euler",)), (wheels[1], ("rotation_euler",)),
                     (c, ("location", "rotation_euler"))]:
        for p in paths:
            o.keyframe_insert(p, frame=f)

scene.frame_start, scene.frame_end = 1, FPS * SECONDS
scene.render.fps = FPS
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 64
scene.eevee.use_raytracing = True
scene.render.resolution_x = scene.render.resolution_y = 1080

test_dir = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else None
if test_dir:
    for f in (20, 90, 135, 240):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(test_dir, f"t{f:03d}.png")
        bpy.ops.render.render(write_still=True)
else:
    scene.render.image_settings.media_type = "VIDEO"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.filepath = os.path.join(__here, "robot-anim.mp4")
    bpy.ops.render.render(animation=True)
