# Runs inside make.py and shares its names. Who is at home: first part chooses a place, a direction and a figure for everybody, second part (figures_in) puts them there.
# people.npz holds the figures (MakeHuman, CC0): x to their right, y up, they look to -z, feet at 0. Every figure is stored once and used many times.
PEOPLE = []  # figure, place, where they look, colour of what they wear
FIGURES = np.load(f"{HERE}/people.npz") if os.path.exists(f"{HERE}/people.npz") else None
NAMED = {str(x): i for i, x in enumerate(FIGURES["names"])} if FIGURES is not None else {}
crowd = np.random.default_rng(9103)
def someone(names, p_, d_):
    """people at the places p_ (world), who look along d_; each gets one of the figures called names"""
    if not len(p_) or FIGURES is None: return
    tint_ = np.array([(1, 1, 1), (0.75, 0.78, 0.85), (1.15, 1.05, 0.9), (0.55, 0.55, 0.6), (1.0, 0.8, 0.75), (0.8, 0.95, 1.1)])[crowd.integers(6, size=len(p_))]
    PEOPLE.append((np.array([NAMED[x] for x in names])[crowd.integers(len(names), size=len(p_))], np.asarray(p_, float), np.asarray(d_, float), tint_))
def at_home(names, w, x, z, fx, fz, y=None):
    """the same for rooms: w says in which ones, x and z where (metres), fx and fz where they look"""
    i_ = np.flatnonzero(w)
    if not len(i_): return
    a_, b__ = np.broadcast_to(np.asarray(fx, float), n)[i_][:, None], np.broadcast_to(np.asarray(fz, float), n)[i_][:, None]; d_ = right[i_] * a_ + inward[i_] * b__; d_[:, 2] = 0
    someone(names, in_room(i_, of(x, i_), of(low if y is None else y, i_), of(z, i_))[:, 0], d_ / np.linalg.norm(d_, axis=1)[:, None])
def rooms_with_people():
    seen_ = near_ > 4; coin = lambda p_: crowd.random(n) < p_
    at_home(["desk_typing_1", "desk_typing_2", "desk_chin", "desk_leaning_back", "desk_writing"], busy & seen_, chair_x, chair_z, -sa, ca)
    on_sofa = sofa & seen_ & coin(0.55); side__ = np.where(coin(0.5), -1, 1) * np.maximum(0.1, (sl - 0.2) / 2); at_home(["sofa_relaxed", "sofa_phone"], on_sofa, cx2 + side__, cz2 - 0.02, 0.0, -1.0, low + 0.065)
    at_cook = cook & seen_ & (rd > 1.5) & coin(0.5); at_home(["counter_lean"], at_cook, kx + (crowd.random(n) - 0.5) * np.maximum(0.0, kw - 0.5), rd - 1.02, 0.0, 1.0)
    at_shelf = shelf & seen_ & ~busy & (rd > 1.5) & coin(0.12); at_home(["stand_shelf"], at_shelf, qx, rd - 0.72, 0.0, 1.0)
    alone = seen_ & ~busy & ~on_sofa & ~at_cook & ~at_shelf & (rd > 1.3); out__ = alone & coin(0.085); a_ = (crowd.random(n) - 0.5) * 1.0
    at_home(["stand_looking_out", "stand_cup", "stand_arms_crossed", "stand_phone_ear"], out__, x0 + 0.45 + (W_ - 0.9) * crowd.random(n), 0.42 + 0.25 * crowd.random(n), np.sin(a_), -np.cos(a_))
    inside_ = alone & ~out__ & (rd > 1.9) & coin(0.06); a_ = crowd.random(n) * TAU; at_home(["walking", "stand_phone_ear", "stand_cup"], inside_, x0 + 0.5 + (W_ - 1.0) * crowd.random(n), np.minimum(rd - 0.6, 0.9 + 0.8 * crowd.random(n)), np.sin(a_), np.cos(a_))
