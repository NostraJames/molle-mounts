"""MOLLE / slotted-panel quick-release mounts. Parametric Blender script.

Units: 1 Blender unit = 1 mm.  Axes (assembled): X across, Y out from the panel toward you,
Z up.  The panel face is y = 0 (minus the TPU pad); hook fingers go through the panel slots
toward -Y.

Run:  blender -b -P molle.py        (writes print/*.stl)
      or exec() it inside the live Blender session to see the assembly.

ASSUMED numbers (confirm on the real panel with the gauge print) are marked  # ASSUMED.
"""
import bpy, bmesh, os, math
from mathutils import Vector

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals()
                   else os.path.expanduser("~/Work/molle-mounts"), "print")

# ---- panel (ASSUMED until measured) ---------------------------------------------------
SLOT_W   = 25.0   # ASSUMED slot width (X)
SLOT_H   = 30.0   # ASSUMED slot height (Z)
PITCH    = 38.0   # ASSUMED slot-to-slot distance (bottom edge to bottom edge)
PANEL_T  = 4.0    # ASSUMED panel / webbing thickness
# ---- base plate -----------------------------------------------------------------------
PLATE_W  = 50.0
PLATE_T  = 6.0
PAD_T    = 2.0    # TPU back pad
FIN_W    = SLOT_W - 3.0   # finger width, 1.5 mm each side
FIN_T    = 5.0    # finger arm thickness (Z)
FOOT_T   = 4.0    # foot thickness (Y)
FOOT_H   = 10.0   # foot drop below the arm
CLR_Y    = 1.0    # air gap between panel back and foot
BT1      = FOOT_H + 4.0   # arm-bottom height of the lowest finger = bar top
# ---- dovetail rail (45 deg flanks, prints with no supports when lying on its side) ----
RAIL_H   = 5.0
NECK_HALF_BOTTOM = 8.0   # rail neck half-width at the bottom (wedge end)
TAPER    = 0.5           # rail narrows by this much per side toward the top
CH_CLR   = 0.15          # channel clearance per side at the top of the rail
STOP_H   = 4.0
# ---- hook holder ----------------------------------------------------------------------
HOLD_W, HOLD_H, HOLD_D = 36.0, 56.0, 14.0
ARM_LEN, ARM_T, LIP_H, HOOK_W = 50.0, 8.0, 14.0, 30.0

PLATE_H  = BT1 + PITCH + FIN_T + 40.0
RAIL_Z0, RAIL_Z1 = STOP_H, PLATE_H - 6.0


def mesh_obj(name, verts, faces=None, hull=False):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    if hull:
        bmesh.ops.convex_hull(bm, input=vs)
    else:
        for f in faces: bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def box(name, x0, x1, y0, y1, z0, z1):
    return mesh_obj(name, [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], hull=True)

def boolean(a, b, op="UNION", keep=False):
    m = a.modifiers.new("b", "BOOLEAN"); m.operation = op; m.object = b; m.solver = "EXACT"
    bpy.context.view_layer.objects.active = a
    bpy.ops.object.modifier_apply(modifier=m.name)
    if not keep: bpy.data.objects.remove(b, do_unlink=True)
    return a

def union(name, parts):
    a = parts[0]
    for p in parts[1:]: a = boolean(a, p)
    a.name = name; a.data.name = name
    return a

def trapezoid_rail(name, y0, h, half_y0, flank_gain, z0, z1, half_extra_top=0.0):
    """Dovetail prism along Z: half-width half_y0 at y0, half_y0+flank_gain at y0+h."""
    v = []
    for z, dh in ((z0, 0.0), (z1, -half_extra_top)):
        v += [(-(half_y0 + dh), y0, z), (half_y0 + dh, y0, z),
              (-(half_y0 + dh + flank_gain), y0 + h, z), (half_y0 + dh + flank_gain, y0 + h, z)]
    return mesh_obj(name, v, hull=True)

