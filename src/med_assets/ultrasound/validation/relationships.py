"""Teaching-specific spatial intent for the registered Guides assembly.

A rule is instantiated only for the named roles in a specific control case.
The candidate must retain those identities. Review is not a release decision.
"""

from dataclasses import dataclass
from itertools import product

from assetkit.anatomy.relationships import RuleKind


@dataclass(frozen=True)
class Rule:
    name: str
    region: str
    first: str
    second: str
    kind: RuleKind
    work: str

    def key(self, case: str) -> str:
        return f"{self.name}@{case}"


FIRST = "pregnancy-first"
MID = "pregnancy-mid"
LATE = "pregnancy-late"
NECK = "carotid-neck"
HEART = "echo-thorax"
ABDOMEN = "abdomen-s1233"
BREAST = "breast-left-hra"
THYROID = "thyroid-neck"
EARLY = "pregnancy-early"

# Includes clean controls. Absence of a measured contact is not proof of an absent part.
RULES = (
    Rule("arm-cord", FIRST, "right-arm", "umbilical-cord", "separate", "arm"),
    Rule("stomach-bladder", FIRST, "stomach", "fetal-bladder", "separate", "abdominal-organs"),
    *(
        Rule(f"{v}-jugular", NECK, f"right-{v}", "right-jugular", "separate", "carotid")
        for v in ("cca", "ica", "eca")
    ),
    Rule("sac-vein", ABDOMEN, "aaa-lumen", "ivc", "separate", "aneurysm"),
    *(
        Rule(f"{a}-{b}", HEART, a + "-lumen", b + "-lumen", "separate", "great-vessels")
        for a, b in product(
            ("aorta", "aortic-arch", "svc", "ivc"), ("pulmonary-artery", "right-pulmonary-artery")
        )
    ),
    # The 20-week assembly models the ductal junction as a separate part.
    # Never apply the adult channel rule to that junction or a valve.
    *(
        Rule(f"mid-{a}-{b}", MID, a, b, "separate", "fetal-vessels")
        for a, b in product(
            ("aortic-outflow", "superior-vena-cava"),
            ("pulmonary-outflow", "left-pulmonary-branch", "right-pulmonary-branch"),
        )
    ),
    *(
        Rule(f"{age}-{site}", region, cord, host, "attachment", work)
        for age, region, cord, body, placenta, work in (
            ("first", FIRST, "umbilical-cord", "fetus", "placenta", "arm"),
            ("mid", MID, "wall-native-cord", "bio-fetus", "wall-placenta", "mid-attachment"),
            ("late", LATE, "cord", "fetus", "placenta", "late-attachment"),
        )
        for site, host in (("insertion", body), ("placenta", placenta))
    ),
    *(
        Rule(f"origin-{v}", NECK, "right-cca", f"right-{v}", "origin", "carotid")
        for v in ("ica", "eca")
    ),
    Rule("shared-bulb", NECK, "right-ica", "right-eca", "origin", "carotid"),
    Rule("plaque", NECK, "posterior-plaque", "right-ica", "contain", "plaque"),
    Rule("nodule", THYROID, "worked-nodule", "thyroid", "contain", "containment"),
    Rule("node-core", THYROID, "right-fatty-hilum", "right-cortex", "contain", "containment"),
    *(
        Rule(
            "node-" + case,
            BREAST,
            f"left-{prefix}hilum",
            f"left-{prefix}capsule",
            "contain",
            "containment",
        )
        for case, prefix in (("normal", ""), ("variant", "abnormal-"))
    ),
    *(
        Rule(
            f"stone-{pose}", ABDOMEN, f"calculus-{pose}", "biliary-lumen", "contain", "containment"
        )
        for pose in ("decubitus", "supine")
    ),
    Rule("embryo", EARLY, "embryo", "gestational-sac", "contain", "containment"),
)

