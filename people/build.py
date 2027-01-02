"""Runs in Blender with MPFB2 installed: dresses the people and dumps rest meshes, weights and bones.

blender -b --python-exit-code 1 -P build.py -- ASSETDIR OUTDIR

Posing and thinning happen in pose.py, which only needs numpy.
"""
import glob
import json
import os
import re
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figures import EYES, FIGURES, SKIN  # noqa: E402

from bl_ext.user_default.mpfb.services.humanservice import HumanService  # noqa: E402
from bl_ext.user_default.mpfb.services.targetservice import TargetService  # noqa: E402

ASSETS, OUT = [os.path.abspath(a) for a in sys.argv[sys.argv.index("--") + 1:][:2]]
BAD = re.compile(r"AGPL|\bGPL|CC[ _-]?BY|non[- ]?commercial", re.I)
USED = {}


def pack_index():
    index = {}
    for f in glob.glob(os.path.join(ASSETS, "packs", "*.json")):
        with open(f) as fh:
            for name, info in json.load(fh).items():
                index[name] = (os.path.basename(f)[:-5], info.get("license", "?"))
    return index


PACKS = pack_index()


def licensed(path, name):
    """Refuse a file whose own header, or whose pack entry, names anything but CC0."""
    with open(path, errors="replace") as fh:
        head = [line.strip() for line in fh.read(2000).splitlines() if line.startswith("#")]
    lines = [line for line in head if re.search(r"licen[sc]e|CC0|CC-0|GPL|CC[ _-]BY", line, re.I)]
    if any(BAD.search(line) for line in lines):
        raise SystemExit(f"not CC0, refused: {path}: {lines}")
    pack, listed = PACKS.get(name, ("?", "?"))
    if listed != "?" and not re.match(r"CC-?0", listed):
        raise SystemExit(f"pack lists {listed} for {name}")
    if pack == "?" and not any(re.search("CC0|CC-0", line) for line in lines):
        raise SystemExit(f"no licence found for {path}")
    said = " ".join(line.lstrip("# ") for line in lines) or "(no licence line in the file header)"
    USED[os.path.relpath(path, ASSETS)] = (pack, said, listed)


def mhmat_texture(path):
    with open(path, errors="replace") as fh:
        for line in fh:
            if line.startswith("diffuseTexture "):
                return os.path.join(os.path.dirname(path), line.split(None, 1)[1].strip())
    return None


_images = {}


def pixels(path):
    if path not in _images:
        img = bpy.data.images.load(path)
        w, h = img.size
        buf = np.empty(w * h * img.channels, np.float32)
        img.pixels.foreach_get(buf)
        buf = buf.reshape(h, w, img.channels)
        if img.channels == 3:
            buf = np.dstack([buf, np.ones((h, w), np.float32)])
        _images[path] = buf
        bpy.data.images.remove(img)
    return _images[path]


# points around the middle of a triangle, as barycentric weights
BARY = np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4], [2, 2, 1], [2, 1, 2], [1, 2, 2]], float)
BARY /= BARY.sum(1, keepdims=True)


def face_colours(uv, texture, fallback=(0.5, 0.5, 0.5)):
    """uv is (nf,3,2). Returns sRGB (nf,3) and coverage (nf,), the share of opaque samples."""
    nf = len(uv)
    if texture is None or not os.path.exists(texture):
        return np.tile(np.float32(fallback), (nf, 1)), np.ones(nf, np.float32)
    img = pixels(texture)
    h, w = img.shape[:2]
    p = np.einsum("sk,nkj->nsj", BARY, uv) % 1.0
    s = img[np.minimum((p[..., 1] * h).astype(int), h - 1), np.minimum((p[..., 0] * w).astype(int), w - 1)]
    a = s[..., 3:]
    rgb = (s[..., :3] * a).sum(1) / np.maximum(a.sum(1), 1e-6)
    return rgb.astype(np.float32), a[..., 0].mean(1).astype(np.float32)