def finger(name, x0, x1, arm_bottom, L):
    """Through-slot arm + down-foot. Arm runs y=0..-L, foot hangs behind the panel."""
    arm = box(name + "_a", x0, x1, -L, 0.5, arm_bottom, arm_bottom + FIN_T)
    foot = box(name + "_f", x0, x1, -L, -L + FOOT_T, arm_bottom - FOOT_H, arm_bottom + FIN_T)
    return union(name, [arm, foot])

L_FINGER = PAD_T + PANEL_T + CLR_Y + FOOT_T

def label(text, x, y, z, size=6, depth=0.8):
    cu = bpy.data.curves.new("t", "FONT"); cu.body = text; cu.size = size
    cu.align_x = "CENTER"; cu.extrude = depth / 2
    ob = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(ob)
    ob.rotation_euler = (math.pi / 2, 0, 0)       # text faces -Y... flipped below
    ob.location = (x, y, z)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    return ob

# ---- parts ----------------------------------------------------------------------------
def build_base_plate():
    plate = box("plate", -PLATE_W / 2, PLATE_W / 2, 0, PLATE_T, 0, PLATE_H)
    parts = [plate]
    for i in range(2):
        parts.append(finger(f"f{i}", -FIN_W / 2, FIN_W / 2, BT1 + i * PITCH, L_FINGER))
    half_top = NECK_HALF_BOTTOM - TAPER
    parts.append(trapezoid_rail("rail", PLATE_T, RAIL_H, NECK_HALF_BOTTOM, RAIL_H, RAIL_Z0, RAIL_Z1, TAPER))
    parts.append(box("stop", -(NECK_HALF_BOTTOM + RAIL_H), NECK_HALF_BOTTOM + RAIL_H,
                     PLATE_T, PLATE_T + RAIL_H + 1.5, 0, STOP_H))
    return union("base_plate", parts)

def build_pad():
    pad = box("pad", -PLATE_W / 2, PLATE_W / 2, -PAD_T, 0, 0, PLATE_H)
    for i in range(2):
        cut = box("c", -FIN_W / 2 - 0.4, FIN_W / 2 + 0.4, -PAD_T - 1, 0.1,
                  BT1 + i * PITCH - 0.4, BT1 + i * PITCH + FIN_T + 0.4)
        boolean(pad, cut, "DIFFERENCE")
    return pad

def build_hook_holder():
    z0 = STOP_H
    body = box("body", -HOLD_W / 2, HOLD_W / 2, PLATE_T, PLATE_T + HOLD_D, z0, z0 + HOLD_H)
    yf = PLATE_T + HOLD_D
    arm = box("arm", -HOOK_W / 2, HOOK_W / 2, yf - 1, yf + ARM_LEN, z0 + 10, z0 + 10 + ARM_T)
    lip = box("lip", -HOOK_W / 2, HOOK_W / 2, yf + ARM_LEN - ARM_T, yf + ARM_LEN, z0 + 10, z0 + 10 + ARM_T + LIP_H)
    brace = mesh_obj("brace", [(-HOOK_W / 2, yf, z0 + 10), (HOOK_W / 2, yf, z0 + 10),
                               (-HOOK_W / 2, yf, z0 + 4), (HOOK_W / 2, yf, z0 + 4),
                               (-HOOK_W / 2, yf + 14, z0 + 10), (HOOK_W / 2, yf + 14, z0 + 10)], hull=True)
    h = union("hook_holder", [body, arm, lip, brace])
    hn = NECK_HALF_BOTTOM - TAPER + CH_CLR
    ch = trapezoid_rail("ch", PLATE_T - 0.5, RAIL_H + 0.8, hn - 0.5, RAIL_H + 0.8, z0 - 1, z0 + HOLD_H + 1)
    # 45 deg flanks: channel half-width is exactly hn at the plate face (y = PLATE_T)
    boolean(h, ch, "DIFFERENCE")
    return h

def build_gauge():
    widths = [22, 23, 24, 25, 26, 27, 28]
    gap, bar_h = 4.0, 22.0
    total = sum(widths) + gap * (len(widths) + 1)
    bar = box("bar", 0, total, 0, 3.0, 0, bar_h)
    parts = [bar]; x = gap
    for w in widths:
        parts.append(finger("g", x, x + w, 6.0, L_FINGER))
        t = label(str(w), x + w / 2, 3.0, bar_h - 8, size=6)   # raised on the front face
        parts.append(t); x += w + gap
    return union("slot_gauge", parts)


