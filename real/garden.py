# Runs inside make.py after street.py and shares its names. Every tree, bush and hanging plant of the plan becomes a grown one (grow/grow.py, trees.npz): each is stored once and used many times.
sys.path.insert(0, f"{HERE}/grow"); from grow import plant as plant_of
GROWN = np.load(f"{HERE}/trees.npz"); SORTS = [str(x) for x in GROWN["names"]]
TALL = dict(linden=7.0, maple=4.8, column=7.3, tub=4.4, fir=7.3, vine=1.55, bush=1.3)  # how high they are as they were grown
PLANTS = []  # which, foot, its two directions on the ground, how much larger, tint
garden_ = np.random.default_rng(6151)
def grown(sort, foot, high_, turn=None, tint=None, wide_=None):
    """plants of one sort at the places foot, high_ metres high; turn: where their y looks"""
    n_ = len(foot)
    if not n_: return
    mine = [i for i, x in enumerate(SORTS) if x.startswith(sort + "_")]; turn = garden_.random(n_) * TAU if turn is None else np.asarray(turn, float); up_ = np.broadcast_to(np.asarray(high_, float), n_) / TALL[sort]
    PLANTS.append((np.array(mine)[garden_.integers(len(mine), size=n_)], np.asarray(foot, float), turn, np.stack([up_ if wide_ is None else np.broadcast_to(wide_, n_), up_], 1), (0.82 + 0.36 * garden_.random((n_, 1))) * (np.array([1.0, 1.0, 1.0]) if tint is None else np.asarray(tint))))

# ---- gardens: three cones on a trunk are a tree. Neighbours are of the same sort, and one garden in six has maples with red leaves ----
q = np.flatnonzero(kind == LEAF); first = q[same(A["TAPER"][q], 0.5)]; trunk = first - 1
assert (kind[trunk] == METAL).all() and same(A["TAPER"][first + 1], 0.55).all() and same(A["TAPER"][first + 2], 0.92).all(); OURS[trunk] = True
foot = np.stack([A["X"][trunk], A["Y"][trunk], A["Z"][trunk] - A["HZ"][trunk]], -1); tall = np.clip(2 * A["HZ"][first] / 0.34 / M * 1.22, 2.9, 9.6); r_ = np.hypot(foot[:, 0], foot[:, 1]); where_ = np.round(np.arctan2(foot[:, 1], foot[:, 0]) / TAU * 54).astype(int) * 100 + np.round(r_ / 8).astype(int)
plots, mine_ = np.unique(where_, return_inverse=True); luck_ = garden_.random((len(plots), 2)); coin = garden_.random(len(first)); small_ = tall < 4.3
sort_ = np.where(luck_[mine_, 0] < 0.40, "linden", np.where(luck_[mine_, 0] < 0.60, "maple", np.where(luck_[mine_, 0] < 0.80, "column", "fir"))); sort_ = np.where(small_ & (sort_ == "linden"), "tub", sort_); sort_ = np.where((tall > 6.3) & (sort_ == "maple"), "linden", sort_); sort_ = np.where(coin < 0.14, np.where(tall > 5, "fir", "maple"), sort_)
for s_ in np.unique(sort_):
    w = sort_ == s_; red_ = (luck_[mine_, 1] < 0.45) & (s_ == "maple"); grown(s_, foot[w], tall[w] * (1.1 if s_ in ("column", "fir") else 1.0), tint=np.where(red_[w, None], (3.1, 0.42, 0.55), (1.0, 1.0, 1.0)))
# some are lit from below: a lamp in the ground, sunk into a ring of steel
w = garden_.random(len(first)) < np.where(tall > 4, 0.45, 0.22); a_ = garden_.random(int(w.sum())) * TAU; p_ = foot[w] + np.stack([np.cos(a_), np.sin(a_), 0 * a_], -1) * (0.55 + 0.35 * garden_.random(len(a_)))[:, None] * M
lathe("steel", p_, [(0.062, 0.006), (0.065, 0.034), (0.085, 0.036), (0.095, 0.0)], (0.12, 0.12, 0.125), 14); lathe(light("lamps", KELVIN[2], 420), p_, [(0.062, 0.012), (0.0, 0.0125)], n=12)
# pots at the foot of the walls: four narrow cones are one bush
q = np.flatnonzero((kind == LEAF) & same(A["TAPER"], 0.8)); q = q[np.r_[True, np.diff(q) > 1]] if len(q) else q; four = q[:, None] + np.arange(4) if len(q) else np.zeros((0, 4), int)
if len(q): grown("bush", np.stack([A["X"][four].mean(1), A["Y"][four].mean(1), (A["Z"] - A["HZ"])[four].min(1)], -1), np.clip(2 * A["HZ"][four].max(1) / M * 0.95, 0.8, 1.7), wide_=0.95)
# what hangs down the walls: it comes over the edge of the terrace, or out of a box halfway up
q = np.flatnonzero((kind == LEAF) & (A["TAPER"] < 0)); r_ = np.hypot(A["X"][q], A["Y"][q]); a_ = np.arctan2(A["Y"][q], A["X"][q]); lip = 86.0 - 8 * np.round((86.0 - r_) / 8); top_ = A["Z"][q] + A["HZ"][q]; long_ = 2 * A["HZ"][q] / M; edge = (np.abs(r_ - lip) < 0.16) & same(top_ % 3.0, 2.8) & (r_ < 90)
foot = np.stack([np.cos(a_) * np.where(edge, lip, r_ - 0.05), np.sin(a_) * np.where(edge, lip, r_ - 0.05), np.where(edge, top_ + 0.2 + 0.012, top_)], -1)
grown("vine", foot, np.where(edge, long_ + 0.2 / M, long_) * (0.85 + 0.3 * garden_.random(len(q))), turn=a_ - math.pi / 2 + garden_.standard_normal(len(q)) * 0.06, wide_=1.0 + 0.35 * garden_.random(len(q)))
# trees in tubs on the walk and on the terraces
for where_, high_ in TUBS: grown("tub", where_, high_, tint=(1.05, 1.0, 0.95))

