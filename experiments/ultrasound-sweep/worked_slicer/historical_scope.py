"""Map Wave 5D and 5E survey labels to the governed saved-scene part IDs."""

# The pregnancy overview labels group structures in playable-scene.js. Only the
# mapped constituents present in a given chapter count towards that row.
PREGNANCY_3D = {
    "Adnexa and sac wall": "left-ovary right-ovary tubal-wall gestational-rim",
    "Amniotic and gestational fluid": "amniotic-fluid amniotic-cavity wall-amniotic-cavity gestational-sac tubal-fluid",
    "Bladder": "bladder maternal-bladder fetal-bladder wall-maternal-bladder wall-fetal-bladder",
    "Fetal surface": "fetus embryo fetus-orientation bio-fetus thorax-fetus wall-fetus wall-open-fetus",
    "Fetal viscera": "stomach wall-stomach wall-kidneys thorax-lungs thorax-diaphragm @stomach",
    "Heart and great vessels": (
        "cardiac-region heart-interface model-heart thorax-atlas-heart thorax-moving-ventricular-interface "
        "thorax-right-atrium thorax-left-atrium thorax-right-ventricle thorax-left-ventricle "
        "thorax-aortic-outflow thorax-pulmonary-outflow thorax-superior-vena-cava"
    ),
    "Herniated bowel": "wall-bowel",
    "Maternal exterior": "torso",
    "Omphalocele membrane": "wall-membrane",
    "Placenta": "placenta wall-placenta",
    "Skeleton": (
        "calvarium head nasal-bone spinal-echoes femur bio-calvarium bio-nasal-bone bio-spine thorax-spine "
        "bio-right-forearm bio-left-forearm bio-right-lower-leg bio-left-lower-leg @head @femur"
    ),
    "Umbilical cord": "cord umbilical-cord wall-native-cord wall-altered-cord",
    "Uterus": "uterus wall-uterus cervical-canal wall-cervical-canal",
    "Yolk sac": "yolk-sac ectopic-yolk",
}

# A space-separated list selects exact saved IDs. @ names the within-visit
# biometry variant. Adnexal and limb labels also carry chapter-specific side.
PREGNANCY_SECTION = {
    "NT space": "nuchal-fluid nt-fluid",
    "abdominal skin": "abdomen @abdomen",
    "abdominal wall defect": "wall-wall-rim wall-neck-opening",
    "adnexal follicles": "",
    "amnion fold": "amnion-fold",
    "amniotic_cavity": "wall-amniotic-cavity amniotic-cavity",
    "amniotic_fluid": "amniotic-fluid",
    "aortic_outflow": "thorax-aortic-outflow",
    "calvarial contour": "head @head",
    "calvarium": "calvarium bio-calvarium",
    "cavum": "cavum @cavum",
    "cerebellum": "bio-cerebellum",
    "cervical_canal": "cervical-canal wall-cervical-canal",
    "choroid": "bio-choroid",
    "choroid_plexus": "choroid-plexus",
    "cisterna_magna": "bio-cisterna-magna",
    "cord": "cord umbilical-cord wall-native-cord wall-altered-cord",
    "diaphragm": "thorax-diaphragm",
    "ectopic yolk sac": "ectopic-yolk",
    "embryo": "embryo",
    "falx": "falx bio-falx @falx",
    "feet": "",
    "femur": "femur @femur",
    "fetal_bladder": "fetal-bladder wall-fetal-bladder",
    "fetus": "fetus bio-fetus thorax-fetus wall-fetus wall-open-fetus",
    "first stomach": "stomach",
    "forearm / lower-leg bones": "",
    "gestational_rim": "gestational-rim",
    "hands": "",
    "kidneys": "wall-kidneys",
    "left_atrium": "thorax-left-atrium",
    "left_ventricle": "thorax-left-ventricle",
    "lungs": "thorax-lungs",
    "maternal_bladder": "bladder maternal-bladder wall-maternal-bladder",
    "nares": "bio-nares",
    "nasal_bone": "nasal-bone bio-nasal-bone",
    "orbits": "bio-orbits",
    "ossified shaft": "femur @femur",
    "ovary": "",
    "placenta": "placenta wall-placenta",
    "posterior skin": "posterior-skin",
    "pulmonary_outflow": "thorax-pulmonary-outflow",
    "renal_pelves": "wall-renal-pelves",
    "right_atrium": "thorax-right-atrium",
    "right_ventricle": "thorax-right-ventricle",
    "sac contents": "wall-sac-fluid wall-bowel",
    "sac membrane": "wall-membrane",
    "spinal_echoes": "spinal-echoes",
    "spine": "bio-spine",
    "stomach": "stomach wall-stomach @stomach",
    "superior_vena_cava": "thorax-superior-vena-cava",
    "thalami": "thalami @thalami",
    "trachea": "thorax-trachea",
    "tubal sac": "tubal-fluid",
    "tubal wall": "tubal-wall",
    "umbilical_arteries": "wall-umbilical-arteries",
    "umbilical_cord": "cord umbilical-cord",
    "umbilical_vein": "umbilical-vein wall-umbilical-vein @umbilical-vein",
    "upper_lip": "bio-upper-lip",
    "uterus": "uterus wall-uterus",
    "ventricles": "bio-ventricles",
    "yolk_sac": "yolk-sac",
}

