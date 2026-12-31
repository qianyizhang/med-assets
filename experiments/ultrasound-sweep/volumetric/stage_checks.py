"""Verify the active display, underlying native fields and registered head and abdomen cuts."""

import argparse
import json
from copy import deepcopy
from pathlib import Path

import gestation
import mid_pregnancy
import numpy as np
from gestation import materials, vault_interior
from rebuild import SOURCE
from scipy import ndimage
from stage_sources import (
    CORD,
    FIRST,
    LATE,
    MID,
    NEURAL,
    ORBITS,
    assemble,
    collect,
    pose_for,
    recipe,
)

from sites.workbench.validation.bake_regional_volumes import packed, unpack
from sites.workbench.validation.raster import Raster
from sites.workbench.volumetric import RegionalBundle

# Frozen source sections, centered in depth with one millimetre between the 23 planes.
SECTIONS = {
    "pregnancy-mid-normal--biometry-head": (
        -73.70951802771098,
        0.5584054396038711,
        0.8433333333333334,
    ),
    "pregnancy-late-normal--biometry-head": (-87.54432701402496, 0.6632145985910982, 0.75),
    "pregnancy-mid-normal--biometry-abdomen": (
        -88.9087278310962,
        0.6735509684173955,
        0.525000949017908,
    ),
    "pregnancy-late-normal--biometry-abdomen": (
        -129.3904841266271,
        0.9802309403532355,
        0.7281564691734048,
    ),
}


def section_grid(view):
    x, lateral, depth = SECTIONS[view]
    return dict(dims=[265, 301, 23], origin=[x, -20.0, -11.0], spacing=[lateral, depth, 1.0])


# On the mid-pregnancy background, the finer fields are composited separately.
MID_LAYERS = {
    "uterus": (3, -8),
    "amniotic-cavity": (11, -7),
    "wall-placenta": (24, -6),
    "bio-fetus": (23, -5),
    "thorax-lungs": (23, -4),
    "vault-interior": (26, -3),
    "thorax-diaphragm": (13, -2),
    "bio-falx": (28, -1),
    "bio-ventricles": (11, -1),
    "wall-umbilical-vein": (12, 1),
    "bio-normal-cavum": (11, 1),
    "bio-cerebellum": (23, 1),
    "bio-choroid": (13, 1),
    "bio-calvarium": (27, 2),
    "bio-normal-thalami": (29, 0),
    "wall-kidneys": (14, 0),
    **{
        k: (11, 0)
        for k in (
            "bio-orbits",
            "bio-nares",
            "wall-renal-pelves",
            "wall-stomach",
            "wall-fetal-bladder",
            "wall-maternal-bladder",
            "bio-cisterna-magna",
        )
    },
    **{
        k: (9, 0)
        for k in (
            "bio-normal-femur",
            "bio-nasal-bone",
            "bio-spine",
            "bio-right-hand",
            "bio-right-foot",
        )
    },
    **{
        k: (13, 0)
        for k in (
            "bio-upper-lip",
            "wall-umbilical-arteries",
            CORD,
            "bio-right-forearm",
            "wall-cervical-canal",
            "thorax-trachea",
        )
    },
    **{
        "thorax-" + k: (12, 0)
        for k in (
            "right-atrium",
            "left-atrium",
            "right-ventricle",
            "left-ventricle",
            "aortic-outflow",
            "pulmonary-outflow",
            "superior-vena-cava",
        )
    },
}


def sample(c, parts, field, pose=None):
    def project(v):
        if pose is None:
            return v
        w, b = pose["width"], pose["beam"]
        return (v - pose["contact"]) @ np.array([w, b, np.cross(w, b)]).T

    def mask(name):
        v, f = parts[name]
        return c.mask(
            project(v), f, np.array(field["origin"]), np.array(field["spacing"]), field["dims"]
        )

    return mask


