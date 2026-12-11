"""Usage animation for the MOLLE mount (about 19 s, 30 fps): hang the base plate on the panel,
slide the hook holder onto the rail, drop a strap roll in, grab it, put it back, swap the holder.

Run:  blender -b --python render_anim.py   (renders anim/molle_mounts.mp4)
Live: exec(open(".../anim.py").read()); build_anim()   then press Space in Blender.
"""
import bpy, math, os, runpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.expanduser("~/Work/molle-mounts")
FPS = 30
END = 580


def mat(name, rgb, alpha=1.0, rough=0.5, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Alpha"].default_value = alpha
    if emit:
        p.inputs["Emission Color"].default_value = (*rgb, 1); p.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (*rgb, alpha)
    if alpha < 1:
        try: m.surface_render_method = "BLENDED"
        except Exception: pass
    return m


def paint(ob, m):
    ob.data.materials.clear(); ob.data.materials.append(m)


def key(ob, f, loc, prop="location"):
    setattr(ob, prop, loc); ob.keyframe_insert(prop, frame=f)


def build_anim():
    g = runpy.run_path(os.path.join(HERE, "molle.py"), run_name="molle")
    plate, pad, hook, gauge = g["main"](do_export=False)
    bpy.data.objects.remove(gauge, do_unlink=True)
    BT1, PITCH, SLOT_W, SLOT_H = g["BT1"], g["PITCH"], g["SLOT_W"], g["SLOT_H"]
    PAD_T, PANEL_T = g["PAD_T"], g["PANEL_T"]
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end, sc.render.fps = 1, END, FPS
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    try: sc.view_settings.view_transform = "Standard"
    except TypeError: pass

    # panel with slots (3 columns), translucent so the feet behind it show
    panel = g["box"]("panel", -95, 95, -(PAD_T + PANEL_T), -PAD_T, -45, 150)
    for cx in (-45, 0, 45):
        for i in range(-2, 3):
            z0 = BT1 + i * PITCH
            cut = g["box"]("slot", cx - SLOT_W / 2, cx + SLOT_W / 2, -20, 5, z0, z0 + SLOT_H)
            g["boolean"](panel, cut, "DIFFERENCE")
    paint(panel, mat("panel", (0.12, 0.16, 0.1), alpha=0.8, rough=0.8))
    paint(plate, mat("plate", (0.95, 0.92, 0.8)))
    paint(pad, mat("pad", (0.04, 0.04, 0.04), rough=0.9))
    paint(hook, mat("hook", (0.1, 0.4, 0.95)))
    pad.parent = plate

    # item: a recovery-strap roll, resting in the hook
    bpy.ops.mesh.primitive_cylinder_add(radius=18, depth=26, vertices=48, rotation=(0, math.pi / 2, 0))
    roll = bpy.context.object; roll.name = "strap_roll"
    roll.data.materials.append(mat("roll", (0.9, 0.12, 0.08), rough=0.9))
    bpy.ops.object.shade_smooth()
    ROLL = Vector((0, 41, 40))        # rest position in the hook

    # lights, world
    ld = bpy.data.lights.new("sun", "SUN"); ld.energy = 2.2
    so = bpy.data.objects.new("sun", ld); sc.collection.objects.link(so); so.rotation_euler = (0.8, 0.25, 0.7)
    ld2 = bpy.data.lights.new("fill", "SUN"); ld2.energy = 1.2
    fo = bpy.data.objects.new("fill", ld2); sc.collection.objects.link(fo); fo.rotation_euler = (2.2, 0, -2.2)
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.09, 0.1, 0.12, 1); bg.inputs[1].default_value = 0.6

    # ---- choreography -------------------------------------------------------------
    up = Vector((0, 0, 10))           # plate raised so the feet clear the bar
    key(plate, 1, Vector((0, 70, 0)) + up); key(plate, 15, Vector((0, 70, 0)) + up)
    key(plate, 60, up); key(plate, 100, up); key(plate, 114, Vector((0, 0, 0)))
    key(hook, 1, Vector((0, 0, 95))); key(hook, 150, Vector((0, 0, 95)))
    key(hook, 200, Vector((0, 0, 3))); key(hook, 215, Vector((0, 0, 0)))
    key(hook, 490, Vector((0, 0, 0))); key(hook, 545, Vector((0, 0, 120)))
    # strap roll: drop in, lift out, show, put back
    out = Vector((70, 110, 95))
    key(roll, 1, out + Vector((0, 0, 60))); key(roll, 245, out + Vector((0, 0, 60)))
    key(roll, 285, ROLL + Vector((0, 0, 28))); key(roll, 305, ROLL)
    key(roll, 360, ROLL)
    key(roll, 385, ROLL + Vector((0, 0, 28))); key(roll, 420, ROLL + Vector((0, 60, 34)))
    key(roll, 450, Vector((40, 95, 75)))
    key(roll, 465, Vector((40, 95, 75)))
    key(roll, 490, ROLL + Vector((0, 40, 34))); key(roll, 510, ROLL + Vector((0, 0, 28))); key(roll, 525, ROLL)
    key(roll, 545, ROLL + Vector((0, 0, 120)))
    for ob in (plate, hook, roll):
        for fc in ob.animation_data.action.fcurves if hasattr(ob.animation_data.action, "fcurves") else []:
            for kp in fc.keyframe_points: kp.interpolation = "BEZIER"

    # hold the holder and the roll out of sight until their scenes
    for ob, show in ((hook, 146), (roll, 238)):
        for f, hidden in ((1, True), (show, False)):
            ob.hide_render = hidden; ob.keyframe_insert("hide_render", frame=f)
            ob.hide_viewport = hidden; ob.keyframe_insert("hide_viewport", frame=f)
        for fc in ob.animation_data.action.fcurves if hasattr(ob.animation_data.action, "fcurves") else []:
            if fc.data_path.startswith("hide"):
                for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"

    # camera + target
    tgt = bpy.data.objects.new("target", None); sc.collection.objects.link(tgt)
    cd = bpy.data.cameras.new("cam"); cd.lens = 35
    cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    tc = cam.constraints.new("TRACK_TO"); tc.target = tgt; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    shots = [  # frame, camera, target
        (1,   (130, 250, 150), (0, 10, 50)),
        (55,  (115, 240, 140), (0, 5, 45)),
        (80,  (270, 10, 110),  (0, -3, 45)),
        (100, (120, -230, 115), (0, -5, 42)),
        (135, (120, -230, 115), (0, -5, 42)),
        (160, (270, 15, 115),  (0, 0, 45)),
        (190, (150, 230, 130), (0, 25, 50)),
        (330, (140, 230, 115), (0, 25, 48)),
        (500, (100, 250, 130), (0, 25, 55)),
        (580, (120, 260, 140), (0, 15, 60)),
    ]
    for f, c, t in shots:
        key(cam, f, Vector(c)); key(tgt, f, Vector(t))

    # captions, parented to the camera
    caps = [
        (8, 76, "1  Push the two fingers through\ntwo slots, one above the other"),
        (80, 140, "2  Drop the plate: the feet lock\nbehind the bar (seen from behind)"),
        (150, 235, "3  Slide the holder down the rail:\nthe taper wedges it tight"),
        (240, 340, "4  Drop the gear in\nTPU pads and wedge fit = no rattle"),
        (345, 480, "5  Grab it one-handed, lift out;\nput it back the same way"),
        (490, 575, "6  Swap holders: lift the holder\nstraight up and off the rail"),
    ]
    tm = mat("text", (1, 0.9, 0.55), emit=2.0)
    for a, b, txt in caps:
        cu = bpy.data.curves.new("cap", "FONT"); cu.body = txt; cu.size = 1.2; cu.space_line = 1.1
        ob = bpy.data.objects.new("cap", cu); sc.collection.objects.link(ob)
        ob.parent = cam; ob.location = (-29, -15.5, -60)
        ob.data.materials.append(tm)
        for f, hidden in ((1, True), (a, False), (b, True)):
            ob.hide_render = hidden; ob.keyframe_insert("hide_render", frame=f)
            ob.hide_viewport = hidden; ob.keyframe_insert("hide_viewport", frame=f)
        act = ob.animation_data.action
        for fc in (act.fcurves if hasattr(act, "fcurves") else []):
            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
    return sc


if __name__ == "__main__" and "bpy" in globals() and bpy.app.background is False:
    build_anim()
