"""Read the registered full-resolution assembly masters, in maternal RAS mm."""

import json
import struct
from pathlib import Path

from med_assets.artifacts import repo_file, unique_keys, verify_bytes
from med_assets.ultrasound.slicer_topology import validate_closed_slicer_mesh

ROOT = Path(__file__).resolve().parents[2]
TRUNK = "models/pregnancy_mid_ultrasound"
OWNERS = {
    "mid-thigh": ("models/pregnancy_mid_biometry_worked", "thigh-fit-r01"),
    "mid-chest": (TRUNK, "trunk-fit-r01"),
}


def _read(path, claim):
    return verify_bytes(repo_file(ROOT, path).read_bytes(), {**claim, "path": path})


def _revision(owner, revision, exports):
    record = repo_file(ROOT, owner + "/asset.record.json")
    (asset,) = json.loads(record.read_bytes(), object_pairs_hook=unique_keys)["assets"]
    (rev,) = (r for r in asset["revisions"] if r["revisionId"] == revision)
    frame = rev["frame"]
    if (
        frame["convention"] != "packed-mesh-mm"
        or frame["units"] != "mm"
        or frame["axes"] != ["right-handed", "+X right", "+Y anterior", "+Z superior"]
    ):
        raise ValueError(f"Unexpected frame for {revision}")
    for item in rev["exports"]:
        key = f"{asset['assetId']}@{revision}:{item['id']}"
        exports[key] = (owner + "/" + item["localPath"], item)
    recipe = rev["recipeEvidence"]
    data = _read(owner + "/" + recipe["path"], recipe)
    doc = json.loads(data, object_pairs_hook=unique_keys)
    if doc["schemaVersion"] != 1 or doc["case"] != "authored-pregnancy-20-weeks":
        raise ValueError(f"Wrong assignment for {revision}")
    return doc


def _mesh(exports, pin):
    path, claim = exports[pin["export"]]
    if pin["sha"] != claim["sha256"]:
        raise ValueError(f"Different assigned surface for {path}")
    raw = _read(path, claim)
    validate_closed_slicer_mesh(raw, path)
    return raw


def load_scene(group, *, corrected=False):
    """Read the exact comparison inputs or apply the three shared-vertex corrections."""
    exports = {}
    scenes = {k: _revision(*pair, exports) for k, pair in OWNERS.items()}
    scene = scenes[group]
    if scene["group"] != group:
        raise ValueError(f"Wrong assignment for {group}")
    meshes = {name: _mesh(exports, pin) for name, pin in scene["parts"].items()}
    if corrected:
        changes = _revision(TRUNK, "trunk-fit-r02", exports)["parts"]
        if set(changes) != {"bio-fetus", "mitral-plane", "tricuspid-plane"}:
            raise ValueError("Incomplete or unexpected crossing corrections")
        for name, change in changes.items():
            if group == "mid-thigh" and name != "bio-fetus":
                continue
            pin = scene["parts"][name]
            if pin["export"] != change["reference"]:
                raise ValueError(f"Wrong correction input for {name}")
            # Independently reproduce the proposed edit, preserving all faces.
            raw = bytearray(meshes[name])
            if not 0 <= change["vertex"] < struct.unpack_from("<I", raw)[0]:
                raise ValueError(f"Invalid correction vertex for {name}")
            struct.pack_into("<3f", raw, 8 + 12 * change["vertex"], *change["positionMm"])
            fixed = _mesh(exports, change)
            if raw != fixed:
                raise ValueError(f"Correction replay differs for {name}")
            pin.update({k: change[k] for k in ("reference", "export", "sha")})
            meshes[name] = fixed
    scene["parts"].pop("amniotic-cavity")
    return scene, meshes


def fitted_surfaces(*, extended, short_replay=None):
    """Load the extended assembly or check the four regenerated short controls."""
    inputs = json.loads(
        repo_file(ROOT, TRUNK + "/recipes/registered-fits/inputs.json").read_bytes(),
        object_pairs_hook=unique_keys,
    )
    result = {}
    hidden = {"thorax-aortic-outflow", "thorax-pulmonary-outflow", "thorax-superior-vena-cava"}
    if extended != (short_replay is None):
        raise ValueError("Supply rebuilt short controls only for the short comparison")
    # Only these four surfaces move together in the extended fit.
    replaced = {
        "fetal-heart-wall",
        "cardiac-blood-space",
        "thorax-aortic-outflow",
        "thorax-pulmonary-outflow",
    }
    versions = [
        (
            TRUNK,
            "arch-fit-r01",
            hidden
            | {
                "fetal-heart-wall",
                "cardiac-blood-space",
                "thorax-lungs",
                "fetal-airway-lumen",
                "thorax-trachea",
                "thymus",
            },
        ),
        (TRUNK, "pelvis-fit-r01", {"wall-umbilical-arteries", "iliac-wings"}),
        (OWNERS["mid-thigh"][0], "thigh-fit-r02", {"thigh-muscle"}),
    ]
    if extended:
        versions.append((TRUNK, "arch-fit-r02", replaced))
    for owner, revision, roles in versions:
        exports = {}
        doc = _revision(owner, revision, exports)
        controls = replaced if revision == "arch-fit-r01" else set()
        if doc["parts"].keys() != roles or len(exports) != len(roles - controls):
            raise ValueError("Incomplete fit " + revision)
        for method in doc["methods"]:
            _read(method["path"], method)
        for role, pin in doc["parts"].items():
            if pin["draw"] != (role not in hidden):
                raise ValueError("Changed branch visibility")
            if role in inputs:
                if pin["reference"] != inputs[role]["export"]:
                    raise ValueError("Mismatched parent for " + role)
            elif pin.get("authored") is not True:
                raise ValueError("Unassigned new part " + role)
            name = role.removeprefix("thorax-").removeprefix("wall-")
            if pin["export"].split("@")[1] != revision + ":" + name:
                raise ValueError("Mismatched role " + role)
            if role in controls:
                if short_replay is None:
                    continue
                if role not in short_replay:
                    raise ValueError("Missing short control " + role)
                raw = verify_bytes(
                    short_replay[role],
                    {"path": role, "sha256": pin["sha"], "bytes": pin["bytes"]},
                )
                validate_closed_slicer_mesh(raw, role)
            else:
                raw = _mesh(exports, pin)
            if len(raw) != pin["bytes"] or struct.unpack_from("<I", raw, 4)[0] != pin["triangles"]:
                raise ValueError("Unexpected topology for " + role)
            result[role] = raw
    return result
