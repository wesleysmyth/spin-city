# python3 heaven.py PLANFOLDER SHOT OUTFOLDER WIDE RAYS [AROUND]   the numbers for heaven.c, which it builds once and then starts
# OUTFOLDER: position.raw and alpha.raw from Blender, if they are there, say how far away the solid things are
import hashlib, json, math, os, subprocess, sys
import numpy as np

plan_folder, shot, out, wide, rays = sys.argv[1:6]; around = int(sys.argv[6]) if len(sys.argv) > 6 else 0
wide, rays = int(wide), int(rays); high = wide * 9 // 16
here = os.path.dirname(os.path.abspath(__file__))
plan = json.load(open(f"{plan_folder}/plan.json")); blob = open(f"{plan_folder}/plan.bin", "rb").read()
kinds = dict(Float64Array="f8", Float32Array="f4", Int32Array="i4", Uint8Array="u1")
A = {k: np.frombuffer(blob, kinds[v["type"]], v["length"], v["at"]) for k, v in plan["arrays"].items() if k in ("X", "Y", "KINDS", "windows", "FACES", "FIRST", "COLS", "ROWS", "SIDES")}
unit = lambda v: np.array(v, float) / np.linalg.norm(v)
cam, home = plan["cameras"][shot], plan["cameras"]["city"]
back, right = np.array(home["back"]), np.array(home["right"])
ahead = unit([-back[0], -back[1], 0])
# the sun is down at the left, four degrees under the horizon for us; the planet still gets its light
low = unit([-0.90 * right[0] + 0.44 * back[0], -0.90 * right[1] + 0.44 * back[1], 0.10])
planet = unit([ahead[0] + right[0] * 0.3, ahead[1] + right[1] * 0.3, 0.105 + 0.03]); pole = unit([0.34 * right[0] + 0.3 * back[0], 0.34 * right[1] + 0.3 * back[1], 1])
# how many lit windows stand in each of 24 parts of the year: they are the lamps that light the clouds
count = np.zeros(24)
for q in np.flatnonzero(A["KINDS"] == 0):
    for f in range(max(1, A["SIDES"][q])):
        n = A["COLS"][A["FACES"][q] + f] * A["ROWS"][q]; a = A["FIRST"][A["FACES"][q] + f]; count[int((math.atan2(A["Y"][q], A["X"][q]) / (2 * math.pi) % 1) * 24)] += (A["windows"][a : a + n] > 0).sum()
lines = [f"size {wide} {high} {rays}"]
s = wide / cam["wide"]; lines.append(f"lens {cam['k'] * s} {cam['cx'] * s} {cam['cy'] * s}")
for k in ("eye", "back", "right", "over"): lines.append(k + " " + " ".join(map(str, cam[k])))
lines.append("sun " + " ".join(map(str, low))); lines.append("planet " + " ".join(map(str, [*planet, *pole, math.sin(0.25)])))
# more rose in the belt makes the whole picture look painted: with the sun this low the sky is nearly blue all the way down
look = dict(zenith=(0.0050, 0.0132, 0.037), air=(0.0135, 0.030, 0.060), belt=(0.024, 0.0125, 0.0135), shade=(0.006, 0.010, 0.022), dusk=(0.155, 0.083, 0.046))
if os.environ.get("LOOK"): look.update(json.loads(os.environ["LOOK"]))
fog = look.pop("fog", 1 / 2600)
for k, v in look.items(): lines.append(k + " " + " ".join(map(str, v)))
lines.append(f"fog {fog}")
power = look.get("city", 1.0) if isinstance(look.get("city"), float) else 1.0
for i in range(24):
    a = (i + 0.5) / 24 * 2 * math.pi; p = count[i] / count.sum() * 24
    c = np.array([1.0, 0.66, 0.36]) * 210 * (0.15 + 0.85 * p) + np.array([0.25, 0.7, 1.0]) * 14  # the windows, and the strips along the rim
    lines.append("lamp " + " ".join(map(str, [88 * math.cos(a), 88 * math.sin(a), 9, *(c * power)])))
lines.append("lamp " + " ".join(map(str, [0, 0, -14, 14, 48, 62])))  # the engine under the middle
if around: lines.append(f"around {around}")
os.makedirs(out, exist_ok=True); open(f"{out}/heaven.txt", "w").write("\n".join(lines) + "\n")
if os.path.exists(f"{out}/position.raw") and os.path.getsize(f"{out}/position.raw") == wide * high * 12:
    p = np.fromfile(f"{out}/position.raw", np.float32).reshape(-1, 3); a = np.fromfile(f"{out}/alpha.raw", np.float16)
    np.where(a > 0.02, np.linalg.norm(p - np.array(cam["eye"], np.float32), axis=1), 1e9).astype(np.float32).tofile(f"{out}/depth.raw"); (a < 0.998).astype(np.uint8).tofile(f"{out}/open.raw")
build = os.path.expanduser("~/.cache/heaven"); os.makedirs(build, 0o700, exist_ok=True)  # a folder of our own: nobody else can put a program there
assert os.stat(build).st_uid == os.getuid() and not os.stat(build).st_mode & 0o022
binary = f"{build}/heaven-{hashlib.sha256(open(here + '/heaven.c', 'rb').read()).hexdigest()[:16]}"
if not os.path.exists(binary): subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", here + "/heaven.c", "-o", binary, "-lm"], check=True)
subprocess.run([binary, f"{out}/heaven.txt", out], check=True, env={**os.environ, "OMP_NUM_THREADS": str(max(1, min(8, int(os.environ.get("THREADS", min(4, os.cpu_count() or 1))))))})
if "--jpg" in sys.argv or around == 0 and os.environ.get("PREVIEW"):
    from PIL import Image
    b = np.fromfile(f"{out}/behind.raw", np.float32).reshape(high, wide, 3); Image.fromarray((np.clip(1 - np.exp(-b * 3.2), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(f"{out}/preview.jpg", quality=92)