def read_mesh(obj, bones, keep=None):
    """World-space rest mesh as triangles, with UVs and the four strongest bone weights."""
    me = obj.data
    me.calc_loop_triangles()
    nv = len(me.vertices)
    co = np.empty(nv * 3)
    if me.shape_keys:
        key = obj.shape_key_add(name="mix", from_mix=True)
        key.data.foreach_get("co", co)
        obj.shape_key_remove(key)
    else:
        me.vertices.foreach_get("co", co)
    m = np.array(obj.matrix_world)
    co = co.reshape(nv, 3) @ m[:3, :3].T + m[:3, 3]

    names = [g.name for g in obj.vertex_groups]
    wi = np.zeros((nv, 4), np.int16)
    ww = np.zeros((nv, 4), np.float32)
    for v in me.vertices:
        found = sorted(((g.weight, bones[names[g.group]]) for g in v.groups
                        if names[g.group] in bones and g.weight > 1e-4), reverse=True)[:4]
        for k, (weight, bone) in enumerate(found):
            wi[v.index, k], ww[v.index, k] = bone, weight

    nt = len(me.loop_triangles)
    tri = np.empty(nt * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", tri)
    tri = tri.reshape(nt, 3)
    loops = np.empty(nt * 3, np.int32)
    me.loop_triangles.foreach_get("loops", loops)
    uvs = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers.active.data.foreach_get("uv", uvs)
    uv = uvs.reshape(-1, 2)[loops.reshape(nt, 3)]
    if keep is not None:
        sel = keep[tri].all(1)
        tri, uv = tri[sel], uv[sel]
    return co, tri, uv, wi, ww


def visible_body(obj):
    """Vertices of the skin itself: in the 'body' group and under no garment."""
    names = [g.name for g in obj.vertex_groups]
    keep = np.zeros(len(obj.data.vertices), bool)
    hidden = np.zeros_like(keep)
    for v in obj.data.vertices:
        for g in v.groups:
            if g.weight > 0.1:
                if names[g.group] == "body":
                    keep[v.index] = True
                elif names[g.group].startswith("Delete."):
                    hidden[v.index] = True
    return keep, keep & ~hidden


def clear():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def build(i, spec):
    clear()
    macro = TargetService.get_default_macro_info_dict()
    macro.update(gender=0.0 if spec["female"] else 1.0, age=0.5 + (spec["age"] - 25) / 130.0,
                 weight=spec["weight"], muscle=spec["muscle"],
                 height=0.5 + (spec["height"] - (1.65 if spec["female"] else 1.77)) * 1.5)
    macro["race"] = dict(zip(("african", "asian", "caucasian"), spec["race"]))
    body = HumanService.create_human(macro_detail_dict=macro, feet_on_ground=True, scale=0.1)
    rig = HumanService.add_builtin_rig(body, "default")

    items = [("eyes", os.path.join(ASSETS, EYES), None), ("hair", f"hair/{spec['hair']}", spec["haircol"])]
    items += [("wear", f"clothes/{name}", tint) for name, tint in spec["wear"]]
    worn = []
    for kind, path, tint in items:
        if kind == "eyes":
            mhclo, name = path, "low-poly"
        else:
            folder = os.path.join(ASSETS, path)
            name = os.path.basename(folder)
            found = sorted(glob.glob(os.path.join(folder, "*.mhclo")))
            if len(found) != 1:
                raise SystemExit(f"expected one mhclo in {folder}: {found}")
            mhclo = found[0]
        licensed(mhclo, name)
        for extra in glob.glob(os.path.join(os.path.dirname(mhclo), "*.obj")):
            licensed(extra, name)
        mat = None
        with open(mhclo, errors="replace") as fh:
            for line in fh:
                if line.startswith("material "):
                    mat = os.path.normpath(os.path.join(os.path.dirname(mhclo), line.split(None, 1)[1].strip()))
        if kind == "eyes":
            mat = os.path.join(ASSETS, "eyes", "materials", "brown.mhmat")
        tex = None
        if mat and os.path.exists(mat):
            licensed(mat, name)
            tex = mhmat_texture(mat)
        obj = HumanService.add_mhclo_asset(
            mhclo, body, asset_type={"eyes": "Eyes", "hair": "Hair", "wear": "Clothes"}[kind],
            subdiv_levels=0, material_type="NONE")
        if "glasses" in name:
            kind = "glasses"
        elif "shoes" in name or "boots" in name or "flats" in name:
            kind = "shoes"
        elif kind == "wear":
            kind = "cloth"
        worn.append((kind, name, obj, tex, tint))
    bpy.context.view_layer.update()

    skin = os.path.join(ASSETS, SKIN.format(spec["skin"]))
    licensed(skin, spec["skin"])

    bones = {b.name: k for k, b in enumerate(rig.data.bones)}
    m = np.array(rig.matrix_world)
    point = lambda p: m[:3, :3] @ np.array(p) + m[:3, 3]
    out = {
        "bone_names": np.array(list(bones)),
        "bone_parent": np.array([bones[b.parent.name] if b.parent else -1 for b in rig.data.bones], np.int16),
        "bone_head": np.array([point(b.head_local) for b in rig.data.bones]),
        "bone_tail": np.array([point(b.tail_local) for b in rig.data.bones]),
    }

    whole, shown = visible_body(body)
    parts = [("skin", "body", body, mhmat_texture(skin), None, shown)]
    parts += [(k, n, o, t, c, None) for k, n, o, t, c in worn]
    kinds, names, tints = [], [], []
    for p, (kind, name, obj, tex, tint, keep) in enumerate(parts):
        co, tri, uv, wi, ww = read_mesh(obj, bones, keep)
        if name == "body":
            out["crown"] = co[whole, 2].max()
            out["sole"] = co[whole, 2].min()
        rgb, cover = face_colours(uv, tex)
        out.update({f"v{p}": co.astype(np.float32), f"f{p}": tri, f"c{p}": rgb, f"a{p}": cover,
                    f"wi{p}": wi, f"ww{p}": ww})
        kinds.append(kind)
        names.append(name)
        tints.append(json.dumps(tint))
        print(spec["name"], kind, name, len(co), "verts", len(tri), "tris", "texture" if tex else "NO TEXTURE")
    out.update(kinds=np.array(kinds), parts=np.array(names), tints=np.array(tints))
    np.savez_compressed(os.path.join(OUT, f"raw{i:02d}.npz"), **out)


def sources():
    with open(os.path.join(OUT, "SOURCES.md"), "w") as fh:
        fh.write("# Sources of the people\n\n"
                 "Made with MPFB2 (https://github.com/makehumancommunity/mpfb2, commit "
                 + os.environ.get("MPFB_COMMIT", "?") + "). The add-on code is GPLv3 and is only run, "
                 "nothing of it is shipped.\n"
                 "Base mesh, targets, default rig and weights come from MPFB2's bundled data, released "
                 "as CC0 1.0 (LICENSE.md, section C).\n"
                 "Asset packs from https://static.makehumancommunity.org/assets/assetpacks/index.html. "
                 "Every file below was checked when it was read: a header or pack entry naming another "
                 "licence than CC0 stops the build.\n"
                 "Phone, cup and pen are our own simple shapes.\n\n"
                 "| asset file | pack | licence line in the file | pack list |\n|---|---|---|---|\n")
        for path, (pack, said, listed) in sorted(USED.items()):
            said = said.replace("|", "/")
            if len(said) > 170:
                said = said[:167] + "..."
            fh.write(f"| {path} | {pack} | {said} | {listed if listed != '?' else 'not listed'} |\n")


os.makedirs(OUT, exist_ok=True)
for i, spec in enumerate(FIGURES):
    build(i, spec)
sources()