# ---- gear holders (ASSUMED average item sizes; replace with measured ones) --------------------
# Hatchet (14"): handle 38 x 24 mm oval, head 110 long (poll to bit) x 45 tall x 30 thick, 355 long.
# Tactical hand shovel: 30 mm round shaft, blade 120 wide x 130 long x 3 mm, 330 long overall.
HATCH_CX    = -30.0    # handle axis, relative to the holder centre (head is centred on the holder)
HANDLE_Y    = 38.0     # handle / head centre line in Y (head back at 23, pad 3 mm behind it)
HANDLE_W, HANDLE_D = 38.0, 24.0
SHAFT_D, SHAFT_Y = 30.0, 37.5
BLADE_T, BLADE_Y = 3.0, 37.5
EXTRA = {}


def cyl(name, cx, cy, r, z0, z1, n=32):
    pts = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    return mesh_obj(name, [(x, y, z) for z in (z0, z1) for x, y in pts], hull=True)

def sub(a, *cutters):
    for c in cutters: boolean(a, c, "DIFFERENCE")
    return a

def cut_channel(h, z0, z1):
    hn = NECK_HALF_BOTTOM - TAPER + CH_CLR
    ch = trapezoid_rail("ch", PLATE_T - 0.5, RAIL_H + 0.8, hn - 0.5, RAIL_H + 0.8, z0 - 1, z1 + 1)
    return boolean(h, ch, "DIFFERENCE")

def build_head_cradle():
    """Hatchet head shelf: handle drops through the slot, head rests on the shelf against a TPU pad,
    a TPU strap loops over two posts across the front of the head."""
    z0 = STOP_H; zs = z0 + 46
    h = union("head_cradle", [box("body", -18, 18, PLATE_T, 20, z0, z0 + 60),
                              box("wing", -58, 58, 14, 20, z0, zs + 50),
                              box("shelf", -68, 68, 20, 58, zs - 10, zs),
                              box("p1", -66, -60, 49, 57, zs, zs + 34),
                              box("p2", 60, 66, 49, 57, zs, zs + 34)])
    sub(h, box("slot", HATCH_CX - 20, HATCH_CX + 20, 20, 59, zs - 11, zs + 1))
    cut_channel(h, z0, z0 + 60)
    pad = box("head_pad", -52, 52, 20, 23, zs, zs + 45)
    band = box("head_band", -71, 71, 54.3, 56.3, zs + 16, zs + 26)
    sub(band, box("h1", -66.3, -59.7, 48, 58, zs - 1, zs + 40), box("h2", 59.7, 66.3, 48, 58, zs - 1, zs + 40))
    return h, pad, band

def build_handle_clip(kind):
    """Snap-in clip for a handle or shaft: PETG block, pocket lined with TPU, narrower mouth at the front."""
    z0 = STOP_H; H = 40
    def tools(lo, hi):
        if kind == "hatchet":
            cx = HATCH_CX
            return (box("po", cx - 21, cx + 21, 24, 52, lo, hi), box("pg", cx - 19, cx + 19, 26, 50, lo - 1, hi + 1),
                    box("pm", cx - 17, cx + 17, 51, 60, lo, hi), box("lm", cx - 16, cx + 16, 49, 60, lo - 1, hi + 1))
        r = SHAFT_D / 2
        return (cyl("po", 0, SHAFT_Y, r + 2, lo, hi), cyl("pg", 0, SHAFT_Y, r, lo - 1, hi + 1),
                box("pm", -13.9, 13.9, SHAFT_Y + 0.5, 62, lo, hi), box("lm", -12.9, 12.9, SHAFT_Y + 0.5, 62, lo - 1, hi + 1))
    blk = box("blk", -56, -4, 14, 58, z0, z0 + H) if kind == "hatchet" else box("blk", -26, 26, 14, 60, z0, z0 + H)
    h = union("clip_" + kind, [box("body", -18, 18, PLATE_T, 20, z0, z0 + H), blk])
    po, pg, pm, lm = tools(z0 - 1, z0 + H + 1)
    sub(h, po, pm)
    cut_channel(h, z0, z0 + H)
    po, pg, pm, lm = tools(z0 - 2, z0 + H + 2)
    liner = sub(po, pg, lm)
    boolean(liner, box("trim", -100, 100, 0, 100, z0, z0 + H), "INTERSECT")   # trimming last keeps the caps clean
    liner.name = liner.data.name = "clip_%s_liner" % kind
    bpy.data.objects.remove(pm, do_unlink=True)
    return h, liner

