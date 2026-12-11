"""Loadout animation (about 24 s, 30 fps): a hatchet and a small tactical shovel go on and come off the
MOLLE panel using the head cradle, handle clips and blade slot. ASSUMED average item sizes (see molle.py).

Live:   exec(open(".../anim_loadout.py").read()); build_anim()   then Space in Blender.
Render: ANIM=anim_loadout.py blender -b --python render_anim.py
"""
import bpy, math, os, runpy
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.path.expanduser("~/Work/molle-mounts")
FPS, END = 30, 720
OUTNAME = "loadout"


def mat(name, rgb, alpha=1.0, rough=0.5, emit=0.0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (*rgb, 1); p.inputs["Roughness"].default_value = rough
    p.inputs["Alpha"].default_value = alpha; p.inputs["Metallic"].default_value = metal
    if emit:
        p.inputs["Emission Color"].default_value = (*rgb, 1); p.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (*rgb, alpha)
    if alpha < 1:
        try: m.surface_render_method = "BLENDED"
        except Exception: pass
    return m


def paint(ob, m):
    ob.data.materials.clear(); ob.data.materials.append(m)


def key(ob, f, val, prop="location"):
    setattr(ob, prop, val); ob.keyframe_insert(prop, frame=f)


def fcurves(ob):
    act = ob.animation_data.action if ob.animation_data else None
    return list(act.fcurves) if act and hasattr(act, "fcurves") else []


def visible(objs, spans):
    """spans: [(frame, hidden)] constant steps."""
    for ob in objs:
        for f, hidden in spans:
            ob.hide_render = hidden; ob.keyframe_insert("hide_render", frame=f)
            ob.hide_viewport = hidden; ob.keyframe_insert("hide_viewport", frame=f)
        for fc in fcurves(ob):
            if fc.data_path.startswith("hide"):
                for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"


def build_anim():
    g = runpy.run_path(os.path.join(HERE, "molle.py"), run_name="molle")
    plate, pad, hook, gauge = g["main"](do_export=False)
    X = g["EXTRA"]
    for o in (hook, gauge): bpy.data.objects.remove(o, do_unlink=True)
    BT1, PITCH, SLOT_W, SLOT_H = g["BT1"], g["PITCH"], g["SLOT_W"], g["SLOT_H"]
    PAD_T, PANEL_T, HCX, HY = g["PAD_T"], g["PANEL_T"], g["HATCH_CX"], g["HANDLE_Y"]
    box, boolean, cyl, mesh_obj = g["box"], g["boolean"], g["cyl"], g["mesh_obj"]
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end, sc.render.fps = 1, END, FPS
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    try: sc.view_settings.view_transform = "Standard"
    except TypeError: pass

    # ---- panel: 5 columns of slots, 80 mm apart (ASSUMED) ------------------------------
    COLS = (-80, 0, 80, 160, 240)
    panel = box("panel", -125, 285, -(PAD_T + PANEL_T), -PAD_T, -45, 475)
    cutters = []
    for cx in COLS:
        for i in range(-1, 12):
            z0 = BT1 + i * PITCH
            cutters.append(box("slot", cx - SLOT_W / 2, cx + SLOT_W / 2, -20, 5, z0, z0 + SLOT_H))
    for c in cutters: c.select_set(True)
    bpy.context.view_layer.objects.active = cutters[0]
    bpy.ops.object.join(); cutter = bpy.context.object
    boolean(panel, cutter, "DIFFERENCE")
    paint(panel, mat("panel", (0.12, 0.16, 0.1), alpha=0.8, rough=0.8))

    M_PLATE, M_PAD = mat("plate", (0.95, 0.92, 0.8)), mat("tpu", (0.03, 0.03, 0.03), rough=0.9)
    M_PETG = mat("petg", (0.1, 0.4, 0.95))
    for o in (plate, pad): bpy.data.objects.remove(o, do_unlink=True) if False else None
    for o in X.values():
        paint(o, M_PAD if o.name.endswith(("pad", "band", "liner")) or "liner" in o.name else M_PETG)
    paint(plate, M_PLATE); paint(pad, M_PAD)

    def place(base, x, k, name=None):
        o = base.copy(); o.data = base.data   # linked duplicate
        bpy.context.scene.collection.objects.link(o); o.location = (x, 0, k * PITCH); return o

    # (column x, first slot row) for each plate, and what rides on it
    plates = {"A": (0, 8), "B": (0, 3), "C": (160, 0), "D": (160, 7)}
    holder = {"A": ["head_cradle", "head_pad"], "B": ["clip_hatchet", "clip_hatchet_liner"],
              "C": ["blade_cradle", "blade_liner"], "D": ["clip_shovel", "clip_shovel_liner"]}
    placed = {}
    for k_, (px, row) in plates.items():
        place(plate, px, row); place(pad, px, row)
        for nm in holder[k_]:
            if nm == "head_pad": placed[nm] = place(X[nm], px, row)
            else: placed[nm] = place(X[nm], px, row)
    # the originals sit at the origin: reuse them for the first holder of each kind, delete the rest
    for nm, o in X.items():
        bpy.data.objects.remove(o, do_unlink=True) if nm not in ("head_band",) else None
    for o in (plate, pad): bpy.data.objects.remove(o, do_unlink=True)

    # strap: pivot at the left post so it can swing off the right post
    band = X["head_band"]
    pivot = Vector((-63, 53, 0)); off_a = Vector((plates["A"][0], 0, plates["A"][1] * PITCH))
    band.data.transform(Matrix.Translation(-pivot)); band.location = pivot + off_a
    paint(band, M_PAD)
    for k_ in range(len(band.rotation_euler)): pass

    # ---- ghost items ---------------------------------------------------------------------
    ZS = off_a.z + 4 + 46                     # shelf top, global
    M_STEEL, M_WOOD = mat("steel", (0.55, 0.57, 0.6), rough=0.35, metal=1.0), mat("wood", (0.45, 0.28, 0.14), rough=0.7)
    hatch = []
    head = mesh_obj("h_head", [(-55, 23, ZS + 5), (-55, 53, ZS + 5), (-55, 23, ZS + 45 - 5), (-55, 53, ZS + 45 - 5),
                               (-10, 23, ZS), (-10, 53, ZS), (-10, 23, ZS + 45), (-10, 53, ZS + 45),
                               (55, 37.5, ZS - 4), (55, 38.5, ZS - 4), (55, 37.5, ZS + 49), (55, 38.5, ZS + 49)], hull=True)
    paint(head, M_STEEL); hatch.append(head)
    ring = [(HCX + 19 * math.cos(a * math.pi / 8), HY + 12 * math.sin(a * math.pi / 8)) for a in range(16)]
    hz0 = ZS - 310
    handle = mesh_obj("h_handle", [(x, y, z) for z in (hz0, ZS + 30) for x, y in ring], hull=True)
    paint(handle, M_WOOD); hatch.append(handle)
    SX = plates["C"][0]
    M_BLK, M_OLV = mat("blade", (0.08, 0.08, 0.09), rough=0.4, metal=0.6), mat("shaft", (0.25, 0.3, 0.15), rough=0.6)
    bz0 = 4 + 24                                  # blade bottom: groove floor + 2 mm liner (plate C at row 0)
    bl = mesh_obj("s_blade", [(SX - 60, 36, bz0), (SX + 60, 36, bz0), (SX - 60, 39, bz0), (SX + 60, 39, bz0),
                              (SX - 14, 36, bz0 + 130), (SX + 14, 36, bz0 + 130), (SX - 14, 39, bz0 + 130), (SX + 14, 39, bz0 + 130)], hull=True)
    paint(bl, M_BLK)
    shaft = cyl("s_shaft", SX, g["SHAFT_Y"], g["SHAFT_D"] / 2, bz0 + 110, bz0 + 330)
    paint(shaft, M_OLV)
    shovel = [bl, shaft]
    for o in hatch + shovel: o.rotation_mode = "XYZ"

    # animate by moving every ghost-item part together via an empty parent
    H = bpy.data.objects.new("hatchet", None); sc.collection.objects.link(H)
    S = bpy.data.objects.new("shovel", None); sc.collection.objects.link(S)
    for o in hatch: o.parent = H
    for o in shovel: o.parent = S

    # ---- choreography -----------------------------------------------------------------------
    V = Vector
    for f, v in ((1, (0, 110, 8)), (20, (0, 110, 8)), (80, (0, 0, 8)), (95, (0, 0, 0)), (165, (0, 0, 0)),
                 (190, (0, 0, 8)), (270, (0, 110, 8)), (540, (0, 110, 8)), (620, (0, 0, 8)), (635, (0, 0, 0))):
        key(H, f, V(v))
    for f, v in ((1, (0, 140, 40)), (300, (0, 140, 40)), (360, (0, 0, 40)), (385, (0, 0, 0)), (440, (0, 0, 0)),
                 (470, (0, 0, 40)), (520, (0, 140, 40)), (545, (0, 140, 40)), (620, (0, 0, 40)), (640, (0, 0, 0))):
        key(S, f, V(v))
    for f, a in ((1, 1.05), (100, 1.05), (130, 0.0), (166, 0.0), (190, 1.05), (640, 1.05), (665, 0.0)):
        key(band, f, V((0, 0, a)), "rotation_euler")
    visible(hatch, [(1, False), (276, True), (540, False)])
    visible(shovel, [(1, True), (298, False), (526, True), (545, False)])

    # ---- lights, world ------------------------------------------------------------------------
    for nm, e, rot in (("sun", 2.2, (0.8, 0.25, 0.7)), ("fill", 1.2, (2.2, 0, -2.2))):
        ld = bpy.data.lights.new(nm, "SUN"); ld.energy = e
        lo = bpy.data.objects.new(nm, ld); sc.collection.objects.link(lo); lo.rotation_euler = rot
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.09, 0.1, 0.12, 1); bg.inputs[1].default_value = 0.6

    # ---- camera, captions ------------------------------------------------------------------
    tgt = bpy.data.objects.new("target", None); sc.collection.objects.link(tgt)
    cd = bpy.data.cameras.new("cam"); cd.lens = 35; cd.clip_end = 5000
    cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    tc = cam.constraints.new("TRACK_TO"); tc.target = tgt; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
    shots = [
        (1,   (170, 420, 450), (-10, 40, 345)), (140, (140, 400, 440), (-10, 40, 340)),
        (200, (260, 340, 400), (-5, 40, 330)),  (290, (330, 560, 360), (160, 40, 200)),
        (440, (330, 560, 360), (160, 40, 200)), (540, (200, 900, 420), (80, 40, 235)),
        (720, (180, 880, 400), (80, 40, 235)),
    ]
    for f, c, t in shots:
        key(cam, f, V(c)); key(tgt, f, V(t))
    caps = [
        (8, 98, "1  HATCHET: slide the handle into the clip,\nset the head down on the padded shelf"),
        (100, 165, "...then flip the TPU strap over the head.\nTension holds it back on the pad: silent"),
        (168, 285, "2  GRAB: flip the strap off, lift 8 mm,\npull straight out. One hand."),
        (300, 440, "3  SHOVEL: blade drops into the TPU slot below,\nshaft snaps into the clip above"),
        (441, 525, "4  Lift 40 mm and pull it straight out"),
        (545, 715, "Every contact is a TPU press fit on the same rail:\nswap, remove or add holders, nothing rattles"),
    ]
    tm = mat("text", (1, 0.9, 0.55), emit=2.0)
    for a, b, txt in caps:
        cu = bpy.data.curves.new("cap", "FONT"); cu.body = txt; cu.size = 1.2; cu.space_line = 1.1
        ob = bpy.data.objects.new("cap", cu); sc.collection.objects.link(ob)
        ob.parent = cam; ob.location = (-29, -15.5, -60); ob.data.materials.append(tm)
        visible([ob], [(1, True), (a, False), (b, True)])
    return sc
