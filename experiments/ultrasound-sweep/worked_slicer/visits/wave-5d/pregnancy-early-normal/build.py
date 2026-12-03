"""Replay the early normal visit against the exact Wave 5B ordinary acquisition."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np
from delivery import decode_mesh
from med_assets.artifacts import verify_bytes
from worked_slicer.compact import encoded
from worked_slicer.early_adnexa import SOURCES, placement

import reference

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
STUDY = REPO / "experiments/ultrasound-sweep"
OWNERS = {
    "early": "pregnancy_early_ultrasound",
    "early-torso": "pregnancy_first_ultrasound",
    "context": "pregnancy_early_ultrasound_context",
    "worked": "pregnancy_early_normal_worked",
    "canal": "pregnancy_early_limited_ultrasound",
}
VISIT = "pregnancy-early-normal"
MANIFEST = "18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0"
WORKED = "1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1"
MM = 1.5
PROBE_FIELDS = ["contact", "width", "beam"]
PARTS = {
    "torso": ("early-torso", "early-torso-r02", "Maternal exterior", None, "#b88e76", .18),
    "vaginal-canal": ("canal", "r01", "Modeled vaginal canal", None, "#bb8eaa", .23),
    "bladder": ("context", "r02", "Maternal bladder", "fluid", "#68b5c4", .57),
    "uterus": ("early", "r01", "Uterus and cervix", "gland", "#bd778d", .25),
    "gestational-rim": ("early", "maternal-context-r01", "Gestational sac rim", "wall", "#d08a84", .45),
    "gestational-sac": ("early", "r01", "Gestational sac", "fluid", "#61b2c3", .13),
    "amnion": ("early", "r01", "Amnion", "wall", "#bda1eb", .43),
    "yolk-sac": ("early", "r01", "Yolk sac", "wall", "#ead85f", .94),
    "embryo": ("worked", "r01", "Calibrated embryo", "gland", "#edbf91", .72),
    "cardiac-region": ("worked", "r01", "Embryonic cardiac interface", "wall", "#cf758c", .94),
    "left-ovary": ("worked", "r01", "Left ovary", "gland", "#d08a84", .7),
    "left-follicles": ("worked", "r01", "Left ovarian follicles", "fluid", "#61b2c3", .8),
    "right-ovary": ("worked", "r01", "Right ovary", "gland", "#d08a84", .7),
    "right-follicles": ("worked", "r01", "Right ovarian follicles", "fluid", "#61b2c3", .8),
}
GESTATION = ["uterus", "gestational-rim", "gestational-sac", "amnion", "yolk-sac", "embryo"]
REQUIRED = {
    "ta-orientation": ["bladder", "uterus", "gestational-rim", "gestational-sac"],
    "tv-location": GESTATION,
    "tv-crl": ["embryo"],
    "embryonic-mmode": ["embryo", "cardiac-region"],
    "left-adnexa": ["left-ovary", "left-follicles"],
    "right-adnexa": ["right-ovary", "right-follicles"],
    "posterior-pelvis": ["uterus"],
}
ACTIVE = {
    "ta-orientation": ["bladder", *GESTATION],
    "tv-location": GESTATION,
    "tv-crl": GESTATION,
    "embryonic-mmode": [*GESTATION, "cardiac-region"],
    "left-adnexa": ["uterus", "left-ovary", "left-follicles"],
    "right-adnexa": ["uterus", "gestational-rim", "gestational-sac", "right-ovary", "right-follicles"],
    "posterior-pelvis": ["uterus", "vaginal-canal"],
}


def identity(raw):
    return {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def load_part(key):
    owner, version, label, tissue, color, opacity = PARTS[key]
    model = REPO / "models" / OWNERS[owner] / "asset.record.json"
    record = load_recipe_asset(model)
    export_id = {"bladder": "maternal-bladder", **SOURCES}.get(key, key)
    revision, = (row for row in record["revisions"] if row["revisionId"] == version)
    export, = (row for row in revision["exports"] if row["id"] == export_id)
    path = REPO / export["path"]
    raw = verify_bytes(path.read_bytes(), export)
    ref = {
        "asset": record["assetId"],
        "revision": version,
        "export": export_id,
    }
    part = {
        "id": key, "label": label, "ref": ref, "file": key + ".mesh", **identity(raw),
        "displayOnly": tissue is None, "tissue": tissue, "color": color, "opacity": opacity,
        "tint": [int(color[start : start + 2], 16) for start in (1, 3, 5)],
    }
    vertices, triangles = decode_mesh(raw, path)
    transform = placement(key)
    if transform:
        vertices = vertices + np.array(transform["meshToVoxel"])[:3, 3]
        part.update(transform)
    return part, path, (vertices, triangles)


def freeze(manifest, player, worked_receipt):
    raw = manifest.read_bytes()
    if sha256(raw).hexdigest() != MANIFEST:
        raise ValueError("The visit requires the exact Wave 5B release manifest")
    release = json.loads(raw)
    receipt = worked_receipt.read_bytes()
    if sha256(receipt).hexdigest() != WORKED:
        raise ValueError("The canonical Worked receipt differs from Wave 5B")
    cases = STUDY / "cases/pregnancy/cases.json"
    if sha256(cases.read_bytes()).hexdigest() != json.loads(receipt)["inputs"][cases.relative_to(REPO).as_posix()]:
        raise ValueError("The authoritative case file differs from the frozen Worked input")
    folder = "worked/cases/pregnancy/"
    checked = {}
    for route, claim in release["routes"].items():
        if route.startswith(f"/ultrasound-player/{folder}playable") or route.endswith(f"/{VISIT}-sweep.html"):
            path = player / route.removeprefix("/ultrasound-player/")
            checked[route] = identity(verify_bytes(path.read_bytes(), dict(claim, path=route)))
    expected = subprocess.check_output(["node", HERE / "frozen.mjs", player / folder, cases], cwd=REPO)
    return json.loads(expected), checked


def unit(vector):
    return vector / np.linalg.norm(vector)


def exterior_hit(triangles, target, beam):
    # Intersect the anterior-going central ray with the exact packed skin.
    normal = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    denom = np.sum(normal * beam, axis=1)
    axial = np.divide(np.sum(normal * (target - triangles[:, 0]), axis=1), denom,
                      out=np.full(len(normal), -1.0), where=np.abs(denom) > 1e-12)
    ids = np.where(axial > 0)[0]
    for idx in ids[np.argsort(axial[ids])[::-1]]:
        point = target - beam * axial[idx]
        edges = np.roll(triangles[idx], -1, axis=0) - triangles[idx]
        if np.all(np.cross(edges, point - triangles[idx]) @ normal[idx] >= -1e-6):
            return point, float(abs((point - triangles[idx][0]) @ unit(normal[idx])))
    raise ValueError("Transabdominal ray does not encounter the anterior maternal exterior")


def line_hits(triangles, point, direction):
    a = triangles[:, 0]
    first = triangles[:, 1] - a
    second = triangles[:, 2] - a
    cross = np.cross(direction, second)
    det = np.sum(first * cross, axis=1)
    inverse = np.divide(1, det, out=np.zeros_like(det), where=np.abs(det) > 1e-12)
    origin = point - a
    u = np.sum(origin * cross, axis=1) * inverse
    q = np.cross(origin, first)
    v = np.sum(q * direction, axis=1) * inverse
    t = np.sum(second * q, axis=1) * inverse
    intersects = (inverse != 0) & (u >= 0) & (v >= 0) & (u + v <= 1)
    return np.unique(np.round(t[intersects], 7))


def pose_rows(track, surfaces):
    base = track["chapter"]
    depth = track["raster"]["spanY"]
    scan, probe, fits = [], [], []
    for frame, row in enumerate(track["planes"]):
        target, beam, width, normal, ordinary_contact = (np.asarray(row[key], dtype=float) for key in (
            "target", "beam", "width", "normal", "contact",
        ))
        if base.get("vaginal"):
            # The frozen recipe defines a low canal seat. Project its bilateral
            # midline onto the unchanged acquired plane before re-aiming there.
            canal_center = ordinary_contact.copy()
            canal_center[0] = 0
            contact = canal_center - normal * ((canal_center - target) @ normal)
            probe_beam = unit(target - contact)
            probe_width = unit(np.cross(probe_beam, normal))
            fit = {"canalSeatOffsetMm": float(np.linalg.norm(contact - canal_center))}
            if fit["canalSeatOffsetMm"] > 5:
                raise ValueError(f"Endocavitary seat moved outside the modeled canal: {base['id']}/{frame}")
            if base["id"] == "posterior-pelvis":
                # The original posterior seat enters the cervix. Re-seat the
                # transducer on the cranial canal wall along the frozen ray.
                canal = surfaces["vaginal-canal"]
                hits = line_hits(canal, target, beam)
                proximal = hits[hits < 0]
                if not len(proximal):
                    raise ValueError(f"Posterior pelvic ray misses the canal: {frame}")
                contact = target + beam * proximal[-1]
                probe_beam, probe_width = beam, width
                boundary = float(np.min(np.abs(line_hits(canal, contact, probe_beam))))
                if boundary > .01:
                    raise ValueError(f"Posterior probe is off the registered canal: {frame}")
                fit = {"canalSeatSurfaceErrorMm": boundary}
            uterus_hits = line_hits(surfaces["uterus"], contact, probe_beam)
            inside = np.count_nonzero(uterus_hits > 0) % 2 != 0
            fit["insideUterus"] = bool(inside)
            fit["uterusClearanceAlongBeamMm"] = float(np.min(np.abs(uterus_hits))) if len(uterus_hits) else None
            if inside or fit["uterusClearanceAlongBeamMm"] == 0:
                raise ValueError(f"Endocavitary seat intersects the exact uterus: {base['id']}/{frame}")
            kind = "endocavitary"
        else:
            contact, residual = exterior_hit(surfaces["torso"], target, beam)
            probe_beam, probe_width = beam, width
            fit = {"exteriorContactErrorMm": residual}
            kind = "curved"
        field_depth = np.linalg.norm(target - contact) + depth * .5 + 3
        if abs((contact - target) @ normal) > 1e-6 or abs(probe_beam @ normal) > 1e-6:
            raise ValueError("The displayed probe and B-mode frame are not coplanar")
        fit.update({"frame": frame, "ordinaryContactMm": ordinary_contact.tolist(), "registeredContactMm": contact.tolist(),
                    "contactChangeMm": float(np.linalg.norm(contact - ordinary_contact)),
                    "sameSectionErrorMm": float(abs((contact - target) @ normal))})
        fits.append(fit)
        scan.append({"contact": ((target - beam * depth / 2) / MM).tolist(), "beam": beam.tolist(),
                     "width": width.tolist(), "fieldWidthMm": base["span"], "fieldDepthMm": depth})
        probe.append({"contact": (contact / MM).tolist(), "beam": probe_beam.tolist(), "width": probe_width.tolist(),
                      "fieldWidthMm": 2 * track["raster"]["halfAperture"], "fieldDepthMm": field_depth,
                      "sectorHalfAngleDeg": np.degrees(np.arctan(track["raster"]["tangent"])), "probe": kind})
    return scan, probe, fits


def chapter(track, surfaces):
    base = track["chapter"]
    key, saved = base["id"], base["evidenceFrame"]
    scan, probe, fits = pose_rows(track, surfaces)
    pose = scan[saved]
    result = {name: base[name] for name in ("id", "title", "viewImage", "observation", "frames", "evidenceFrame")}
    result.update({"acquisition": "runtime-slicer", "pose": pose, "stepMm": 0,
                   "poseTimeline": {"fields": PROBE_FIELDS, "rows": [[row[name] for name in PROBE_FIELDS] for row in scan]},
                   "probePoses": probe, "parts": ["torso", *ACTIVE[key]], "requiredParts": REQUIRED[key],
                   "marks": [], "exceptions": []})
    if "measurement" in base:
        result["measurement"] = base["measurement"]
    if key == "tv-crl":
        a, b = reference.scan_points([base["measure"][endpoint] for endpoint in ("b", "a")], pose)
        result["marks"] = [{"id": "crl", "label": "CRL", "part": "embryo", "axis": "depth",
                            "atMm": float(a[0]), "lineMm": {"point": a.tolist(), "direction": unit(b - a).tolist()}}]
        result["dating"] = {"mark": "crl", "formula": "early"}
    if key == "embryonic-mmode":
        result["mmode"] = reference.signal_configuration(track, pose)
    return result, fits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("portable_player", type=Path)
    parser.add_argument("output", type=Path, help="Fresh visit bundle directory")
    parser.add_argument("--visit", type=Path, default=HERE / "visit.json")
    parser.add_argument("--worked-receipt", type=Path, default=STUDY / "gallery-worked/receipt.json")
    args = parser.parse_args()
    frozen, sources = freeze(args.manifest, args.portable_player, args.worked_receipt)
    args.output.mkdir(parents=True)
    parts, paths, meshes = {}, {}, {}
    for key in PARTS:
        parts[key], paths[key], meshes[key] = load_part(key)
    surfaces = {key: meshes[key][0][meshes[key][1]] * MM for key in ("torso", "uterus", "vaginal-canal")}
    candidates = [chapter(track, surfaces) for track in frozen["tracks"]]
    chapters = [row for row, _ in candidates]
    cuts = reference.runtime_cuts(chapters, paths, parts, STUDY, REPO, args.output / "cut-request.json")
    accuracy, holds = reference.verify(frozen, candidates, cuts, meshes)
    accuracy.update({"baselineManifest": MANIFEST, "workedReceiptSha256": WORKED, "sourceRoutes": sources})
    evidence = args.output / "accuracy.json"
    evidence.write_text(json.dumps(accuracy, indent=2, allow_nan=False) + "\n")
    active = [item for item in chapters if item["id"] not in holds]
    record = frozen["record"]
    record["workedSlicer"] = {
        "coordinates": {"voxelMm": MM, "rasMmFromVoxel": np.diag([MM, MM, MM, 1]).tolist()},
        "runtimeSource": "authored-seven-week-normal", "mediaRoot": f"wave5d-{VISIT}/",
        "material": {"mode": "authored-background"}, "parts": list(parts.values()), "chapters": active,
    }
    if {"tv-location", "tv-crl", "embryonic-mmode"}.isdisjoint(holds):
        record["workedSlicer"]["reportRequires"] = {
            "chapters": ["tv-location", "tv-crl", "embryonic-mmode"],
            "unavailable": "The impression is unavailable while the required localization, dating or cardiac evidence cannot be verified.",
        }
    proposed = [] if "embryonic-mmode" in holds else [
        {"category": category, "chapters": ["embryonic-mmode"], "evidence": "normal-accuracy",
         "decision": "Proposed for morning lead approval", "scope": scope}
        for category, scope in (
            ("procedural-motion", "Authored depth motion of the registered embryonic cardiac interface at the M-line, frame 38."),
            ("signal-measurement", "Rate from three modeled cycles in 1.25 seconds at the verified embryonic cardiac interface, frame 38."),
        )
    ]
    missing = [dict(part=part, affected=affected, healthy=healthy) for part, affected, healthy in (
        ("embryo", "tv-crl", "posterior-pelvis"), ("cardiac-region", "embryonic-mmode", "tv-crl"),
        ("right-ovary", "right-adnexa", "left-adnexa"),
        ("gestational-sac", "tv-location", "left-adnexa"),
    ) if affected not in holds and healthy not in holds]
    declaration = {
        "version": 2, "owner": "pregnancy", "familyTitle": "Early pregnancy", "standaloneSweep": "pregnancy-early",
        "baselineManifest": MANIFEST, "workedReceiptSha256": WORKED, "record": record,
        "approvedExceptions": {}, "proposedExceptions": proposed, "heldChapters": holds,
        "media": {}, "verification": {"accuracy": "normal-accuracy", "missingMesh": missing},
        "evidence": {"normal-accuracy": {"path": "normal/accuracy.json", "bundle": "batch", **identity(evidence.read_bytes())}},
    }
    raw = encoded(declaration)
    if len(raw) > 250_000 or raw.count(b"\n") > 2_500:
        raise ValueError("The declaration exceeds the compact budget")
    args.visit.write_bytes(raw)
    print(f"{len(active)} registered, {len(holds)} held; {len(raw)} bytes, {raw.count(bytes([10]))} lines")


if __name__ == "__main__":
    main()