def build_blade_cradle():
    """Shovel blade slot: the blade's bottom edge drops into a TPU-lined groove."""
    z0 = STOP_H; H = 50
    h = union("blade_cradle", [box("body", -18, 18, PLATE_T, 20, z0, z0 + H), box("blk", -45, 45, 14, 60, z0, z0 + H)])
    sub(h, box("g", -43, 43, BLADE_Y - 4, BLADE_Y + 4, z0 + 22, z0 + H + 1))
    cut_channel(h, z0, z0 + H)
    liner = box("blade_liner", -43, 43, BLADE_Y - 4, BLADE_Y + 4, z0 + 22, z0 + H)
    sub(liner, box("s", -44, 44, BLADE_Y - BLADE_T / 2 - 0.3 + 0.0, BLADE_Y + BLADE_T / 2 - 0.3 + 0.0 + 0.0, z0 + 24, z0 + H + 1))
    return h, liner

def export(ob, fname, rot=None):
    ob2 = ob.copy(); ob2.data = ob.data.copy(); bpy.context.scene.collection.objects.link(ob2)
    if rot: ob2.rotation_euler = rot
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT"); ob2.select_set(True)
    bpy.context.view_layer.objects.active = ob2
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    zmin = min((ob2.matrix_world @ Vector(c)).z for c in ob2.bound_box)
    ob2.location.z -= zmin
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.stl_export(filepath=os.path.join(OUT, fname), export_selected_objects=True)
    bpy.data.objects.remove(ob2, do_unlink=True)

def main(do_export=True):
    for ob in list(bpy.data.objects): bpy.data.objects.remove(ob, do_unlink=True)
    plate = build_base_plate(); pad = build_pad(); hook = build_hook_holder()
    gauge = build_gauge(); gauge.location = (-120, 0, 0)
    hc, hpad, hband = build_head_cradle()
    cr, crl = build_handle_clip("hatchet"); cs, csl = build_handle_clip("shovel"); bc, bcl = build_blade_cradle()
    EXTRA.update(head_cradle=hc, head_pad=hpad, head_band=hband, clip_hatchet=cr, clip_hatchet_liner=crl,
                 clip_shovel=cs, clip_shovel_liner=csl, blade_cradle=bc, blade_liner=bcl)
    if do_export:
        r = (0, math.pi / 2, 0)        # lie on the side: X up, so fingers and dovetail print in-plane
        export(plate, "base_plate_petg.stl", r)
        export(hook, "hook_holder_petg.stl", r)
        export(pad, "base_pad_tpu.stl", (math.pi / 2, 0, 0))
        export(gauge, "slot_gauge_petg.stl")
        for ob, fn, rot in ((hc, "head_cradle_petg.stl", r), (cr, "clip_hatchet_petg.stl", r),
                            (cs, "clip_shovel_petg.stl", r), (bc, "blade_cradle_petg.stl", r),
                            (hpad, "head_pad_tpu.stl", (math.pi / 2, 0, 0)), (hband, "head_band_tpu.stl", (math.pi / 2, 0, 0)),
                            (crl, "clip_hatchet_liner_tpu.stl", None), (csl, "clip_shovel_liner_tpu.stl", None),
                            (bcl, "blade_liner_tpu.stl", None)):
            export(ob, fn, rot)
    return plate, pad, hook, gauge

if __name__ == "__main__":
    main()
