import bpy, sys, os, time
# args after --: mode outdir frames...   mode=preview|final
a = sys.argv[sys.argv.index("--") + 1:]
mode, out = a[0], a[1]
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), "brickford.blend"))
sc = bpy.context.scene
os.makedirs(out, exist_ok=True)
if mode == "preview":
    sc.render.resolution_percentage = 33; sc.display.render_aa = "FXAA"
if a[2] == "range":
    frames = range(int(a[3]), int(a[4]) + 1)
elif a[2] == "all":
    frames = range(sc.frame_start, sc.frame_end + 1)
else:
    frames = [int(round(float(x) * 30)) + 1 for x in a[2:]]
t = time.time()
for f in frames:
    p = os.path.join(out, f"{f:04d}.png")
    if mode == "final" and os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
print("DONE", len(list(frames)), "frames in", round(time.time() - t), "s")
