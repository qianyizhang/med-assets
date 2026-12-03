"""Replay and qualify the first-trimester abnormal Wave 5D visit."""

import argparse
import importlib.util
import json
import math
import re
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np
import pregnancy_anatomy as authored
from fit_abdomen import outer_contact_offsets
from scipy.interpolate import PchipInterpolator
from skimage.measure import find_contours
from trimesh import Trimesh
from trimesh.intersections import mesh_plane
from verify_mesh_slicer import contour_error, sampled_segments
from worked_slicer.compact import encoded, load_visit
from worked_slicer.pregnancy_runtime import check_chapters
from worked_slicer.schema import visit_data

from assetkit.recipe_inputs import load_recipe_asset
from assetkit.registry import AssetRegistry

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[3]
REPO = STUDY.parents[1]
OWNER = STUDY / "cases/pregnancy"
FIRST = "models/pregnancy_first_ultrasound/asset.record.json"
NT = "models/nuchal_translucency_ultrasound/asset.record.json"
LIMITED = "models/pregnancy_first_limited_ultrasound/asset.record.json"
OS = [0, 1.0, -36.36]
CANAL_END = [0, -14, -53]
FIT = "models/pregnancy_first_abnormal_ultrasound/asset.record.json"
specification = importlib.util.spec_from_file_location(
    "first_abnormal_fit", (REPO / FIT).with_name("rebuild.py")
)
fitted = importlib.util.module_from_spec(specification)
specification.loader.exec_module(fitted)

UNIT_MM = 1.5
SCALE = 62 / 63
CASE = "pregnancy-first-abnormal"
BASE = "18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0"
RECEIPT = "1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1"
PREFIX = "/ultrasound-player/"
TOUR = f"worked/tours/pregnancy-first/{CASE}"
LIMIT = 0.5
PITCH = 0.08

