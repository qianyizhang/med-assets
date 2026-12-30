"""Companion teaching tasks for the complete Guides screen.

Names follow the displayed selection, including the left-sided breast model.
These are measurement hypotheses. No baseline ratings are inputs.
"""

from med_assets.ultrasound.validation import Task

CHAMBERS = (
    "ra-lumen",
    "rv-lumen",
    "la-lumen",
    "lv-lumen",
    "lvot-lumen",
    "rvot-lumen",
    "aorta-lumen",
    "pulmonary-artery-lumen",
)


def chamber_rivals(*targets: str):
    return tuple((a, b) for a in targets for b in CHAMBERS if a != b)


FETAL = ("left-ventricle", "right-ventricle", "left-atrium", "right-atrium")

OTHER_TASKS = {
    "pregnancy-early-normal--ta-orientation": Task(
        ("bladder", "uterus", "gestational-sac"), rules=(("embryo", "gestational-sac", "inside"),)
    ),
    "pregnancy-first-normal--plurality": Task(
        ("fetus", "amniotic-fluid"), context=("amniotic-fluid",)
    ),
    "pregnancy-first-normal--crl": Task(("fetus",)),
    "pregnancy-first-normal--first-placenta": Task(
        ("placenta", "uterus"), context=("uterus",), map_only=True
    ),
    "pregnancy-first-normal--axial-head": Task(
        ("calvarium", "choroid-plexus"), outlines=("calvarium",)
    ),
    "pregnancy-first-normal--first-profile": Task(("fetus", "nasal-bone"), context=("nasal-bone",)),
    "pregnancy-first-normal--first-abdomen": Task(("stomach", "fetus"), context=("fetus",)),
    "pregnancy-first-normal--first-bladder": Task(("fetal-bladder", "fetus"), context=("fetus",)),
    "pregnancy-first-normal--first-cord": Task(
        ("umbilical-cord", "fetus"),
        rules=(
            ("umbilical-cord", "fetus", "single-join"),
            ("umbilical-cord", "placenta", "intersect"),
        ),
        groups=(("umbilical-cord", 1),),
        context=("fetus",),
        map_only=True,
    ),
    "pregnancy-mid-normal--3vt": Task(
        ("aortic-outflow", "pulmonary-outflow", "thorax-trachea", "ductus-arteriosus"),
        rivals=(("aortic-outflow", "pulmonary-outflow"),),
        context=("pulmonary-outflow",),
    ),
    "pregnancy-mid-normal--lvot": Task(("left-ventricle", "aortic-outflow")),
    "pregnancy-mid-normal--rvot": Task(
        ("pulmonary-outflow", "aortic-outflow"),
        rivals=(("aortic-outflow", "pulmonary-outflow"),),
        context=("aortic-outflow",),
    ),
    "pregnancy-mid-normal--bladder": Task(("wall-fetal-bladder", "wall-umbilical-arteries")),
    "pregnancy-mid-normal--biometry-head": Task(("bio-calvarium",), outlines=("bio-calvarium",)),
    "pregnancy-mid-normal--transventricular": Task(
        ("bio-ventricles", "bio-falx"), context=("bio-falx",)
    ),
    "pregnancy-mid-normal--biometry-abdomen": Task(("wall-stomach",)),
    "pregnancy-mid-normal--kidneys": Task(("wall-kidneys", "spinal-centers")),
    "pregnancy-mid-normal--biometry-femur": Task(
        ("bio-normal-femur",), outlines=("bio-normal-femur",), groups=(("bio-normal-femur", 1),)
    ),
    "pregnancy-mid-normal--mid-overview": Task(("bio-calvarium", "spinal-centers")),
    "pregnancy-mid-normal--chest-diaphragm": Task(("thorax-diaphragm",), map_only=True),
    "pregnancy-mid-normal--four-chamber": Task(
        ("left-ventricle", "right-ventricle", "left-atrium", "right-atrium", "spinal-centers"),
        rivals=tuple((a, b) for a in FETAL for b in FETAL if a != b),
    ),
    "pregnancy-mid-normal--3vv": Task(
        ("aortic-outflow", "pulmonary-outflow", "superior-vena-cava"),
        rivals=(("aortic-outflow", "pulmonary-outflow"),),
    ),
    "pregnancy-mid-normal--orbits": Task(("bio-orbits",)),
    "pregnancy-mid-normal--insertion": Task(
        ("wall-native-cord", "bio-fetus"),
        rules=(
            ("wall-native-cord", "bio-fetus", "single-join"),
            ("wall-native-cord", "spinal-centers", "separate"),
        ),
        groups=(("wall-native-cord", 1),),
        context=("bio-fetus",),
    ),
    "pregnancy-mid-normal--long-spine": Task(("spinal-centers",)),
    "pregnancy-mid-normal--right-foot": Task(("bio-right-foot",)),
    "pregnancy-mid-normal--mid-placenta": Task(
        ("wall-placenta", "uterus"), context=("uterus",), map_only=True
    ),
    "pregnancy-mid-normal--mid-cervix": Task(
        ("wall-cervical-canal", "uterus"), groups=(("wall-cervical-canal", 1),), context=("uterus",)
    ),
    "pregnancy-mid-normal--placental-insertion": Task(
        ("wall-native-cord", "wall-placenta"),
        rules=(
            ("wall-native-cord", "bio-fetus", "single-join"),
            ("wall-native-cord", "spinal-centers", "separate"),
        ),
        groups=(("wall-native-cord", 1),),
        context=("wall-placenta",),
        map_only=True,
    ),
    "pregnancy-mid-normal--fluid": Task(("amniotic-cavity",)),
    "pregnancy-late-normal--presentation": Task(("uterus", "fetus"), context=("uterus",)),
    "pregnancy-late-normal--late-placenta": Task(("placenta", "uterus"), context=("uterus",)),
    "pregnancy-late-normal--fluid": Task(("amniotic-cavity",)),
    "pregnancy-late-normal--biometry-head": Task(("calvarium", "falx")),
    "pregnancy-late-normal--biometry-abdomen": Task(("stomach",)),
    "pregnancy-late-normal--biometry-femur": Task(
        ("femur",), outlines=("femur",), groups=(("femur", 1),)
    ),
    "abdomen-liver-baked-vs-live": Task(("liver", "portal-vein")),
    "abdomen-survey--liver-trans": Task(("liver", "portal-vein")),
    "abdomen-survey--abd-gb": Task(("gallbladder-lumen",), groups=(("gallbladder-lumen", 1),)),
    "abdomen-survey--abd-gb-short": Task(
        ("gallbladder-lumen",), groups=(("gallbladder-lumen", 1),)
    ),
    "abdomen-survey--abd-right-kidney": Task(("kidney-right",)),
    "abdomen-survey--abd-right-kidney-trans": Task(("kidney-right",)),
    "abdomen-survey--abd-left-kidney": Task(("kidney-left", "spleen"), context=("spleen",)),
    "abdomen-survey--abd-left-kidney-trans": Task(("kidney-left",), outlines=("kidney-left",)),
    "abdomen-survey--abd-vessels": Task(
        ("aorta", "ivc"),
        rules=(("aorta", "ivc", "separate"),),
        rivals=(("aorta", "ivc"), ("ivc", "aorta")),
    ),
    "abdomen-survey--aorta-long": Task(
        ("aorta",),
        rules=(("aorta", "ivc", "separate"),),
        rivals=(("aorta", "ivc"),),
        groups=(("aorta", 1),),
    ),
    "abdomen-survey--ivc-long": Task(
        ("ivc",),
        rules=(("aorta", "ivc", "separate"),),
        rivals=(("ivc", "aorta"),),
        groups=(("ivc", 1),),
    ),
    "abdomen-survey--abd-pancreas": Task(("pancreas", "portal-vein"), context=("portal-vein",)),
    "abdomen-survey--pancreatic-head": Task(("pancreas",), map_only=True),
    "abdomen-survey--spleen-trans": Task(
        ("spleen", "kidney-left"), context=("kidney-left",), map_only=True
    ),
    "abdomen-gallstones": Task(
        ("calculus-decubitus", "biliary-lumen"),
        rules=(("calculus-decubitus", "biliary-lumen", "inside"),),
        context=("biliary-lumen",),
    ),
    "aaa-negative--mid-aorta": Task(
        ("aorta", "ivc"),
        rules=(("aorta", "ivc", "separate"),),
        rivals=(("aorta", "ivc"), ("ivc", "aorta")),
    ),
    "aaa-positive-sac": Task(
        ("aaa-outer-wall", "aaa-lumen"),
        rules=(("aaa-lumen", "ivc", "separate"),),
        rivals=(("aaa-lumen", "ivc"),),
    ),
    "aaa-positive--sac-long-axis": Task(
        ("aaa-outer-wall", "aaa-lumen"),
        rules=(("aaa-lumen", "ivc", "separate"),),
        rivals=(("aaa-lumen", "ivc"),),
        groups=(("aaa-outer-wall", 1),),
    ),
    "abdomen-biliary-stone--biliary-stone-transverse": Task(
        ("calculus-supine", "biliary-lumen"),
        rules=(("calculus-supine", "biliary-lumen", "inside"),),
        context=("biliary-lumen",),
    ),
    "abdomen-limited-pancreas--abd-pancreas-limited": Task(("pancreas",), shadows=("pancreas",)),
    "abdomen-survey--abd-spleen": Task(("spleen",)),
    "abdomen-renal-obstruction--renal-right-hydro-trans": Task(
        ("right-collecting", "right-kidney"), context=("right-kidney",)
    ),
    "abdomen-renal-obstruction--renal-bladder": Task(
        ("bladder-prevoid",), outlines=("bladder-prevoid",), groups=(("bladder-prevoid", 1),)
    ),
    "abdomen-renal-obstruction--renal-bladder-sagittal": Task(
        ("bladder-prevoid",), outlines=("bladder-prevoid",), groups=(("bladder-prevoid", 1),)
    ),
    "aaa-indeterminate--anterior-distal-attempt": Task(
        ("aorta",),
        rules=(("aorta", "ivc", "separate"),),
        rivals=(("aorta", "ivc"),),
        shadows=("aorta",),
    ),
    "echo-normal-a4c": Task(
        ("lv-lumen", "rv-lumen", "la-lumen", "ra-lumen"),
        rivals=chamber_rivals("lv-lumen", "rv-lumen", "la-lumen", "ra-lumen"),
    ),
    "echo-normal--rv-focused-section": Task(("rv-wall",)),
    "echo-normal--a5c-section": Task(
        ("lv-lumen", "lvot-lumen"),
        rivals=chamber_rivals("lv-lumen", "lvot-lumen"),
        context=("lv-lumen",),
    ),
    "echo-normal--a3c-section": Task(
        ("lv-lumen", "lvot-lumen", "aorta-lumen"),
        rules=(("aorta-lumen", "pulmonary-artery-lumen", "separate"),),
        rivals=chamber_rivals("lv-lumen", "lvot-lumen", "aorta-lumen"),
    ),
    "echo-normal--plax-section": Task(
        ("mitral-sheet-a", "mitral-sheet-b", "aorta-lumen", "aortic-hinge"),
        rules=(("aorta-lumen", "pulmonary-artery-lumen", "separate"),),
        rivals=chamber_rivals("aorta-lumen"),
        alternatives=("mitral-sheet-a", "mitral-sheet-b"),
    ),
    "echo-normal--rv-outflow-section": Task(
        ("rvot-lumen", "pulmonary-artery-lumen"),
        rules=(("aorta-lumen", "pulmonary-artery-lumen", "separate"),),
        rivals=chamber_rivals("rvot-lumen", "pulmonary-artery-lumen"),
    ),
    "echo-normal--psax-av-section": Task(
        ("aortic-cusp-a", "aortic-cusp-b", "aortic-cusp-c"),
        alternatives=("aortic-cusp-a", "aortic-cusp-b", "aortic-cusp-c"),
    ),
    "echo-normal--psax-mv-section": Task(
        ("mitral-sheet-a", "mitral-sheet-b"), alternatives=("mitral-sheet-a", "mitral-sheet-b")
    ),
    "echo-normal--psax-papillary-section": Task(
        ("left-anterior-papillary", "left-posterior-papillary", "lv-lumen"),
        rivals=chamber_rivals("lv-lumen"),
        context=("lv-lumen",),
        alternatives=("left-anterior-papillary", "left-posterior-papillary"),
    ),
    "echo-normal--psax-apical-section": Task(("lv-lumen",), rivals=chamber_rivals("lv-lumen")),
    "echo-normal--subcostal-ivc-section": Task(
        ("ivc-lumen", "ra-lumen"), rivals=chamber_rivals("ra-lumen"), context=("ra-lumen",)
    ),
    "echo-normal--subcostal-aorta-section": Task(
        ("descending-aorta-lumen",), groups=(("descending-aorta-lumen", 1),)
    ),
    "echo-normal--suprasternal-arch-section": Task(
        (
            "aortic-arch-lumen",
            "brachiocephalic-lumen",
            "left-common-carotid-lumen",
            "left-subclavian-lumen",
        ),
        alternatives=(
            "brachiocephalic-lumen",
            "left-common-carotid-lumen",
            "left-subclavian-lumen",
        ),
        minimum=2,
    ),
    "echo-aortic-stenosis--plax-section": Task(
        ("aortic-cusp-a", "aortic-cusp-b", "as-calcific-a"),
        alternatives=("aortic-cusp-a", "aortic-cusp-b"),
    ),
    "echo-aortic-stenosis--psax-av-section": Task(
        ("aortic-cusp-a", "aortic-cusp-b", "aortic-cusp-c", "as-calcific-a"),
        alternatives=("aortic-cusp-a", "aortic-cusp-b", "aortic-cusp-c"),
    ),
    "echo-normal--subcostal-sax-section": Task(
        ("rvot-lumen", "pulmonary-artery-lumen"),
        rules=(("aorta-lumen", "pulmonary-artery-lumen", "separate"),),
        rivals=chamber_rivals("rvot-lumen", "pulmonary-artery-lumen"),
    ),
    "breast-cyst-radial": Task(("target",), outlines=("target",), groups=(("target", 1),)),
    "breast-retroareolar-cyst--breast-cyst-anti": Task(
        ("target",), outlines=("target",), groups=(("target", 1),)
    ),
    "breast-limited--breast-retro-limited": Task(
        ("nipple",), detail=("nipple",), shadows=("nipple",)
    ),
    "breast-limited--breast-retro-limited-repeat": Task(
        ("nipple",), detail=("nipple",), map_only=True, shadows=("nipple",)
    ),
    "breast-supplemental-screening--breast-screen-right-0": Task(
        ("left-extended-gland", "muscle"), map_only=True
    ),
    "breast-supplemental-screening--breast-screen-right-1": Task(
        ("nipple", "left-extended-gland"), detail=("nipple",), context=("left-extended-gland",)
    ),
    "breast-supplemental-screening--breast-screen-right-2": Task(("left-extended-gland", "muscle")),
    "breast-axillary-node--axillary-node-long": Task(
        ("left-abnormal-capsule",),
        rules=(("left-abnormal-hilum", "left-abnormal-capsule", "inside"),),
        outlines=("left-abnormal-capsule",),
        groups=(("left-abnormal-capsule", 1),),
    ),
    "breast-axillary-node--axillary-node-short": Task(
        ("left-abnormal-capsule", "left-abnormal-hilum"),
        rules=(("left-abnormal-hilum", "left-abnormal-capsule", "inside"),),
        outlines=("left-abnormal-capsule",),
        groups=(("left-abnormal-capsule", 1),),
    ),
    "breast-axillary-node--axillary-node-opposite": Task(
        ("left-capsule", "left-hilum"),
        rules=(("left-hilum", "left-capsule", "inside"),),
        outlines=("left-capsule",),
        groups=(("left-capsule", 1),),
    ),
    "carotid-normal--right-transverse": Task(
        ("right-ica", "right-jugular"),
        rules=(("right-ica", "right-jugular", "separate"),),
        rivals=(("right-ica", "right-jugular"),),
    ),
    "carotid-normal--right-cca-gray": Task(
        ("right-cca",),
        rules=(("right-cca", "right-jugular", "separate"),),
        rivals=(("right-cca", "right-jugular"),),
        groups=(("right-cca", 1),),
    ),
    "carotid-normal--right-ica-gray": Task(
        ("right-ica",),
        rules=(("right-ica", "right-jugular", "separate"),),
        rivals=(("right-ica", "right-jugular"),),
        groups=(("right-ica", 1),),
    ),
    "carotid-plaque--right-transverse": Task(
        ("posterior-plaque", "right-ica"),
        rules=(
            ("right-ica", "right-jugular", "separate"),
            ("posterior-plaque", "right-ica", "inside"),
        ),
        rivals=(("right-ica", "right-jugular"),),
    ),
    "carotid-plaque--right-bifurcation-gray": Task(
        ("posterior-plaque", "right-ica"),
        rules=(
            ("right-ica", "right-jugular", "separate"),
            ("posterior-plaque", "right-ica", "inside"),
        ),
        rivals=(("right-ica", "right-jugular"),),
    ),
    "thyroid-normal--thyroid-axial": Task(
        ("thyroid", "trachea"), rivals=(("thyroid", "trachea"),), shadows=("trachea",)
    ),
    "thyroid-normal--thyroid-right-long": Task(("thyroid",), rivals=(("thyroid", "trachea"),)),
    "thyroid-normal--thyroid-left-long": Task(("thyroid",), rivals=(("thyroid", "trachea"),)),
    "thyroid-nodule-trans": Task(
        ("worked-nodule", "thyroid"),
        rules=(("worked-nodule", "thyroid", "inside"),),
        outlines=("worked-nodule",),
        context=("thyroid",),
    ),
    "thyroid-nodule--thyroid-nodule-long": Task(
        ("worked-nodule", "thyroid"),
        rules=(("worked-nodule", "thyroid", "inside"),),
        outlines=("worked-nodule",),
        context=("thyroid",),
    ),
    "thyroid-normal--thyroid-node-central": Task(
        ("thyroid", "trachea"), rivals=(("thyroid", "trachea"),), shadows=("trachea",)
    ),
}
