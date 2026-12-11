# Render the usage animation to anim/molle_mounts.mp4 (960x540, EEVEE). Resumable: frames already
# on disk are skipped (headless EEVEE can segfault here), so run it again until it prints "wrote".
# Run: cd molle-mounts && until blender -b --python render_anim.py | grep -q wrote; do :; done
# Other animation: ANIM=anim_loadout.py blender -b --python render_anim.py
# Preview a few frames only:  FRAMES=1,60,114 blender -b --python render_anim.py
import bpy, os, shutil, subprocess, runpy
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = HERE + "/anim"
frames = OUT + "/frames"
os.makedirs(frames, exist_ok=True)
for n in os.listdir(frames):
    if os.path.getsize(os.path.join(frames, n)) == 0:
        os.remove(os.path.join(frames, n))
ANIM = os.environ.get("ANIM", "anim.py")
mod = runpy.run_path(HERE + "/" + ANIM, run_name="anim")
sc = mod["build_anim"]()
NAME = mod.get("OUTNAME", "molle_mounts")
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = frames + "/f_"
sc.render.use_overwrite = False
sc.render.use_placeholder = True
try:
    sc.eevee.taa_render_samples = 16
except AttributeError:
    pass
only = os.environ.get("FRAMES")
if only:
    sc.render.use_overwrite = True; sc.render.use_placeholder = False
    for f in only.split(","):
        sc.frame_set(int(f)); sc.render.filepath = "%s/p_%04d" % (OUT, int(f))
        bpy.ops.render.render(write_still=True)
    raise SystemExit("previews in " + OUT)
bpy.ops.render.render(animation=True)
missing = [f for f in range(sc.frame_start, sc.frame_end + 1)
           if not os.path.exists("%s/f_%04d.png" % (frames, f)) or os.path.getsize("%s/f_%04d.png" % (frames, f)) == 0]
for f in missing:
    if os.path.exists("%s/f_%04d.png" % (frames, f)):
        os.remove("%s/f_%04d.png" % (frames, f))
if missing:
    raise SystemExit("missing %d frames, run again" % len(missing))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(sc.render.fps),
                "-i", frames + "/f_%04d.png", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-crf", "20", OUT + "/" + NAME + ".mp4"], check=True)
shutil.rmtree(frames)
print("wrote", OUT + "/" + NAME + ".mp4")