CHEST = {
    "Chest exterior": "skin",
    "Rib cage": "bones",
    "Costal cartilage": "cartilage",
}

HEART = {
    "LV": "lv",
    "RV": "rv",
    "LA": "la",
    "RA": "ra",
    "LVOT": "lvot",
    "RVOT": "rvot",
    "Ao": "aorta",
    "Arch": "aortic-arch",
    "DescAo": "descending-aorta",
    "PA": "pulmonary-artery",
    "RPA": "right-pulmonary-artery",
    "IVC": "ivc",
    "SVC": "svc",
}
ARCH_BRANCHES = ("brachiocephalic", "left-common-carotid", "left-subclavian")
CUSPS = "abc"
ECHO_3D = {
    **CHEST,
    **{label: port + "-wall" for label, port in HEART.items() if label in {"LV", "RV", "LA", "RA"}},
    **{
        label + "/0": port + "-wall"
        for label, port in HEART.items()
        if label not in {"LV", "RV", "LA", "RA"}
    },
    **{f"Arch branches/{idx}": name + "-wall" for idx, name in enumerate(ARCH_BRANCHES)},
    **{
        f"{label} valve cusp {idx}": f"{port}-cusp-{cusp}"
        for label, port in (("Aortic", "aortic"), ("Pulmonary", "pulmonary"))
        for idx, cusp in enumerate(CUSPS, 1)
    },
}

STANDALONE_SPECIAL = {
    # Browser witnesses report papillary anatomy without side-specific attribution.
    "LV muscle": ("", ("left-anterior-papillary", "left-posterior-papillary")),
    "RV muscle": ("", ("right-papillary",)),
    "AV leaflet": ("AV", tuple(f"aortic-cusp-{cusp}" for cusp in CUSPS)),
    "PV leaflet": ("PV", tuple(f"pulmonary-cusp-{cusp}" for cusp in CUSPS)),
    "MV leaflet": ("MV", ("mitral-sheet-a", "mitral-sheet-b")),
    "TV leaflet": ("TV", ("tricuspid-sheet-a", "tricuspid-sheet-b")),
}


def pregnancy_parts(label, role, visit, chapter):
    if role == "primary-3d":
        ids = PREGNANCY_3D[label]
    elif label in {"ovary", "adnexal follicles"}:
        side = chapter.split("-", 1)[0]
        if side not in {"left", "right"}:
            raise ValueError(f"Unknown adnexal side: {visit}/{chapter}")
        port = "ovary" if label == "ovary" else "follicles"
        ids = f"{side}-{port}"
    elif label == "forearm / lower-leg bones":
        ordinal = int(chapter.removeprefix("limb-"))
        ids = (
            "bio-right-forearm",
            "bio-left-forearm",
            "bio-right-lower-leg",
            "bio-left-lower-leg",
        )[ordinal]
    elif label in {"hands", "feet"}:
        ids = "bio-" + chapter
    else:
        ids = PREGNANCY_SECTION[label]
    variant = visit.rsplit("-", 1)[1]
    return tuple(
        "bio-" + variant + "-" + id_[1:] if id_.startswith("@") else id_ for id_ in ids.split()
    )


def standalone_parts(label):
    if label in CHEST:
        return "", (CHEST[label],)
    if label in STANDALONE_SPECIAL:
        return STANDALONE_SPECIAL[label]
    name, tissue = label.rsplit(" ", 1)
    if tissue not in {"wall", "lumen"}:
        raise ValueError(f"Unknown historical cardiac label: {label}")
    ports = ARCH_BRANCHES if name == "Arch branches" else (HEART[name],)
    return name, tuple(port + "-" + tissue for port in ports)
