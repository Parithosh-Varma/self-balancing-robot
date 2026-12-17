# Builds the robot from ../stl and renders it.  Blender --background --python scene.py
# Units: 1 Blender unit = 100 mm.  X = along the axle, Z = up, the robot faces -Y.
import bpy, bmesh, math, os
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.join(HERE, "..", "stl")
S = 0.01
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def mat(name, rgb, rough=0.45, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    lin = [(c / 255) ** 2.2 for c in rgb]
    b.inputs["Base Color"].default_value = (*lin, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m

RED = mat("red PLA", (196, 30, 36), 0.38)
BLACK = mat("motor black", (28, 28, 30), 0.45, 0.4)
RUBBER = mat("rubber", (18, 18, 18), 0.8)
STEEL = mat("steel", (190, 192, 196), 0.3, 1.0)
GOLD = mat("gold", (212, 170, 70), 0.3, 1.0)
PCB = mat("pcb dark", (24, 40, 36), 0.5)
BLUE = mat("pcb blue", (30, 70, 160), 0.45)
GREEN = mat("pcb green", (20, 110, 60), 0.45)
CELL = mat("battery", (38, 40, 48), 0.55)
LABEL = mat("label", (235, 190, 30), 0.5)

def finish(o, material, bevel=0.0):
    o.data.materials.clear(); o.data.materials.append(material)
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL"); b.width = bevel * S
        b.segments = 3; b.limit_method = "ANGLE"
    return o

def stl(name, material, rot=Matrix.Identity(3), at=(0, 0, 0), centre=False, bevel=0.35):
    bpy.ops.wm.stl_import(filepath=os.path.join(STL, name + ".stl"))
    o = bpy.context.selected_objects[0]
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1), verts=bm.verts, edges=bm.edges)
    bm.to_mesh(me); bm.free()
    if centre:                                   # move to the middle of its bounding box
        lo = Vector(map(min, zip(*[v.co for v in me.vertices])))
        hi = Vector(map(max, zip(*[v.co for v in me.vertices])))
        me.transform(Matrix.Translation(-(lo + hi) / 2))
    me.transform(rot.to_4x4()); me.transform(Matrix.Translation(Vector(at))); me.transform(Matrix.Scale(S, 4))
    return finish(o, material, bevel)

def box(size, at, material, bevel=0.6):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.data.transform(Matrix.Diagonal((*[s * S for s in size], 1)))
    o.location = Vector(at) * S
    return finish(o, material, bevel)

def cyl(r, length, at, material, axis="Z", sides=64, bevel=0.3):
    bpy.ops.mesh.primitive_cylinder_add(radius=r * S, depth=length * S, vertices=sides)
    o = bpy.context.object
    if axis == "X": o.data.transform(Matrix.Rotation(math.pi / 2, 4, "Y"))
    o.location = Vector(at) * S
    return finish(o, material, bevel)

# --- printed frame -------------------------------------------------------------
stl("bottom-shelf", RED)
for z in (64, 128): stl("shelf", RED, at=(0, 0, z))
for x in (-60, 60):
    for y in (-30, 30):
        for z in (34, 98): stl("post", RED, at=(x, y, z), centre=True)
        cyl(1.5, 140, (x, y, 66), STEEL)                          # M3 threaded rod
        for z in (-1.4, 133.4):
            cyl(3.2, 2.4, (x, y, z), STEEL, sides=6)              # nuts

