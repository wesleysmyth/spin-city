"""Draws the check sheet in Blender: every person from behind, from the side and three-quarter front.

blender -b --factory-startup --python-exit-code 1 -P sheet.py -- people.npz sheet.jpg
"""
import math
import os
import sys

import numpy as np

CELL_W, CELL_H = 1.5, 2.0   # metres of one view; 400 px tall
PER_ROW = 2                 # people side by side
VIEWS = (0, 90, 150)        # turn about y: 0 shows the back, 90 the side, 150 three-quarter front


def box(x0, x1, y0, y1, z0, z1):
    v = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return v, np.array([t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))])


def furniture(name, seat):
    """What the person is meant to touch, as thin plates, so that a wrong height shows."""
    out = []
    if seat > 0.45:
        out += [box(-0.22, 0.22, seat - 0.04, seat, -0.22, 0.2), box(-0.6, 0.6, 0.73, 0.76, -0.75, -0.27)]
    elif seat > 0:
        out += [box(-0.5, 0.5, seat - 0.1, seat, -0.25, 0.3)]
    if name == "counter_lean":
        out += [box(-0.55, 0.55, 0.86, 0.9, -0.75, -0.36)]
    if name == "stand_shelf":
        out += [box(-0.1, 0.55, 1.62, 1.645, -0.62, -0.38)]
    return out


def layout(path):
    """All views as one scene in the x/y plane, camera looking along -z."""
    d = np.load(path)
    names = [str(n) for n in d["names"]]
    V, F, C, base = [], [], [], 0

    def add(v, f, c):
        nonlocal base
        V.append(v)
        F.append(f + base)
        C.append(c)
        base += len(v)

    rows = math.ceil(len(names) / PER_ROW)
    for i, name in enumerate(names):
        for k, turn in enumerate(VIEWS):
            t = math.radians(turn)
            R = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
            col = (i % PER_ROW) * len(VIEWS) + k
            at = np.array([(col + 0.5) * CELL_W, (rows - 1 - i // PER_ROW) * CELL_H + 0.08, 0])
            if turn == 90:
                at[0] += 0.12 if d["seat"][i] > 0 else 0.0
            add(d[f"V{i}"] @ R.T + at, d[f"F{i}"], d[f"C{i}"])
            for v, f in furniture(name, float(d["seat"][i])):
                if turn != 0 or v[:, 2].max() < 0:
                    add(v @ R.T + at, f, np.tile((0.30, 0.22, 0.14), (len(f), 1)))
            floor = box(-0.7, 0.7, -0.012, 0.0, -0.01, 0.01)
            add(floor[0] + at, floor[1], np.tile((0.05, 0.05, 0.05), (len(floor[1]), 1)))
    width = PER_ROW * len(VIEWS) * CELL_W
    return np.vstack(V), np.vstack(F), np.vstack(C), width, rows * CELL_H


def main(npz, out):
    import bpy

    V, F, C, width, height = layout(npz)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    me = bpy.data.meshes.new("people")
    me.from_pydata(V.tolist(), [], F.tolist())
    attr = me.attributes.new("albedo", "FLOAT_COLOR", "FACE")
    attr.data.foreach_set("color", np.hstack([C, np.ones((len(C), 1))]).astype(np.float32).ravel())
    mat = bpy.data.materials.new("albedo")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    pick = nodes.new("ShaderNodeAttribute")
    pick.attribute_name = "albedo"
    bsdf = nodes["Principled BSDF"]
    mat.node_tree.links.new(pick.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.75
    me.materials.append(mat)
    scene = bpy.context.scene
    scene.collection.objects.link(bpy.data.objects.new("people", me))

    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.ortho_scale = max(width, height)
    camera = bpy.data.objects.new("cam", cam)
    camera.location = (width / 2, height / 2, 30)
    scene.collection.objects.link(camera)
    scene.camera = camera
    for energy, rx, ry in ((2.2, -40, -30), (0.9, -10, 55)):
        sun = bpy.data.lights.new("sun", "SUN")
        sun.energy = energy
        sun.angle = math.radians(40)
        o = bpy.data.objects.new("sun", sun)
        o.rotation_euler = (math.radians(rx), math.radians(ry), 0)
        scene.collection.objects.link(o)
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    back = world.node_tree.nodes["Background"]
    back.inputs["Color"].default_value = (0.55, 0.57, 0.6, 1)
    back.inputs["Strength"].default_value = 0.75
    scene.world = world

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = int(width * 200)
    scene.render.resolution_y = int(height * 200)
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    scene.render.filepath = os.path.abspath(out)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--") + 1:][:2])