LEGS = (kind == FOLK) & (np.abs(A["HX"] - 0.19 * M) < 1e-4) & (np.abs(A["TAPER"] + 0.25) < 1e-4)
WHOLE = (kind == FOLK) & np.any([(np.abs(A["HX"] - a_ * M) < 1e-4) & (np.abs(A["TAPER"] - t_) < 1e-4) for a_, t_ in ((0.19, -0.25), (0.26, 0.35), (0.11, 0.25))], 0)  # the three parts of every person in the plan
def streets_with_people():
    b_ = np.flatnonzero(LEGS)
    # nobody walks through the stream: who stands in it in the plan goes over the bridge next to it
    lx_, ly_ = A["X"][b_] * math.cos(GATE) + A["Y"][b_] * math.sin(GATE), -A["X"][b_] * math.sin(GATE) + A["Y"][b_] * math.cos(GATE); wet_ = (lx_ > 27) & (np.abs(ly_) < 1.5)
    r_ = np.hypot(A["X"][b_], A["Y"][b_]); a_ = np.arctan2(A["Y"][b_], A["X"][b_]); p_ = np.stack([A["X"][b_], A["Y"][b_], A["Z"][b_] - A["HZ"][b_]], -1)
    for i_ in np.flatnonzero(wet_): near_b = min(BRIDGES, key=lambda x_: abs(x_[0] - lx_[i_])); p_[i_] = at_gate(near_b[0] + (crowd.random() - 0.5) * near_b[2] * 0.6, ly_[i_], near_b[1] + arch(ly_[i_]))
    far_ = np.stack([np.cos(a_), np.sin(a_), 0 * a_], -1); along = np.stack([-np.sin(a_), np.cos(a_), 0 * a_], -1)
    # some in the plan climb a ladder, and nobody here knows how to climb: who has nothing wide enough under the feet comes down and stands next to the ladder
    floor_ = np.where(r_ > 86, 0.0, 3.0 * np.minimum(np.ceil((86 - r_) / 8), 8)); wide_ = np.flatnonzero((np.minimum(A["HX"], A["HY"]) > 0.025) & (A["HX"] < 60) & (kind != FOLK)); top_ = (A["Z"] + A["HZ"])[wide_]; down = []
    for i_ in np.flatnonzero((p_[:, 2] > floor_ + 0.12) & ~wet_):
        x_, y_ = A["X"][wide_] - p_[i_, 0], A["Y"][wide_] - p_[i_, 1]; c_, s_ = A["CA"][wide_], A["SA"][wide_]
        on_ = (np.abs(x_ * c_ + y_ * s_) < A["HX"][wide_] + 0.12) & (np.abs(y_ * c_ - x_ * s_) < A["HY"][wide_] + 0.12) & (np.abs(top_ - p_[i_, 2]) < 0.12)
        if not on_.any(): down.append(i_)
    p_[down, 2] = floor_[down]; p_[down] += along[down] * 0.26; say("people who came down from a ladder:", len(down))
    edge = np.min([np.abs(r_ - q_) for q_ in [86.0 - 8 * k_ for k_ in range(7)] + [30.0, 100.0]], 0) < 0.42; lean = edge & ~wet_ & (crowd.random(len(b_)) < 0.6); walk = ~lean & ((crowd.random(len(b_)) < 0.6) | wet_); way_ = np.where(crowd.random(len(b_)) < 0.5, -1.0, 1.0)[:, None]; t_ = crowd.random(len(b_)) * TAU
    some_way = far_ * np.cos(t_)[:, None] + along * np.sin(t_)[:, None]
    walkers = [x for x in ("walking", "walk_man", "walk_woman", "walk_office", "walk_old") if x in NAMED]; talkers = [x for x in ("stand_talking", "stand_talking_2", "stand_arms_crossed", "stand_cup", "stand_behind") if x in NAMED]
    someone([x for x in ("stand_looking_out", "stand_arms_crossed", "stand_cup", "stand_behind") if x in NAMED], p_[lean], far_[lean]); someone(walkers, p_[walk], (along * way_)[walk]); rest = ~lean & ~walk; someone(["stand_phone_ear", "stand_cup", "stand_looking_out", *talkers], p_[rest], some_way[rest])
    # few people are out alone: some who walk have somebody next to them, some who stand talk to somebody
    beside, facing = walk & ~wet_ & (crowd.random(len(b_)) < 0.34), rest & (crowd.random(len(b_)) < 0.5)
    someone(walkers, (p_ + far_ * np.where(r_ > 95, -1, 1)[:, None] * 0.66 * M + along * (crowd.random(len(b_)) - 0.5)[:, None] * 0.3 * M)[beside], (along * way_)[beside]); someone(talkers, (p_ + some_way * 0.95 * M)[facing], -some_way[facing])
    # and some sit: on the benches they look out over the clouds, under the umbrellas they look at each other
    for side in (-0.45, 0.42):
        a2 = BENCHES[crowd.random(len(BENCHES)) < 0.34]; someone(["sofa_relaxed", "sofa_phone"], place_of(a2, 99.3, 0.0, np.full(len(a2), side), -0.06, 0.055), np.stack([np.cos(a2), np.sin(a2), 0 * a2], -1))
    for where_, to_ in STOOLS:
        t2 = crowd.random(len(where_)) < 0.5; d_ = to_ * np.array([1, 1, 0]); someone(["desk_chin", "desk_leaning_back", "desk_writing", "sofa_phone"], (where_ + up * 0.005 * M)[t2], (d_ / np.linalg.norm(d_, axis=1)[:, None])[t2])