CONTEXT = {
    "torso": (FIRST, "r03", "torso"),
    "uterus": (FIRST, "r01", "uterus"),
    "placenta": (FIRST, "r01", "placenta"),
    "amniotic-fluid": (FIRST, "r01", "amniotic-fluid"),
    "maternal-bladder": (FIRST, "maternal-context-r01", "maternal-bladder"),
    "cord": (FIRST, "r02", "umbilical-cord"),
    "amnion": (NT, "r01", "amnion-window"),
    "cervical-canal": (LIMITED, "r01", "cervical-canal"),
}
STYLE = {
    "torso": ("Maternal exterior", None, [187, 141, 118], 0.26),
    "uterus": ("Uterine wall and cervix", "muscle", [189, 125, 139], 0.37),
    "placenta": ("Posterior placenta", "liver", [231, 158, 115], 0.62),
    "amniotic-fluid": ("Amniotic fluid", "fluid", [138, 187, 227], 0.13),
    "maternal-bladder": ("Maternal bladder", "fluid", [103, 156, 203], 0.53),
    "fetus": ("Fetal surface", "gland", [227, 166, 161], 0.62),
    "cord": ("Umbilical cord", "wall", [182, 149, 212], 0.82),
    "calvarium": ("Calvarium", "bone", [239, 223, 189], 0.83),
    "falx": ("Falx", "bone", [220, 204, 172], 0.86),
    "choroid-plexus": ("Choroid plexuses", "nodule", [234, 183, 143], 0.89),
    "nasal-bone": ("Nasal bone", "bone", [240, 225, 173], 0.90),
    "fetal-bladder": ("Fetal bladder", "fluid", [119, 185, 220], 0.78),
    "spinal-echoes": ("Spinal echoes", "bone", [219, 222, 235], 0.91),
    "stomach": ("Fetal stomach", "fluid", [129, 199, 216], 0.81),
    "heart-interface": ("Modeled cardiac interface", "wall", [239, 139, 122], 0.82),
    "nuchal-fluid": ("Nuchal translucency", "fluid", [106, 181, 223], 0.82),
    "posterior-skin": ("Posterior fetal skin", "wall", [242, 179, 145], 0.88),
    "amnion": ("Separate amnion", "wall", [137, 211, 174], 0.66),
    "cervical-canal": ("Cervical canal and internal os", "wall", [227, 189, 155], 0.78),
    "right-arm": ("Right arm", "wall", [231, 171, 112], 0.83),
    "left-arm": ("Left arm", "wall", [231, 171, 112], 0.83),
    "right-leg": ("Right leg", "wall", [231, 171, 112], 0.83),
    "left-leg": ("Left leg", "wall", [231, 171, 112], 0.83),
}
COMMON = ("torso", "uterus", "amniotic-fluid", "placenta", "fetus")
LAYOUT = {
    "plurality": (*COMMON, "maternal-bladder"),
    "crl": (*COMMON, "nasal-bone"),
    "nt": (*COMMON, "nuchal-fluid", "posterior-skin", "amnion"),
    "first-mmode": (*COMMON, "heart-interface"),
    "axial-head": (*COMMON, "calvarium", "falx", "choroid-plexus"),
    "first-abdomen": (*COMMON, "stomach"),
    "first-bladder": (*COMMON, "fetal-bladder"),
    "first-cord": (*COMMON, "cord"),
    "first-profile": (*COMMON, "nasal-bone", "calvarium"),
    "first-spine": (*COMMON, "spinal-echoes"),
    "limb-0": (*COMMON, "right-arm"),
    "limb-1": (*COMMON, "left-arm"),
    "limb-2": (*COMMON, "right-leg"),
    "limb-3": (*COMMON, "left-leg"),
    "first-placenta": (*COMMON, "cervical-canal"),
}
REQUIRED = {
    "plurality": ("fetus", "amniotic-fluid"),
    "crl": ("fetus",),
    "nt": ("fetus", "nuchal-fluid", "posterior-skin", "amnion"),
    "first-mmode": ("fetus", "heart-interface"),
    "axial-head": ("calvarium", "falx", "choroid-plexus"),
    "first-abdomen": ("fetus", "stomach"),
    "first-bladder": ("fetus", "fetal-bladder"),
    "first-cord": ("fetus", "cord"),
    "first-profile": ("fetus", "nasal-bone", "calvarium"),
    "first-spine": ("fetus", "spinal-echoes"),
    "limb-0": ("fetus", "right-arm"),
    "limb-1": ("fetus", "left-arm"),
    "limb-2": ("fetus", "right-leg"),
    "limb-3": ("fetus", "left-leg"),
    "first-placenta": ("placenta", "uterus", "cervical-canal"),
}


def read(path):
    return json.loads(path.read_bytes())


