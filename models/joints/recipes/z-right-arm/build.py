"""Build five right-arm selections from the same evaluated bones."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools"))
import z_limb
from z_limb import BONE, CAPSULE, LABRUM, LIGAMENT, Finish, Study
from z_nerve import WRIST

HUMERUS, RADIUS, ULNA, SCAPULA = "Humerus.r", "Radius.r", "Ulna.r", "Scapula.r"
NERVE = "Ulnar nerve.r"
STUDIES = (
    Study(
        "elbow_z_native.glb",
        "Right elbow ligaments and capsule",
        (
            ("Annular ligament of radius.r", LIGAMENT),
            ("Articular capsule of elbow joint.r", CAPSULE),
            ("Quadrate ligament.r", LIGAMENT),
            ("Radial collateral ligament.r", LIGAMENT),
            ("Ulnar collateral ligament.r", LIGAMENT),
            (HUMERUS, BONE),
            (ULNA, BONE),
            (RADIUS, BONE),
        ),
        "elbow",
    ),
    Study(
        "shoulder_z_native.glb",
        "Right shoulder ligaments and labrum",
        (
            ("Articular capsule of glenohumeral joint.r", CAPSULE),
            ("Coracohumeral ligament.r", LIGAMENT),
            ("Glenoid labrum.r", LABRUM),
            ("Inferior glenohumeral ligament.r", LIGAMENT),
            ("Middle glenohumeral ligament.r", LIGAMENT),
            ("Superior glenohumeral ligament.r", LIGAMENT),
            ("Transverse humeral ligament.r", LIGAMENT),
            (HUMERUS, BONE),
            (SCAPULA, BONE),
            ("Clavicle.r", BONE),
        ),
        "shoulder",
    ),
    Study(
        "right-rotator-cuff.glb",
        "Right cuff muscle surface localization; no attachments, tendon continuity, action or clinical validation",
        tuple(
            (name, Finish(f"{name} illustrative", rgb, 0.8))
            for name, rgb in (
                (HUMERUS, (0.70, 0.67, 0.57)),
                (SCAPULA, (0.70, 0.67, 0.57)),
                ("Supraspinatus muscle.r", (0.72, 0.40, 0.12)),
                ("Infraspinatus muscle.r", (0.53, 0.11, 0.085)),
                ("Teres minor muscle.r", (0.32, 0.13, 0.39)),
                ("Subscapularis muscle.r", (0.09, 0.38, 0.36)),
            )
        ),
    ),
    Study(
        "right-ulnar-elbow.glb",
        "Right ulnar nerve relative to the humerus, ulna and radius; "
        "static pose, illustrative colors and exposed source endpoints",
        (
            (NERVE, Finish("Ulnar nerve — illustrative ochre", (0.22, 0.075, 0.008), 0.8)),
            *(
                (name, Finish(f"{name} — illustrative slate", (0.075, 0.09, 0.105), 0.8))
                for name in (HUMERUS, ULNA, RADIUS)
            ),
        ),
    ),
    z_limb.Selection("right-median-wrist.glb", WRIST.names, WRIST.export),
)


if __name__ == "__main__":
    z_limb.main(STUDIES)
