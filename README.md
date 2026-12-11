# molle-mounts

Quiet, modular, quick-release mounts for a slotted MOLLE panel on a 4Runner rear window: a base
plate that hangs on the panel slots, plus swappable holders (hook now; axe, shovel, knife and
recovery-gear holders next). Designed parametrically in Blender (Python), printed in PETG with TPU
95A for every contact surface. **Dead quiet is the main rule: nothing may rattle.**

## Status

First draft, nothing printed yet. The panel numbers are **assumed** and marked `# ASSUMED` at the
top of `molle.py` (slot 25 x 30 mm, pitch 38 mm, panel/webbing 4 mm thick). Print the gauge first.

## Parts (`print/`)

| File | Material | What |
| --- | --- | --- |
| `slot_gauge_petg.stl` | PETG | Seven test fingers, 22-28 mm wide, labelled. Push each into a slot; the widest that goes in freely is the width to use. Print this first (about 15 min). |
| `base_plate_petg.stl` | PETG | 50 x 97 mm plate with two hook fingers (through the slots, then drop 10 mm so the feet lock behind the bar) and a tapered 45 degree dovetail rail. Printed on its side so fingers and rail are in-plane (strong, no supports). |
| `base_pad_tpu.stl` | TPU 95A | 2 mm pad between plate and panel (stops buzzing, grips). Has cut-outs for the fingers. |
| `hook_holder_petg.stl` | PETG | Test holder: J-hook on a block that slides down the rail. The channel is 0.15 mm looser than the rail at the top and about 0.25 mm tighter at the bottom, so it wedges tight as it seats. |

## Build

Requires [Blender](https://www.blender.org/) 5.x.

```
cd molle-mounts
blender -b --python molle.py        # rewrites print/*.stl
```

Or run `molle.py` inside a live Blender session to see the assembly. Change the numbers at the
top of the file (`SLOT_W`, `SLOT_H`, `PITCH`, `PANEL_T`, `TAPER`, ...) and rebuild.

## Use

1. Print and test the gauge on the panel; measure slot height and slot pitch with a ruler.
2. Update the `ASSUMED` numbers, rebuild, print the plate, pad and hook.
3. Fit the pad on the back of the plate, push the fingers through two slots one above the other,
   let the plate drop; the feet lock behind the bar.
4. Slide a holder down the rail until it bottoms on the stop. Lift it straight up to remove it.

## Hatchet and tactical shovel (prototype, average sizes)

All item sizes are **assumed averages** (`molle.py`, "gear holders"): hatchet 14" with a 38 x 24 mm
handle and a 110 x 45 x 30 mm head; hand shovel 330 mm with a 30 mm shaft and a 120 x 130 x 3 mm
blade. Replace them with real measurements, rebuild, and the holders follow.

Each item uses two holders on two base plates at least 150 mm apart. Every holder has the same
dovetail back, so it slides onto any plate.

| Holder | Plates | What it does |
| --- | --- | --- |
| `head_cradle_petg` + `head_pad_tpu` + `head_band_tpu` | top | Hatchet head sits on a shelf; the handle drops through a slot; TPU strap loops over two posts across the head and pulls it back onto the pad. |
| `clip_hatchet_petg` + `clip_hatchet_liner_tpu` | lower | Snap-in clip for the handle (TPU-lined pocket, narrower mouth). |
| `blade_cradle_petg` + `blade_liner_tpu` | bottom | Shovel blade's bottom edge drops into a TPU-lined slot. |
| `clip_shovel_petg` + `clip_shovel_liner_tpu` | upper | Snap-in clip for the round shaft. |

Remove: flip the strap off, lift 8 mm (hatchet) or 40 mm (shovel), pull straight out.

## Animation

`anim_loadout.py` shows the hatchet and shovel going on and off (`ANIM=anim_loadout.py blender -b --python render_anim.py` writes `anim/loadout.mp4`).

## Animation (first mount)

`anim.py` keys a 19 s usage animation (hang the plate, slide the holder on, drop a strap roll in,
grab it and put it back, swap the holder); `render_anim.py` renders `anim/molle_mounts.mp4`
(960x540). Resumable, since headless EEVEE can segfault on this machine:

```
until blender -b --python render_anim.py | grep -q wrote; do :; done
mpv anim/molle_mounts.mp4
```

Preview single frames with `FRAMES=60,215 blender -b --python render_anim.py`. To watch it in a
live Blender, `exec(open("anim.py").read()); build_anim()` and press Space.

## Silence rules

- No loose clearance wherever an item can move: preload with the wedge dovetail and TPU.
- Every contact surface (cradles, hooks, panel side) is TPU or lined with felt/neoprene.
- Items are held by tension (TPU strap or flexing band), not by a rigid snap gate.
- Long items (shovel, axe) get two clamp points 150 mm or more apart.

## To do

- A lock so the plate cannot lift off the panel (TPU wedge or spring tab).
- TPU shim for the dovetail; test the wedge fit with a print.
- Holders: axe, shovel, knife, strap roll, shackle, traction board.