def person_(node, math_, mat):
    """skin, hair, cloth, shoes: which one it is stands in `tone`; the cloth takes the colour of its wearer"""
    what_ = attr(node, "tone", "Fac"); is_ = lambda k_: math_("COMPARE", what_, float(k_), 0.25); own_colour = node("ObjectInfo").outputs["Color"]; where = node("TexCoord").outputs["Object"]
    weave = node("TexNoise", in_Vector=where, in_Scale=45.0, in_Detail=4.0).outputs["Fac"]; who_ = node("ObjectInfo").outputs["Random"]; draw_ = lambda k_: math_("FRACT", math_("MULTIPLY", who_, k_))
    worn = node("VectorMath", operation="MULTIPLY", in_0=node("HueSaturation", in_Hue=draw_(17.31), in_Saturation=math_("ADD", 0.10, math_("MULTIPLY", math_("POWER", draw_(53.77), 1.6), 0.85)), in_Value=math_("ADD", 0.45, math_("MULTIPLY", draw_(113.9), 0.95)), in_Color=attr(node, "rgb")).outputs[0], in_1=own_colour).outputs[0]
    # hair: a figure is used many times, so its hair gets another colour each time; who is grey may stay so or dye it
    own_hair = attr(node, "rgb"); pale_ = math_("GREATER_THAN", node("RGBToBW", in_Color=own_hair).outputs[0], 0.10); one_ = draw_(7.77); mix_ = lambda c_, a_, b__: node("MixRGB", in_0=c_, in_1=a_, in_2=b__).outputs[0]; over_ = lambda v_: math_("GREATER_THAN", one_, v_)
    dyed = mix_(over_(0.88), mix_(over_(0.62), mix_(over_(0.28), (1, 1, 1, 1), (0.15, 0.095, 0.06, 1)), (0.05, 0.038, 0.034, 1)), (0.62, 0.36, 0.17, 1)); born = mix_(over_(0.55), (1, 1, 1, 1), (2.0, 1.8, 1.55, 1)); fair = mix_(over_(0.975), (0.27, 0.185, 0.100, 1), (0.17, 0.055, 0.020, 1))  # one in forty has red hair, one in eight is fair
    hair_ = mix_(math_("MULTIPLY", over_(0.86), math_("SUBTRACT", 1.0, pale_)), node("VectorMath", operation="MULTIPLY", in_0=own_hair, in_1=mix_(pale_, born, dyed)).outputs[0], fair)
    col = node("MixRGB", in_0=is_(2), in_1=node("MixRGB", in_0=is_(1), in_1=attr(node, "rgb"), in_2=hair_).outputs[0], in_2=worn).outputs[0]; col = node("VectorMath", operation="SCALE", in_0=col, in_Scale=math_("ADD", 0.84, math_("MULTIPLY", weave, 0.32))).outputs[0]
    rough_ = math_("SUBTRACT", math_("ADD", 0.48, math_("MULTIPLY", is_(2), 0.42)), math_("MULTIPLY", math_("ADD", is_(4), is_(5)), 0.40))
    return node("BsdfPrincipled", in_Base_Color=col, in_Roughness=rough_, in_Sheen_Weight=math_("MULTIPLY", is_(2), 0.2)).outputs[0]
def figures_in():
    from mathutils import Matrix
    if not PEOPLE: return
    mat = material("person", person_); meshes = {}; who, place, looks, tint_ = (np.concatenate([x[i] for x in PEOPLE]) for i in range(4)); z_ = -looks; x_ = np.cross(up, z_)
    for i in range(len(who)):
        f = int(who[i])
        if f not in meshes:
            V_, F_, C_, W_what = FIGURES[f"V{f}"], FIGURES[f"F{f}"], FIGURES[f"C{f}"], FIGURES[f"M{f}"]; me = bpy.data.meshes.new(f"person {f}")
            me.vertices.add(len(V_)); me.vertices.foreach_set("co", V_.astype(np.float32).ravel()); me.loops.add(F_.size); me.loops.foreach_set("vertex_index", F_.astype(np.int32).ravel())
            me.polygons.add(len(F_)); me.polygons.foreach_set("loop_start", np.arange(0, F_.size, 3, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(F_), bool))
            four = np.ones((len(F_), 4), np.float32); four[:, :3] = C_; me.attributes.new("rgb", "FLOAT_COLOR", "FACE").data.foreach_set("color", four.ravel()); me.attributes.new("tone", "FLOAT", "FACE").data.foreach_set("value", W_what.astype(np.float32))
            me.update(calc_edges=True); me.materials.append(mat); meshes[f] = me
        o_ = bpy.data.objects.new("person", meshes[f]); o_.color = (*tint_[i], 1.0); m4 = Matrix.Identity(4)
        for r_ in range(3): m4[r_][0], m4[r_][1], m4[r_][2], m4[r_][3] = x_[i][r_] * M, up[r_] * M, z_[i][r_] * M, place[i][r_]
        o_.matrix_world = m4; scene.collection.objects.link(o_)
    say("people:", len(who), "of", len(meshes), "figures")