AXLE = -26
for s in (-1, 1):
    # mount: local z = motor axis (pointing inwards), local y = up
    R = Matrix(((0, 0, -s), (-s, 0, 0), (0, 1, 0)))
    stl("motor-mount", RED, rot=R, at=(s * 65, 0, AXLE))
    box((40, 42.3, 42.3), (s * 41, 0, AXLE), BLACK, 3.5)          # NEMA 17
    for x in (25, 57): box((7, 42.6, 42.6), (s * x, 0, AXLE), STEEL, 3.5)
    cyl(11, 2, (s * 62, 0, AXLE), STEEL, "X")
    cyl(2.5, 24, (s * 73, 0, AXLE), STEEL, "X")
    for y in (-15.5, 15.5):
        for z in (-15.5, 15.5): cyl(2.8, 2, (s * 65.8, y, AXLE + z), STEEL, "X", 24)
    for y in (-15, 15): cyl(2.8, 2, (s * 51, y, 4.8), STEEL, sides=24)   # flange screws
    stl("wheel", RED, rot=Matrix.Rotation(math.pi / 2, 3, "Y"), at=(s * 77, 0, AXLE), centre=True)
    bpy.ops.mesh.primitive_torus_add(major_radius=45.6 * S, minor_radius=3.1 * S,
                                     major_segments=128, minor_segments=24)
    t = bpy.context.object
    t.data.transform(Matrix.Rotation(math.pi / 2, 4, "Y"))
    t.location = Vector((s * 77, 0, AXLE)) * S
    finish(t, RUBBER)

# --- electronics (stand-in shapes, wiring not shown) -----------------------------
box((20, 16, 1.6), (0, 0, 5), BLUE); box((4, 4, 1), (0, 0, 6.3), BLACK, 0.2)        # MPU6050
box((28, 54, 1.6), (-24, 0, 75), PCB)                                             # ESP32
box((18, 20, 3), (-24, -10, 77.3), STEEL); box((8, 7, 3), (-24, 25, 77.3), STEEL)
for x in (-36.5, -11.5):
    box((3, 48, 8), (x, 0, 71), BLACK, 0.2)
    for i in range(19): cyl(0.45, 3, (x, -22.8 + i * 2.54, 77), GOLD, sides=8, bevel=0)
for x in (12, 34):                                                                # A4988 x2
    box((16, 21, 1.6), (x, 0, 74), GREEN)
    box((16, 3, 8), (x, -9, 70), BLACK, 0.2); box((16, 3, 8), (x, 9, 70), BLACK, 0.2)
    box((9, 9, 2), (x, 0, 75.8), BLACK, 0.2)
    for i in range(5): box((9, 1, 5), (x, -4 + i * 2, 79), STEEL, 0.2)
box((72, 38, 22), (0, 0, 143), CELL, 4)                                           # battery
box((34, 38.4, 22.4), (0, 0, 143), LABEL, 4)

# --- studio ----------------------------------------------------------------------
floor_z = (AXLE - 48.7) * S
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, floor_z))
finish(bpy.context.object, mat("backdrop", (232, 232, 234), 0.9))
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.75, 0.77, 0.8, 1); bg.inputs["Strength"].default_value = 0.45

target = Vector((0, 0, 34)) * S
def aim(o): o.rotation_euler = (target - o.location).to_track_quat("-Z", "Y").to_euler()
for loc, power, size in [((-4, -4, 5), 330, 3), ((5, -2, 2.5), 90, 4), ((2, 4, 4), 260, 2)]:
    l = bpy.data.lights.new("a", "AREA"); l.energy = power; l.size = size
    o = bpy.data.objects.new("a", l); scene.collection.objects.link(o); o.location = loc; aim(o)

cam = bpy.data.cameras.new("cam"); cam.lens = 85
c = bpy.data.objects.new("cam", cam); scene.collection.objects.link(c); scene.camera = c

scene.render.engine = "CYCLES"
scene.cycles.samples = 128; scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1600, 1600
scene.view_settings.view_transform = "Standard"
scene.view_settings.exposure = -0.15

def shot(name, az, el, dist):
    a, e = math.radians(az), math.radians(el)
    c.location = target + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist
    aim(c)
    scene.render.filepath = os.path.join(HERE, name + ".png")
    bpy.ops.render.render(write_still=True)

shot("robot-hero", 34, 16, 8.4)
shot("robot-front", 0, 4, 8.4)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "balance-bot.blend"))