def plants_in():
    from mathutils import Matrix
    who, foot, turn, size_, tint_ = (np.concatenate([x[i] for x in PLANTS]) for i in range(5)); meshes = {}; bark_, green_ = material("bark", bark), material("foliage", foliage)
    for i in range(len(who)):
        f = int(who[i])
        if f not in meshes:
            V_, F_, L_, C_, T_ = plant_of(GROWN, f); n_, m_ = len(V_), len(L_); me = bpy.data.meshes.new(SORTS[f]); faces_ = np.concatenate([F_, np.arange(m_ * 4).reshape(-1, 4) + n_]).astype(np.int32)
            me.vertices.add(n_ + 4 * m_); me.vertices.foreach_set("co", np.concatenate([V_, L_.reshape(-1, 3)]).astype(np.float32).ravel()); me.loops.add(faces_.size); me.loops.foreach_set("vertex_index", faces_.ravel())
            me.polygons.add(len(faces_)); me.polygons.foreach_set("loop_start", np.arange(0, faces_.size, 4, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.arange(len(faces_)) < len(F_))
            me.materials.append(bark_); me.materials.append(green_); me.polygons.foreach_set("material_index", (np.arange(len(faces_)) >= len(F_)).astype(np.int32))
            four_ = np.ones((len(faces_), 4), np.float32); four_[len(F_):, :3] = C_; me.attributes.new("rgb", "FLOAT_COLOR", "FACE").data.foreach_set("color", four_.ravel()); me.attributes.new("tone", "FLOAT", "FACE").data.foreach_set("value", np.concatenate([np.full(len(F_), 0.5), T_]).astype(np.float32))
            me.update(calc_edges=True); meshes[f] = me
        o_ = bpy.data.objects.new("plant", meshes[f]); o_.color = (*tint_[i], 1.0); c_, s_ = math.cos(turn[i]), math.sin(turn[i]); w_, h_ = size_[i] * M; o_.matrix_world = Matrix(((c_ * w_, -s_ * w_, 0, foot[i][0]), (s_ * w_, c_ * w_, 0, foot[i][1]), (0, 0, h_, foot[i][2]), (0, 0, 0, 1))); scene.collection.objects.link(o_)
    say("plants:", len(who), "of", len(meshes), "sorts")
def foliage(node, math_, mat):
    """a leaf: waxy above, light comes through it; every plant has a green of its own"""
    c = node("VectorMath", operation="MULTIPLY", in_0=attr(node, "rgb"), in_1=node("ObjectInfo").outputs["Color"]).outputs[0]; c = node("VectorMath", operation="SCALE", in_0=c, in_Scale=math_("ADD", 0.72, math_("MULTIPLY", attr(node, "tone", "Fac"), 0.56))).outputs[0]
    through = node("VectorMath", operation="MULTIPLY", in_0=c, in_1=(1.5, 1.7, 0.55)).outputs[0]
    return node("MixShader", in_0=0.36, in_1=node("BsdfPrincipled", in_Base_Color=c, in_Roughness=0.38, in_Specular_IOR_Level=0.42).outputs[0], in_2=node("BsdfTranslucent", in_Color=through).outputs[0]).outputs[0]
def bark(node, math_, mat):
    """furrows along the trunk, patches of lichen"""
    where = node("TexCoord").outputs["Object"]; long_ = node("Mapping", in_Vector=where, in_Scale=(34.0, 34.0, 5.0)).outputs[0]; furrow = node("TexNoise", in_Vector=long_, in_Scale=1.0, in_Detail=6.0, in_Roughness=0.68, in_Distortion=0.6).outputs["Fac"]; moss = smooth_step(node, node("TexNoise", in_Vector=where, in_Scale=7.0, in_Detail=5.0).outputs["Fac"], 0.55, 0.68)
    c = node("MixRGB", in_0=math_("MULTIPLY", moss, 0.45), in_1=(0.105, 0.082, 0.062, 1), in_2=(0.15, 0.165, 0.12, 1)).outputs[0]; c = node("VectorMath", operation="SCALE", in_0=c, in_Scale=math_("ADD", 0.25, math_("MULTIPLY", smooth_step(node, furrow, 0.34, 0.66), 1.15))).outputs[0]
    return node("BsdfPrincipled", in_Base_Color=c, in_Roughness=0.88, in_Normal=node("Bump", in_Strength=0.8, in_Distance=0.008 * M, in_Height=furrow).outputs[0]).outputs[0]
say("the gardens:", {s_: int(sum(np.isin(x[0], [i for i, y in enumerate(SORTS) if y.startswith(s_ + "_")]).sum() for x in PLANTS)) for s_ in TALL})
