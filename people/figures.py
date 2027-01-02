"""The fourteen people: who they are and what they wear. Pure data, read by build.py and pose.py."""

SKIN = "skins/{0}/{0}.mhmat"
EYES = "eyes/low-poly/low-poly.mhclo"


def person(name, female, age, height, weight, muscle, race, skin, hair, haircol, wear, pose):
    """race is (african, asian, caucasian). wear is a list of (asset folder, sRGB tint or None)."""
    return dict(name=name, female=female, age=age, height=height, weight=weight, muscle=muscle,
                race=race, skin=skin, hair=hair, haircol=haircol, wear=wear, pose=pose)


# Tints are sRGB 0..255. A dict tints the parts of a one-piece outfit above and below the waist.
FIGURES = [
    person("desk_typing_1", True, 31, 1.66, .48, .50, (0, .8, .2), "young_asian_female",
           "ponytail01", (28, 22, 20),
           [("toigo_fisherman_sweater", (126, 60, 52)), ("toigo_wool_pants", (58, 60, 66)),
            ("toigo_flats", (38, 34, 34))], "typing"),
    person("desk_typing_2", False, 45, 1.80, .62, .52, (0, 0, 1), "middleage_caucasian_male",
           "short02", (74, 52, 36),
           [("male_casualsuit03", {"top": (86, 104, 124), "low": (52, 58, 74)}), ("shoes01", (78, 52, 36)),
            ("spamrakuen_tbm_glasses_frames_01", (30, 28, 28))], "typing2"),
    person("desk_chin", True, 26, 1.70, .45, .55, (1, 0, 0), "young_african_female",
           "afro01", (24, 18, 16),
           [("toigo_basic_tucked_t-shirt", (170, 132, 70)), ("toigo_wool_pants", (50, 48, 52)),
            ("shoes06", (150, 148, 144))], "chin"),
    person("desk_leaning_back", False, 38, 1.86, .52, .68, (.9, 0, .1), "young_african_male",
           "short01", (20, 16, 14),
           [("male_casualsuit05", {"top": (70, 78, 62), "low": (58, 66, 84)}), ("shoes04", (36, 32, 32))],
           "leanback"),
    person("desk_writing", True, 58, 1.63, .66, .42, (0, 0, 1), "old_caucasian_female",
           "toigo_curled_under_bob", (150, 146, 142),
           [("toigo_female_suit_2", {"top": (72, 92, 96), "low": (56, 58, 64)}),
            ("toigo_mj_cloth_shoes", (34, 32, 34))], "writing"),
    person("sofa_relaxed", False, 70, 1.74, .68, .40, (0, .1, .9), "old_caucasian_male",
           "short04", (168, 166, 164),
           [("male_casualsuit02", {"top": (122, 110, 96), "low": (66, 68, 74)}), ("shoes05", (110, 100, 88)),
            ("spamrakuen_sagerfrogs_glasses_02", (60, 46, 40))], "sofa_relaxed"),
    person("sofa_phone", True, 22, 1.68, .47, .48, (.4, .2, .4), "young_caucasian_female2",
           "long01", (52, 34, 26),
           [("female_casualsuit01", {"top": (150, 146, 136), "low": (62, 80, 108)}),
            ("shoes06", (176, 172, 166))], "sofa_phone"),
    person("stand_arms_crossed", False, 52, 1.72, .70, .55, (0, 1, 0), "middleage_asian_male",
           "short03", (38, 34, 34),
           [("namuhekam_male_polo_shirt", (64, 88, 78)), ("toigo_wool_pants", (112, 98, 76)),
            ("shoes03", (44, 36, 32))], "crossed"),
    person("stand_looking_out", True, 67, 1.60, .60, .40, (1, 0, 0), "old_african_female",
           "bob02", (112, 108, 104),
           [("toigo_fisherman_sweater", (112, 92, 118)), ("toigo_wool_pants", (64, 60, 58)),
            ("toigo_ankle_boots_female", (52, 38, 32))], "looking"),
    person("stand_phone_ear", False, 29, 1.83, .45, .58, (.2, .2, .6), "young_caucasian_male",
           "short02", (26, 22, 20),
           [("male_casualsuit06", {"top": (186, 182, 174), "low": (54, 70, 96)}), ("shoes05", (96, 96, 100))],
           "phone_ear"),
    person("stand_cup", True, 40, 1.75, .52, .50, (0, 0, 1), "middleage_caucasian_female",
           "braid01", (112, 58, 32),
           [("female_elegantsuit01", {"top": (60, 74, 104), "low": (60, 58, 60)}),
            ("toigo_ballet_flats", (40, 34, 36))], "cup"),
    person("stand_shelf", True, 34, 1.64, .50, .52, (0, .6, .4), "young_asian_female",
           "bob01", (36, 26, 24),
           [("female_casualsuit01", {"top": (82, 112, 108), "low": (70, 70, 80)}), ("shoes02", (90, 74, 60))],
           "shelf"),
    person("walking", False, 24, 1.88, .42, .60, (.6, 0, .4), "young_african_male",
           "afro01", (26, 20, 18),
           [("male_casualsuit04", {"top": (156, 92, 62), "low": (48, 56, 72)}), ("shoes06", (188, 186, 180))],
           "walking"),
    person("counter_lean", False, 61, 1.76, .74, .45, (0, 0, 1), "old_caucasian_male",
           "short04", (128, 120, 112),
           [("male_casualsuit01", {"top": (96, 106, 120), "low": (84, 74, 62)}), ("shoes01", (60, 42, 30))],
           "counter"),
]
