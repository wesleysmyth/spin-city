# python3 join.py FROMFOLDER SHOT PARTS TOFOLDER   puts the strips FROMFOLDER/SHOT-part0, -part1, ... together to one picture's layers in TOFOLDER
import json, os, shutil, sys
source, shot, parts, to = sys.argv[1:5]; parts = int(parts); assert shot.isalnum() and 1 < parts <= 32
strips = [f"{source}/{shot}-part{i}" for i in range(parts)]; about = [json.load(open(f"{s}/shot.json")) for s in strips]
first = about[0]; end = 0
for a in about: assert (a["wide"], a["high"], a["shot"], a["samples"]) == (first["wide"], first["high"], shot, first["samples"]) and a["rows"][0] == end, a["rows"]; end = a["rows"][1]
assert end == first["high"]; os.makedirs(to, exist_ok=True)
for name, size in [(g, 6) for g in first["groups"]] + [("position", 12), ("alpha", 2)]:
    with open(f"{to}/{name}.raw", "wb") as out:
        for s, a in zip(strips, about):
            assert os.path.getsize(f"{s}/{name}.raw") == (a["rows"][1] - a["rows"][0]) * a["wide"] * size, (s, name)
            with open(f"{s}/{name}.raw", "rb") as f: shutil.copyfileobj(f, out, 1 << 22)
json.dump({**first, "rows": [0, end], "seconds": sum(a["seconds"] for a in about)}, open(f"{to}/shot.json", "w")); print(shot, parts, "strips,", first["wide"], "x", end)
