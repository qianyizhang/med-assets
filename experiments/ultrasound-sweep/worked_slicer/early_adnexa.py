"""Governed mesh reuse for the matching early-pregnancy adnexal fields."""

SOURCES = {"right-ovary": "left-ovary", "right-follicles": "left-follicles"}


def placement(part_id):
    if part_id not in SOURCES:
        return {}
    # The independently authored field centres are at ±39 mm in a
    # right-handed frame with 1.5 mm per scene unit.
    return {"meshToVoxel": [[1, 0, 0, 52], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]}