# A reference inside a documented host has a different meaning from a crossing.
# Exact named cases and extent come from the frozen assembly, never a percentage test.
CONTEXT = {
    EARLY: (("gestational-sac", "amnion"), ("gestational-sac", "yolk-sac")),
    FIRST: (
        ("amniotic-fluid", "fetus"),
        ("fetus", "right-arm"),
        ("fetus", "fetal-bladder"),
        ("fetus", "stomach"),
        ("fetus", "calvarium"),
    ),
    MID: (
        ("amniotic-cavity", "bio-fetus"),
        ("wall-native-cord", "wall-umbilical-vein"),
        ("wall-native-cord", "wall-umbilical-arteries"),
    ),
    LATE: (("amniotic-cavity", "fetus"), ("fetus", "calvarium"), ("cord", "umbilical-vein")),
    ABDOMEN: (("right-collecting", "kidney-right"),),
    BREAST: (("fat", "target"), ("fat", "left-extended-gland")),
    HEART: tuple(
        (a + "-lumen", b + "-lumen")
        for a, b in (
            ("lv", "lvot"),
            ("rv", "rvot"),
            ("lvot", "aorta"),
            ("rvot", "pulmonary-artery"),
            ("aorta", "aortic-arch"),
            ("aortic-arch", "descending-aorta"),
            ("pulmonary-artery", "right-pulmonary-artery"),
            ("ra", "svc"),
            ("ra", "ivc"),
        )
    ),
}
REVIEW = {
    EARLY: (("gestational-rim", "gestational-sac"), ("gestational-rim", "uterus")),
    FIRST: (
        ("nt-fluid", "posterior-skin"),
        ("nuchal-fluid", "posterior-skin"),
        ("amnion-window", "placenta"),
        ("calvarium", "choroid-plexus"),
    ),
    MID: (
        ("wall-altered-cord", "wall-membrane"),
        ("bio-falx", "bio-normal-cavum"),
        ("wall-altered-cord", "wall-open-fetus"),
        ("bio-cerebellum", "bio-falx"),
    ),
    LATE: (("falx", "cavum"), ("falx", "thalami"), ("cavum", "thalami")),
    THYROID: tuple(
        ("thyroid", v)
        for v in (
            "internal-jugular-right",
            "internal-jugular-left",
            "carotid-right",
            "carotid-left",
            "trachea",
        )
    ),
    BREAST: (("ducts", "target"),),
    ABDOMEN: (
        ("liver", "liver-kidney-right"),
        *product(("aaa-outer-wall", "mural-thrombus"), ("pancreas", "ivc")),
        ("aaa-lumen", "pancreas"),
    ),
    NECK: tuple(("right-scm", a) for a in ("right-ica", "right-eca", "right-jugular")),
}


def classify(region: str, a: str, b: str) -> RuleKind:
    """Classify a reference pair. No blanket exception for a new case or a new contact."""
    pair = {a, b}
    for rule in RULES:
        if rule.region == region and {rule.first, rule.second} == pair:
            return rule.kind
    if any(pair == set(names) for names in CONTEXT.get(region, ())):
        return "bounded"
    if region == MID and (
        any("-valve-" in role for role in pair)
        or pair
        & {
            "left-atrium",
            "right-atrium",
            "left-ventricle",
            "right-ventricle",
            "ductus-arteriosus",
            "oval-foramen-flap",
        }
        and not pair & {"amniotic-cavity", "bio-fetus"}
    ):
        return "review"
    if region == HEART:
        if (a.endswith("-wall") and b == a.removesuffix("-wall") + "-lumen") or (
            b.endswith("-wall") and a == b.removesuffix("-wall") + "-lumen"
        ):
            return "bounded"
        if (a.endswith("-lumen") and b.endswith("-lumen")) or any(
            "-hinge" in x or "-cusp-" in x or "-sheet-" in x for x in pair
        ):
            return "review"
    if any(pair == set(names) for names in REVIEW.get(region, ())):
        return "review"
    return "pending"
