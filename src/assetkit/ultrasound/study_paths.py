"""Repository coordinates and exact membership checks for the ultrasound study."""

STUDY = "experiments/ultrasound-sweep"
CAMPAIGN = "records/campaigns/ultrasound-refinement"


def check_membership(label, expected, actual):
    missing = sorted(set(expected) - set(actual))
    new = sorted(set(actual) - set(expected))
    if missing or new:
        raise ValueError(f"{label}: missing {missing}; new {new}")