def identity(raw):
    return {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def replay_inputs(args, output):
    manifest = args.manifest.read_bytes()
    if identity(manifest)["sha256"] != BASE:
        raise ValueError("Expected the Wave 5B seal")
    routes = json.loads(manifest)["routes"]
    watched = [TOUR + ".html", TOUR + "-sweep.html", "worked/tours/case-sweep.js"]
    watched.extend(
        sorted(
            key.removeprefix(PREFIX)
            for key in routes
            if key.startswith(PREFIX + "worked/cases/pregnancy/playable")
        )
    )
    pins = {}
    for path in watched:
        observed = identity((args.portable_player / path).read_bytes())
        if any(routes[PREFIX + path][key] != value for key, value in observed.items()):
            raise ValueError(f"Frozen route changed: {path}")
        pins[path] = observed
    ordinary = output / "ordinary"
    subprocess.run(
        [
            args.node,
            str(HERE / "frozen.mjs"),
            str(args.portable_player),
            str(OWNER / "cases.json"),
            str(ordinary),
        ],
        check=True,
    )
    data = read(ordinary / "frozen.json")
    page = (args.portable_player / (TOUR + "-sweep.html")).read_text()
    match = re.search(r'<script id="record" type="application/json">(.*?)</script>', page)
    if not match or json.loads(match.group(1)) != data["record"]:
        raise ValueError("Worked record differs from its frozen identity")
    tour = (args.portable_player / (TOUR + ".html")).read_text()
    saved = list(dict.fromkeys(re.findall(r'\?chapter=([a-z0-9-]+)&amp;frame=(\d+)#exam"', tour)))
    chapters = [entry["chapter"] for entry in data["frozen"]]
    actual = [(c["id"], str(c["evidenceFrame"])) for c in chapters]
    if actual != saved or tuple(c["id"] for c in chapters) != tuple(LAYOUT):
        raise ValueError("Exact saved chapter order differs")
    if data["landmarks"]["shape"] != {"crl": 62, "nt": 4.5}:
        raise ValueError("Frozen case calibration changed")
    return data, pins


def part(key):
    transform = None
    if key in {"heart-interface", "stomach"}:
        row, transform, points, faces = fitted.placements(load_recipe_asset(REPO / FIT))[key]
        ref = dict(row["ref"], record=row["record"])
    else:
        path, revision, export = CONTEXT.get(key, (FIT, "r01", key))
        owner = load_recipe_asset(REPO / path)
        row = next(
            e
            for r in owner["revisions"]
            if r["revisionId"] == revision
            for e in r["exports"]
            if e["id"] == export
        )
        ref = dict(asset=owner["assetId"], record=path, revision=revision, export=export)
    raw = (REPO / row["path"]).read_bytes()
    pin = identity(raw)
    if any(pin[k] != row[k] for k in pin):
        raise ValueError(f"Exact governed part changed: {key}")
    label, tissue, color, opacity = STYLE[key]
    spec = dict(
        id=key,
        label=label,
        ref=ref,
        file=key + ".mesh",
        **pin,
        displayOnly=tissue is None,
        tissue=tissue,
        color="#" + "".join(f"{value:02x}" for value in color),
        opacity=opacity,
    )
    if tissue:
        spec["tint"] = color
    if transform is not None:
        spec["meshToVoxel"] = transform
        return spec, Trimesh(points, faces, process=False)
    return spec, fitted.mesh(raw)


def project(pose, points):
    origin = np.asarray(pose["contact"]) * UNIT_MM
    return np.einsum("...j,ij->...i", np.asarray(points) - origin, [pose["width"], pose["beam"]])


def segments(body, pose):
    width, beam = [np.asarray(pose[key]) for key in ("width", "beam")]
    origin = np.asarray(pose["contact"]) * UNIT_MM
    cut = mesh_plane(body, np.cross(width, beam), origin)
    return project(pose, cut)


def hits(edges, point, direction):
    local = np.asarray(edges) - point
    normal = [-direction[1], direction[0]]
    signed = np.einsum("...i,i->...", local, normal)
    choose = (signed[:, 0] > 0) != (signed[:, 1] > 0)
    a, b = local[choose].transpose(1, 0, 2)
    sa, sb = signed[choose].T
    crossing = a + (b - a) * (sa / (sa - sb))[:, None]
    return np.sort(np.einsum("ij,j->i", crossing, direction))


def posed_chapter(row, models):
    chapter, raster, frames = [row[key] for key in ("chapter", "raster", "frames")]
    width, depth = raster["spanX"], raster["spanY"]
    key = chapter["id"]
    contacts = np.asarray([frame["contact"] for frame in frames])
    beams = np.asarray([frame["beam"] for frame in frames])
    axes = [frame["width"] for frame in frames]
    torso = models["torso"]
    offsets = outer_contact_offsets(
        torso.vertices / UNIT_MM, torso.faces, contacts / UNIT_MM, beams
    )
    physical = contacts + beams * offsets[:, None]
    targets = np.asarray([frame["target"] for frame in frames])
    crop = targets - beams * depth / 2
    probe_depth = max(np.einsum("ij,ij->i", targets - physical, beams)) + depth / 2
    vector_fields = ["contact", "width", "beam"]
    rows = [
        [p.tolist(), w, b.tolist()] for p, w, b in zip(crop / UNIT_MM, axes, beams, strict=True)
    ]
    probe_rows = [
        [p.tolist(), w, b.tolist()] for p, w, b in zip(physical / UNIT_MM, axes, beams, strict=True)
    ]
    saved = chapter["evidenceFrame"]
    pose = dict(zip(vector_fields, rows[saved], strict=True)) | {
        "fieldWidthMm": width,
        "fieldDepthMm": depth,
    }
    probe = dict(zip(vector_fields, probe_rows[saved], strict=True)) | {
        "probe": "curved",
        "fieldWidthMm": 2 * raster["halfAperture"],
        "fieldDepthMm": float(probe_depth),
        "sectorHalfAngleDeg": math.degrees(math.atan(raster["tangent"])),
    }
    description = dict(
        id=key,
        title=chapter["title"],
        viewImage=chapter["viewImage"],
        observation=chapter["observation"],
        acquisition="runtime-slicer",
        frames=len(frames),
        evidenceFrame=saved,
        stepMm=0,
        pose=pose,
        poseTimeline={"fields": vector_fields, "rows": rows},
        probeTimeline={"base": probe, "fields": vector_fields, "rows": probe_rows},
        parts=list(LAYOUT[key]),
        requiredParts=list(REQUIRED[key]),
        marks=[],
        exceptions=[],
    )
    if key.startswith("limb-"):
        name = fitted.LIMBS[int(key[-1])].replace("-", " ")
        joint = "elbow" if name.endswith("arm") else "knee"
        distal = "wrist and hand" if name.endswith("arm") else "ankle and foot"
        observation = (
            f"Follow the {name} from its proximal segment through the {joint} toward the {distal}."
        )
        description.update(observation=observation, measurement=observation)
    if measure := chapter.get("measure"):
        pacer = "fetus" if key == "crl" else "nuchal-fluid"
        a, b = project(pose, [measure["a"], measure["b"]])
        direction = (b - a) / np.linalg.norm(b - a)
        point = (a + b) / 2
        description["marks"] = [
            dict(
                id=key,
                label=key.upper(),
                part=pacer,
                axis="width" if key == "crl" else "depth",
                atMm=float(point[1 if key == "crl" else 0]),
                outer=(key == "crl"),
                lineMm={"point": point.tolist(), "direction": direction.tolist()},
            )
        ]
        description["measurement"] = (
            "CRL 62.0 mm · 88 days (12 wk 4 d)" if key == "crl" else "NT 4.5 mm"
        )
        if key == "crl":
            description["dating"] = {"mark": "crl", "formula": "bmus"}
        else:
            description["observation"] = (
                "Follow the posterior fetal skin along the subcutaneous fluid and distinguish the separate amnion before placing the inner-border calipers."
            )
            description["nuchal"] = {
                "mark": "nt",
                "skin": "posterior-skin",
                "amnion": "amnion",
                "minimumGapMm": 0.4,
                "expectedGapMm": 3.09558,
            }
    if signal := chapter.get("signal"):
        interface = hits(segments(models["heart-interface"], pose), [0, 0], [0, 1])[0]
        description["mmode"] = dict(
            part="heart-interface",
            lateralMm=0,
            depthMm=float(interface),
            cycles=signal["cycles"],
            seconds=signal["seconds"],
            amplitudeMm=4.4,
            motionScaleMm=8.8,
        )
        description["measurement"] = "150 bpm · 3 cycles in 1.20 s"
    return description, offsets


def authored_field(key, xyz, inverse_fit):
    x, y, z = xyz
    if key == "fetus":
        return authored.fetus((x, y, inverse_fit(z) / SCALE))
    if key in fitted.LIMBS:
        return fitted.limb_field(fitted.LIMBS.index(key), (x, y, inverse_fit(z) / SCALE))
    if key in fitted.FETAL_SURFACES:
        return authored.FIELDS[key.replace("-", "_")][0]((x, y, inverse_fit(z) / SCALE))
    if key in ("nuchal-fluid", "posterior-skin"):
        return fitted.nuchal_fields(xyz)[key]
    if key == "cervical-canal":
        return authored.tapered_segment(xyz, OS, CANAL_END, 1.05, 1.35)
    if key == "stomach":
        return authored.ellipsoid(xyz, fitted.STOMACH, fitted.STOMACH_RADII)
    if key == "heart-interface":
        return authored.ellipsoid(xyz, fitted.saved_heart_center(), fitted.CARDIAC_RADII)
    return authored.FIELDS[{"cord": "umbilical_cord"}.get(key, key.replace("-", "_"))][0](xyz)


def reference_contour(key, pose, inverse_fit):
    x = np.arange(-pose["fieldWidthMm"] / 2 - PITCH, pose["fieldWidthMm"] / 2 + PITCH, PITCH)
    y = np.arange(-PITCH, pose["fieldDepthMm"] + PITCH, PITCH)
    xyz = (
        np.asarray(pose["contact"])[:, None, None] * UNIT_MM
        + np.asarray(pose["width"])[:, None, None] * x[None, None, :]
        + np.asarray(pose["beam"])[:, None, None] * y[None, :, None]
    )
    field = authored_field(key, xyz, inverse_fit)
    pieces = []
    for line in find_contours(field, 0):
        points = line[:, ::-1] * PITCH + [x[0], y[0]]
        pieces.extend(zip(points[:-1], points[1:], strict=True))
    return pieces


def visible(points, pose, probe):
    physical = np.asarray(probe["contact"]) * UNIT_MM
    offset = project(pose, physical)
    depth = points[:, 1] - offset[1]
    lateral = points[:, 0] - offset[0]
    return (
        (depth >= 0)
        & (depth <= probe["fieldDepthMm"])
        & (
            np.abs(lateral)
            <= probe["fieldWidthMm"] / 2
            + depth * math.tan(math.radians(probe["sectorHalfAngleDeg"]))
        )
    )


def visible_points(lines, pose, probe):
    points = sampled_segments(lines, pose)
    return points[visible(points, pose, probe)]


def independently_checked(data, chapters, models, motion_shifts, pins):
    native = fitted.sources()
    mapping = fitted.fetal_longitudinal_fit(native["fetus"])
    grid = np.linspace(mapping.x[0], mapping.x[-1], 4001)
    reverse = PchipInterpolator(mapping(grid), grid, extrapolate=False)

    def inverse(z):
        corrected = reverse(z)
        return np.where(np.isfinite(corrected), corrected, z)

    outcome = {}
    for row, chapter, offsets in zip(data["frozen"], chapters, motion_shifts, strict=True):
        key, frame = chapter["id"], chapter["evidenceFrame"]
        pose = chapter["pose"]
        probe = chapter["probeTimeline"]["base"]
        cut = {}
        for name in REQUIRED[key]:
            # The donor amnion is a visibility/clearance witness. Its exact
            # identity represents the separately authored orientation window.
            if name == "amnion":
                continue
            current = visible_points(segments(models[name], pose), pose, probe)
            source = visible_points(reference_contour(name, pose, inverse), pose, probe)
            cut[name] = contour_error(source, current, LIMIT)
        endpoints = {}
        if chapter["marks"]:
            (mark,) = chapter["marks"]
            source = row["chapter"]["measure"]
            expected = project(pose, [source["a"], source["b"]])
            center, direction = [
                np.asarray(mark["lineMm"][item]) for item in ("point", "direction")
            ]
            values = hits(segments(models[mark["part"]], pose), center, direction)
            actual = center + np.array([values[0], values[-1]])[:, None] * direction
            error = np.linalg.norm(actual - expected, axis=1)
            endpoints[mark["id"]] = {
                "individualEndpointErrorMm": error.tolist(),
                "referenceEndpointsMm": expected.tolist(),
                "candidateEndpointsMm": actual.tolist(),
                "candidateLengthMm": float(np.linalg.norm(actual[1] - actual[0])),
                "pass": bool(np.max(error) <= LIMIT and visible(actual, pose, probe).all()),
            }
        outcome[key] = {
            "frame": frame,
            "route": f"{PREFIX}{TOUR}.html?chapter={key}&frame={frame}#exam",
            "contours": cut,
            "calipers": endpoints,
            "seatOffsetsMm": offsets.tolist(),
            "ordinarySavedSamples": row["samples"],
            "pass": all(entry["pass"] for entry in cut.values())
            and all(entry["pass"] for entry in endpoints.values()),
        }
    return {
        "pass": all(entry["pass"] for entry in outcome.values()),
        "limitMm": LIMIT,
        "chapters": outcome,
        "baselineManifest": BASE,
        "baselineRoutes": pins,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("portable_player", type=Path)
    parser.add_argument("batch_bundle", type=Path)
    parser.add_argument("--visit", type=Path, default=HERE / "visit.json")
    parser.add_argument("--node", default="node")
    args = parser.parse_args()
    output = args.batch_bundle / "abnormal"
    data, pins = replay_inputs(args, output)
    parts, models = {}, {}
    for name in STYLE:
        parts[name], models[name] = part(name)
    pairs = [posed_chapter(row, models) for row in data["frozen"]]
    chapters, offsets = zip(*pairs, strict=True)
    report = independently_checked(data, chapters, models, offsets, pins)
    evidence = output / "accuracy.json"
    evidence.write_bytes(encoded(report))
    if not report["pass"]:
        raise SystemExit(f"Saved contour or endpoint gate failed: {evidence}")
    config = dict(
        coordinates={"voxelMm": UNIT_MM, "rasMmFromVoxel": np.diag([UNIT_MM] * 3 + [1]).tolist()},
        mediaRoot=f"wave5d-{CASE}/",
        runtimeSource="first-trimester-increased-nt",
        material={"mode": "authored-background"},
        parts=[
            dict(p, ref={key: value for key, value in p["ref"].items() if key != "record"})
            for p in parts.values()
        ],
        chapters=list(chapters),
        reportRequires={
            "chapters": ["plurality", "crl", "nt", "first-mmode"],
            "unavailable": "The registered first-trimester impression requires fetal number, dating, nuchal translucency and cardiac evidence.",
        },
    )
    proposals = [
        {
            "category": category,
            "chapters": ["first-mmode"],
            "evidence": "first-abnormal-accuracy",
            "decision": "Proposed for morning lead approval",
            "scope": scope,
        }
        for category, scope in [
            (
                "procedural-motion",
                "Authored signed motion of the registered cardiac wall at the frozen first-trimester M-line, frame 38.",
            ),
            (
                "signal-measurement",
                "Three modeled cardiac cycles in 1.20 seconds at the registered interface, frame 38.",
            ),
        ]
    ]
    visit = dict(
        version=2,
        owner="pregnancy",
        familyTitle="First trimester",
        standaloneSweep="pregnancy-fetus",
        baselineManifest=BASE,
        workedReceiptSha256=RECEIPT,
        record=data["record"] | {"workedSlicer": config},
        approvedExceptions={},
        proposedExceptions=proposals,
        heldChapters={},
        modules={},
        media={},
        evidence={
            "first-abnormal-accuracy": {
                "bundle": "batch",
                "path": "abnormal/accuracy.json",
                **identity(evidence.read_bytes()),
            }
        },
        verification={
            "accuracy": "first-abnormal-accuracy",
            "missingMesh": [
                {"part": "amnion", "affected": "nt", "healthy": "crl"},
                {"part": "heart-interface", "affected": "first-mmode", "healthy": "axial-head"},
            ],
        },
    )
    raw = encoded(visit)
    if len(raw) > 250_000 or raw.count(b"\n") > 2_500:
        raise ValueError("Visit exceeds the compact declaration limit")
    args.visit.write_bytes(raw)
    declaration = load_visit(args.visit)[0]
    owners = sorted({p["ref"]["record"] for p in parts.values()})
    record, _ = visit_data(declaration, AssetRegistry.load_records(REPO, owners))
    check_chapters(record["workedSlicer"], record["family"])
    print(f"Qualified {len(chapters)} original saved chapters in {CASE}.")


if __name__ == "__main__":
    main()