def dimensions(mask, spacing):
    section = mask[len(mask) // 2]
    if not np.any(section):
        raise ValueError("Empty registered central section")
    return (np.ptp(np.argwhere(section), axis=0)[::-1] * spacing[:2]).round(3).tolist()


def head(region, c, parts, p, old, poses):
    age = region["id"]
    skull, body = ("bio-calvarium", "bio-fetus") if age == MID else ("calvarium", "fetus")
    landmarks = (*NEURAL, ORBITS) if age == MID else ("falx", "cavum", "thalami")
    spec = section_grid(p["id"])
    result = {}
    for label, field, pose in [
        ("volume", region, None),
        ("source23", spec, poses[0]),
        ("seated23", spec, poses[1]),
    ]:
        mask = sample(c, parts, field, pose)
        fetus = mask(body)
        vault = mask(skull)
        brain = vault_interior(vault, fetus)
        outside = (brain | vault) & ~fetus
        overlap = 0
        counts = {}
        for name in landmarks:
            a = mask(name)
            outside |= a & ~fetus
            overlap += int((a & vault).sum())
            counts[name] = int(a.sum())
        if outside.any() or overlap or not brain.any() or not all(counts.values()):
            raise ValueError(
                f"Invalid {age} {label} head: outside={outside.sum()}, vault overlap={overlap}, {counts}"
            )
        row = dict(
            outside=int(outside.sum()), skullOverlap=overlap, brain=int(brain.sum()), counts=counts
        )
        if pose:
            row["bySection"] = outside.sum(axis=(1, 2)).tolist()
            row["spanMm"] = dimensions(vault, field["spacing"])
            if label == "source23":
                name = "bio-normal-head" if age == MID else "head"
                original = sample(c, {name: old[name][1:]}, field, pose)(name)
                row["priorSpanMm"] = dimensions(original, field["spacing"])
        result[label] = row
    result["spanChangeMm"] = (
        (np.array(result["seated23"]["spanMm"]) - result["source23"]["priorSpanMm"])
        .round(3)
        .tolist()
    )
    return result


def trunk(mask, parts, source, fetus, cord, vein):
    """Separate contacts native to the schematic thorax from new assembly collisions."""
    cavity, placenta = mask("amniotic-cavity"), mask("wall-placenta")
    spine = mask("bio-spine")
    join = cord & fetus
    if (
        (fetus & (~cavity | placenta)).any()
        or (spine & ~fetus).any()
        or not (cord & placenta).any()
        or not (join & vein).any()
        or ndimage.label(join, np.ones((3, 3, 3)))[1] != 1
    ):
        raise ValueError("Mid-stage boundary or cord attachment changed")
    tissue = {}
    for name, (_, vertices, faces) in source.items():
        if not name.startswith("thorax-") or name in ("thorax-fetus", "thorax-spine"):
            continue
        if not all(
            np.array_equal(a, b) for a, b in zip(parts[name], (vertices, faces), strict=True)
        ):
            raise ValueError(f"Changed native thorax mesh: {name}")
        occupied = mask(name)
        if not occupied.any() or (occupied & (~fetus | cord | spine)).any():
            raise ValueError(f"Mid-stage collision or lost landmark: {name}")
        tissue[name.removeprefix("thorax-")] = occupied
    pairs = {}
    for i, name in enumerate(tissue):
        for other in list(tissue)[i + 1 :]:
            count = int(np.count_nonzero(tissue[name] & tissue[other]))
            if count:
                pairs[" / ".join(sorted((name, other)))] = count
    for a, b in [
        ("left-ventricle", "aortic-outflow"),
        ("right-ventricle", "pulmonary-outflow"),
        ("aortic-outflow", "pulmonary-outflow"),
    ]:
        join_count = ndimage.label(tissue[a] & tissue[b], np.ones((3, 3, 3)))[1]
        if join_count != 1:
            raise ValueError(f"Expected one sampled join between {a} and {b}")
    return dict(
        nativeOverlaps=pairs,
        thoraxMeshes=len(tissue),
        fetalAttachment=int(join.sum()),
        placentalAttachment=int((cord & placenta).sum()),
    )


def checked_display(candidate, issued, region, normal, raster, groups):
    age = region["id"]
    [control] = [v for v in region["variants"] if v["id"] == "issued-control"]
    source = issued.regions[age]
    if control["displayMeshes"] != source["displayMeshes"]:
        raise ValueError("Changed issued display")
    for item in control["displayMeshes"]:
        if candidate.read(item["path"]) != issued.read(item["path"]):
            raise ValueError("Changed issued mesh")
    for ext in (".json", ".bin"):
        if candidate.read(control["volumeStem"] + ext) != issued.read(source["volumeStem"] + ext):
            raise ValueError("Changed issued field")
    ref = deepcopy(source)
    build = mid_pregnancy.rebuild if age == MID else gestation.rebuild
    updates = build(issued, ref, raster)
    if age == MID:
        from cardiac_candidate import PINS, revise_region

        if candidate.digest == PINS["bundle"]:
            updated = revise_region(ref, updates.__getitem__)
            active = {item["path"] for item in ref["displayMeshes"]}
            updates = {
                n: raw for n, raw in updates.items() if not n.endswith(".mesh") or n in active
            }
            updates.update(updated)
    if ref["displayMeshes"] != region["displayMeshes"] or ref.get("details") != region.get(
        "details"
    ):
        raise ValueError(f"Display or detail registration changed: {age}")
    for name, raw in updates.items():
        if candidate.read(name) != raw:
            raise ValueError(f"Different rebuilt payload: {name}")
    if age == MID:
        if region["volumeStem"] != control["volumeStem"]:
            raise ValueError("Changed mid-pregnancy base field")
        return control["displayMeshes"]
    role = "spinal-echoes" if age == FIRST else "maternal-bladder"
    [mesh] = [item for item in ref["displayMeshes"] if item["role"] == role]
    normal[role] = (normal[role][0], *unpack(updates[mesh["path"]], role))
    if age == FIRST:
        groups["retained-before"][role] = normal[role]
    return region["displayMeshes"]


def inspect(candidate, issued, inputs):
    if issued.digest != SOURCE or candidate.manifest.get("fidelity") != 3:
        raise ValueError("Expected the issued background and a fidelity 3 study")
    rows = recipe(inputs)
    manifest = candidate.manifest
    result = {}
    c = Raster()
    for age in (MID, LATE, FIRST):
        region = candidate.regions[age]
        presets = [p for p in manifest["presets"] if p["regionId"] == age]
        disease = {MID: "omphalocele", LATE: None, FIRST: "abnormal-nt"}[age]
        expected = {"issued-control"}
        if disease:
            expected.add(disease)
        if {v["id"] for v in region["variants"]} != expected or any(
            p.get("variantId") != (disease if "-abnormal--" in p["id"] else None) for p in presets
        ):
            raise ValueError(f"Unqualified routing in {age}")
        groups = collect(inputs, rows[age])
        normal = assemble(age, groups)
        display = checked_display(candidate, issued, region, normal, c, groups)
        native = {m["role"]: candidate.read(m["path"]) for m in display}
        if native != {k: packed(*item[1:]) for k, item in normal.items()}:
            raise ValueError(f"Unregistered {age} geometry")
        parts = {k: unpack(raw, k) for k, raw in native.items()}
        labels = np.frombuffer(candidate.read(region["volumeStem"] + ".bin"), "u1").reshape(
            *region["dims"][::-1], 4
        )[..., 3]
        rebuilt = materials(native, region, c, MID_LAYERS if age == MID else gestation.LAYERS)
        if not np.array_equal(labels, rebuilt):
            raise ValueError(f"Acoustic labels differ from registered {age} anatomy")
        del rebuilt
        mask = sample(c, parts, region)
        counts: dict[str, list[int]] = {}
        row = dict(views=len(presets), parts=len(parts), materialCounts=counts)
        result[age] = row
        if age != FIRST:
            p = next(p for p in presets if p["id"].endswith("--biometry-head"))
            original = pose_for(next(x for x in rows[age] if x["id"] == p["id"]))
            old = groups["biometry-head"] if age == MID else groups[None]
            row["head"] = head(region, c, parts, p, old, (original, p["pose"]))
            prefix = "wall-" if age == MID else ""
            fetus = mask("bio-fetus" if age == MID else "fetus")
            cord = mask(CORD if age == MID else "cord")
            vein = mask(prefix + "umbilical-vein")
            stomach = mask(prefix + "stomach")
            row["stomachOutside"] = int((stomach & ~fetus).sum())
            row["veinOutsideFetus"] = int((vein & ~fetus).sum())
            row["veinOutsideFetusAndCord"] = int((vein & ~(fetus | cord)).sum())
            abdominal_view = age + "-normal--biometry-abdomen"
            section = section_grid(abdominal_view)
            cut = sample(
                c,
                parts,
                section,
                pose_for(next(x for x in rows[age] if x["id"] == abdominal_view)),
            )
            body23 = cut("bio-fetus" if age == MID else "fetus")
            cord23 = cut(CORD if age == MID else "cord")
            vein23 = cut(prefix + "umbilical-vein")
            row["veinOutsideBodyByPlane"] = (vein23 & ~body23).sum(axis=(1, 2)).tolist()
            row["stomachOutsideByPlane"] = (
                (cut(prefix + "stomach") & ~body23).sum(axis=(1, 2)).tolist()
            )
            if (
                len(body23) != 23
                or row["stomachOutside"]
                or row["veinOutsideFetusAndCord"]
                or any(row["stomachOutsideByPlane"])
                or (vein23 & ~(body23 | cord23)).any()
                or not (vein23 & cord23).any()
            ):
                raise ValueError(f"Abdominal registration failed: {age}")
            landmarks = {
                prefix + "stomach": 11,
                prefix + "umbilical-vein": 12,
                "bio-calvarium" if age == MID else "calvarium": 27,
            }
            if age == MID:
                row["trunk"] = trunk(mask, parts, groups["fetal-thorax"], fetus, cord, vein)
                row["spineCordOverlap"] = int((mask("bio-spine") & cord).sum())
                row["cordOutsideCavityAndPlacenta"] = int(
                    (cord & ~(mask("amniotic-cavity") | mask("wall-placenta"))).sum()
                )
                if row["spineCordOverlap"] or row["cordOutsideCavityAndPlacenta"]:
                    raise ValueError("Mid fetal cord pose failed")
                landmarks.update(
                    {
                        n: 12
                        for n in parts
                        if n.startswith("thorax-")
                        and n.endswith(("atrium", "ventricle", "outflow", "cava"))
                    }
                )
                landmarks.update(
                    {
                        "bio-spine": 9,
                        "bio-orbits": 11,
                        "bio-cerebellum": 23,
                        "bio-falx": 28,
                        "bio-normal-thalami": 29,
                        "bio-ventricles": 11,
                        "bio-choroid": 13,
                        "bio-cisterna-magna": 11,
                        "thorax-diaphragm": 13,
                        "wall-cervical-canal": 13,
                    }
                )
        else:
            shell = mask("calvarium")
            if (shell & (~mask("fetus") | mask("nt-fluid") | mask("posterior-skin"))).any():
                raise ValueError("Normal first-trimester vault crosses nuchal tissue or skin")
            retained = groups["retained-before"]
            ref = materials(
                {k: packed(*p[1:]) for k, p in retained.items()},
                region,
                c,
                {k: (gestation.LAYERS[k][0], 0) for k in retained if k != "torso"},
            )
            protected = np.isin(ref, [9, 11, 13])
            row["protectedFirst"] = int(protected.sum())
            if not np.array_equal(labels[protected], ref[protected]):
                raise ValueError("Normal spinal or nuchal tissue overwritten")
            landmarks = {
                "spinal-echoes": 9,
                "nt-fluid": 11,
                "amnion-window": 13,
                "posterior-skin": 13,
            }
        for name, material in landmarks.items():
            occupied = mask(name)
            total = int(occupied.sum())
            matching = int(np.sum(labels[occupied] == material))
            counts[name] = [matching, total]
            if not matching:
                raise ValueError(f"Lost {name} in {age}")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("inputs", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            inspect(RegionalBundle(args.study), RegionalBundle(args.bundle), args.inputs),
            indent=2,
            allow_nan=False,
        )
    )
