"""Reopen the frozen Wave 5B ectopic visit and verify the Wave 5D fit."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import json
import math
import re
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np
from build_early_pregnancy import maternal_bladder, uterine_corpus
from fit_abdomen import outer_contact_offsets
from pregnancy_anatomy import smooth_union, tapered_segment
from skimage.measure import find_contours
from trimesh.intersections import mesh_plane
from verify_mesh_slicer import contour_error, sampled_segments
from worked_slicer.compact import encoded, load_visit
from worked_slicer.early_adnexa import SOURCES, placement
from worked_slicer.schema import visit_data

from assetkit.registry import AssetRegistry

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[3]
REPO = STUDY.parents[1]
FIT = REPO / "models/pregnancy_early_abnormal_ultrasound"
sys.path.insert(0, str(FIT))
import rebuild as fitted  # noqa: E402

OWNER = STUDY / "cases/pregnancy"
CASE = "pregnancy-early-abnormal"
BASE = "18ec1207cd34654a1fbc279b304881554bb21e7a632129e85e56a0d49bc486c0"
RECEIPT = "1087c2bbe46dad8c8ce389f6a842a2dbda34042b646b8ce5a5fee5783f518cd1"
PREFIX = "/ultrasound-player/"
TOUR = f"worked/tours/pregnancy-early/{CASE}"
UNIT_MM = 1.5
PITCH_MM = 0.07
LIMIT_MM = 0.5
BLADDER = "models/pregnancy_early_ultrasound_context/asset.record.json"
FIT_RECORD = FIT.relative_to(REPO).as_posix() + "/asset.record.json"
TORSO = "models/pregnancy_first_ultrasound/asset.record.json"
FOLLICLES = "models/pregnancy_early_normal_worked/asset.record.json"
CONTEXT = {
    "bladder": (BLADDER, "r02", "maternal-bladder"),
    "torso": (TORSO, "early-torso-r02", "torso"),
    "left-follicles": (FOLLICLES, "r01", "left-follicles"),
}
PARTS = {
    "torso": ("Maternal exterior", None, [187, 141, 118], 0.26),
    "bladder": ("Maternal bladder", "fluid", [128, 179, 224], 0.56),
    "uterus": ("Uterus and cervix", "muscle", [213, 123, 136], 0.62),
    "left-ovary": ("Left ovary", "gland", [218, 150, 168], 0.70),
    "left-follicles": ("Left ovarian follicles", "fluid", [139, 183, 232], 0.74),
    "right-ovary": ("Right ovary", "gland", [218, 150, 168], 0.70),
    "right-follicles": ("Right ovarian follicles", "fluid", [139, 183, 232], 0.74),
    "right-tube": ("Right uterine tube", None, [213, 144, 115], 0.36),
    "tubal-wall": ("Extraovarian gestational sac wall", "wall", [239, 156, 120], 0.68),
    "tubal-fluid": ("Tubal sac fluid", "fluid", [112, 173, 240], 0.28),
    "ectopic-yolk": ("Ectopic yolk-sac rim", "wall", [215, 229, 114], 0.94),
    "pouch-fluid": ("Cul-de-sac fluid", "fluid", [120, 187, 232], 0.68),
}
RIGHT = (
    "right-ovary",
    "right-follicles",
    "right-tube",
    "tubal-wall",
    "tubal-fluid",
    "ectopic-yolk",
)
LAYOUTS = {
    "ta-orientation": ("torso", "bladder", "uterus", "pouch-fluid"),
    "tv-location": ("torso", "bladder", "uterus"),
    "left-adnexa": ("torso", "uterus", "left-ovary", "left-follicles"),
    "right-adnexa": ("torso", "uterus", *RIGHT),
    "tubal-measure": ("torso", "uterus", *RIGHT),
    "posterior-pelvis": ("torso", "uterus", "pouch-fluid"),
}
# Only portions required to make the specific chapter's observation are fatal
# when missing. The torso and the tube context are additional locator anatomy.
REQUIRED = {
    "ta-orientation": ["bladder", "uterus"],
    "tv-location": ["uterus"],
    "left-adnexa": ["left-ovary", "left-follicles"],
    "right-adnexa": ["right-ovary", "tubal-wall", "tubal-fluid", "ectopic-yolk"],
    "tubal-measure": ["right-ovary", "tubal-wall", "tubal-fluid", "ectopic-yolk"],
    "posterior-pelvis": ["uterus", "pouch-fluid"],
}
LEGACY = {
    "bladder": ("maternal_bladder",),
    "uterus": ("uterus",),
    "left-ovary": ("ovary", "adnexal follicles"),
    "right-ovary": ("ovary", "adnexal follicles"),
    "left-follicles": ("adnexal follicles",),
    "right-follicles": ("adnexal follicles",),
    "tubal-wall": ("tubal wall",),
    "tubal-fluid": ("tubal sac", "ectopic yolk sac"),
    "ectopic-yolk": ("ectopic yolk sac",),
    "pouch-fluid": ("cul-de-sac fluid",),
}


def read(path):
    return json.loads(path.read_bytes())


def claim(raw):
    return {"sha256": sha256(raw).hexdigest(), "bytes": len(raw)}


def frozen_sources(manifest_path, player):
    raw = manifest_path.read_bytes()
    if claim(raw)["sha256"] != BASE:
        raise ValueError("Expected the frozen Wave 5B manifest")
    routes = json.loads(raw)["routes"]
    modules = sorted(
        route.removeprefix(PREFIX)
        for route in routes
        if route.startswith(PREFIX + "worked/cases/pregnancy/playable")
    )
    paths = [TOUR + ".html", TOUR + "-sweep.html", "worked/tours/case-sweep.js", *modules]
    output = {}
    for path in paths:
        actual = (player / path).read_bytes()
        identity = claim(actual)
        if any(routes[PREFIX + path].get(key) != value for key, value in identity.items()):
            raise ValueError(f"Frozen player route changed: {path}")
        output[path] = identity
    return output


def replay_frozen(args, output):
    source = frozen_sources(args.manifest, args.portable_player)
    directory = output / "ordinary"
    subprocess.run(
        [
            args.node,
            str(HERE / "frozen.mjs"),
            str(args.portable_player),
            str(OWNER / "cases.json"),
            str(directory),
        ],
        check=True,
    )
    data = read(directory / "frozen.json")
    pinned_record = (args.portable_player / (TOUR + "-sweep.html")).read_text()
    match = re.search(r'<script id="record" type="application/json">(.*?)</script>', pinned_record)
    if not match or json.loads(match.group(1)) != data["record"]:
        raise ValueError("Case record differs from the frozen player")
    tour = (args.portable_player / (TOUR + ".html")).read_text()
    frozen_links = re.findall(r'href="[^"]+\?chapter=([a-z-]+)&amp;frame=(\d+)#exam"', tour)
    expected = [
        (entry["chapter"]["id"], str(entry["chapter"]["evidenceFrame"])) for entry in data["frozen"]
    ]
    if list(dict.fromkeys(frozen_links)) != expected or tuple(key for key, _ in expected) != tuple(
        LAYOUTS
    ):
        raise ValueError("Chapter order or exact saved link differs from the frozen tour")
    return data, source


def part_spec(key):
    label, tissue, tint, opacity = PARTS[key]
    source = SOURCES.get(key, key)
    path, revision, export = CONTEXT.get(source, (FIT_RECORD, "r01", source))
    owner = load_recipe_asset(REPO / path)
    (identity,) = (
        row
        for row in next(
            row["exports"] for row in owner["revisions"] if row["revisionId"] == revision
        )
        if row["id"] == export
    )
    body = (REPO / identity["path"]).read_bytes()
    if claim(body) != {key: identity[key] for key in ("sha256", "bytes")}:
        raise ValueError(f"AssetKit export differs from its pin: {key}")
    spec = dict(
        id=key,
        label=label,
        ref=dict(asset=owner["assetId"], revision=revision, export=export),
        file=key + ".mesh",
        **claim(body),
        displayOnly=tissue is None,
        tissue=tissue,
        color="#" + "".join(f"{component:02x}" for component in tint),
        opacity=opacity,
    )
    if tissue:
        spec["tint"] = tint
    model = fitted.read_mesh(body)
    transform = placement(key)
    if transform:
        model.apply_transform(np.array(transform["meshToVoxel"]))
        spec.update(transform)
    return spec, model


def crop_pose(plane, raster):
    beam = np.asarray(plane["beam"])
    contact = np.asarray(plane["target"]) - beam * raster["spanY"] / 2
    return dict(
        contact=(contact / UNIT_MM).tolist(),
        width=plane["width"],
        beam=plane["beam"],
        fieldWidthMm=raster["spanX"],
        fieldDepthMm=raster["spanY"],
    )


def beam_crossings(body, contact, beam, width):
    pose = {"contact": (np.asarray(contact) / UNIT_MM).tolist(), "width": width, "beam": beam}
    edges = candidate_segments(body, pose)
    a, b = edges[:, 0], edges[:, 1]
    hit = (a[:, 0] > 0) != (b[:, 0] > 0)
    a, b = a[hit], b[hit]
    depths = a[:, 1] + (b[:, 1] - a[:, 1]) * a[:, 0] / (a[:, 0] - b[:, 0])
    return np.unique(np.round(depths, 8))


def probe_pose(plane, raster, vaginal, models):
    physical = np.asarray(plane["contact"])
    if vaginal:
        hits = beam_crossings(models["uterus"], physical, plane["beam"], plane["width"])
        if np.count_nonzero(hits > 0) % 2:
            # Pull back to the nearest canal-side cervical crossing and keep
            # the beam and section crop exactly on the saved plane.
            travel = np.max(hits[hits < 0]) - 0.25
            physical = physical + np.asarray(plane["beam"]) * travel
    else:
        torso = models["torso"]
        (travel,) = outer_contact_offsets(
            torso.vertices, torso.faces, [physical / UNIT_MM], [plane["beam"]]
        )
        physical = physical + np.asarray(plane["beam"]) * travel
    depth = np.dot(np.asarray(plane["target"]) - physical, plane["beam"]) + raster["spanY"] / 2
    angle = math.degrees(math.atan(raster["tangent"]))
    return dict(
        contact=(physical / UNIT_MM).tolist(),
        width=plane["width"],
        beam=plane["beam"],
        probe="endocavitary" if vaginal else "curved",
        fieldWidthMm=2 * raster["halfAperture"],
        fieldDepthMm=float(depth),
        sectorHalfAngleDeg=angle,
    )


def coordinates(pose, points):
    origin = np.asarray(pose["contact"]) * UNIT_MM
    return np.einsum("...j,ij->...i", np.asarray(points) - origin, [pose["width"], pose["beam"]])


def chapter_data(row, models):
    chapter, raster, timeline = [row[key] for key in ("chapter", "raster", "frames")]
    key, evidence = chapter["id"], chapter["evidenceFrame"]
    poses = [crop_pose(frame, raster) for frame in timeline]
    probes = [probe_pose(frame, raster, bool(chapter.get("vaginal")), models) for frame in timeline]
    saved = poses[evidence]
    vector_keys = ["contact", "width", "beam"]
    marks = []
    observation = chapter["observation"]
    measurement = chapter.get("measurement")
    if measure := chapter.get("measure"):
        observation += " CRL and rate are unassigned."
        measurement = "Right extraovarian sac 18.0 mm"
        a, b = coordinates(saved, [measure["a"], measure["b"]])
        direction = (b - a) / np.linalg.norm(b - a)
        marks.append(
            {
                "id": "sac-width",
                "label": "Right extraovarian sac",
                "part": "tubal-wall",
                "axis": "width",
                "atMm": float((a[1] + b[1]) / 2),
                "outer": True,
                "lineMm": {"point": ((a + b) / 2).tolist(), "direction": direction.tolist()},
            }
        )
    return dict(
        id=key,
        title=chapter["title"],
        viewImage=chapter["viewImage"],
        observation=observation,
        acquisition="runtime-slicer",
        frames=len(timeline),
        evidenceFrame=evidence,
        stepMm=0,
        pose=saved,
        poseTimeline={
            "fields": vector_keys,
            "rows": [[pose[key] for key in vector_keys] for pose in poses],
        },
        probePoses=probes,
        parts=list(LAYOUTS[key]),
        requiredParts=REQUIRED[key],
        marks=marks,
        measurement=measurement,
        exceptions=[],
    )


def ellipsoid(xyz, center, radii):
    return (
        sum(((component - c) / r) ** 2 for component, c, r in zip(xyz, center, radii, strict=True))
        - 1
    )


def reference_fields(xyz):
    # The uterus is the exterior field used by the case sampler. Pregnancy
    # tissues map to uterine tissue in the frozen nonnormal case.
    cervix = tapered_segment(xyz, (0, -33, -38), (0, -35, -61), 12, 9.5)
    uterus = smooth_union(uterine_corpus(xyz), cervix, 6)
    sac = ellipsoid(xyz, [56, -13, -4], [9, 7, 7.5])
    sac_fluid = ellipsoid(xyz, [56, -13, -4], [6.5, 5.2, 5.5])
    yolk = np.maximum(
        ellipsoid(xyz, [57, -13, -3], [2.45] * 3), -ellipsoid(xyz, [57, -13, -3], [1.55] * 3)
    )
    result = {
        "uterus": uterus,
        "bladder": maternal_bladder(xyz),
        "tubal-wall": np.maximum(sac, -sac_fluid),
        "tubal-fluid": sac_fluid,
        "ectopic-yolk": yolk,
        "pouch-fluid": ellipsoid(xyz, [0, -43, -44], [19, 4, 9]),
    }
    for name, center in (("left", [-39, -17, -10]), ("right", [39, -17, -10])):
        first = ellipsoid(xyz, np.asarray(center) + [-2, 0, 1], [3.4, 2.6, 3.4])
        second = ellipsoid(xyz, np.asarray(center) + [3, 0, -2], [2.1, 2.5, 2.2])
        result[name + "-ovary"] = ellipsoid(xyz, center, [10, 6, 7])
        result[name + "-follicles"] = np.minimum(first, second)
    return result


def crop_mask(points, pose, probe):
    points = np.asarray(points)
    if not len(points):
        return np.empty((0,), bool)
    probe_origin = np.asarray(probe["contact"]) * UNIT_MM
    shift = coordinates(pose, probe_origin)
    depth = points[:, 1] - shift[1]
    across = points[:, 0] - shift[0]
    return (depth >= 0) & (
        np.abs(across)
        < probe["fieldWidthMm"] / 2 + depth * math.tan(math.radians(probe["sectorHalfAngleDeg"]))
    )


def reference_sections(pose):
    x = np.arange(
        -pose["fieldWidthMm"] / 2 - PITCH_MM, pose["fieldWidthMm"] / 2 + PITCH_MM, PITCH_MM
    )
    y = np.arange(-PITCH_MM, pose["fieldDepthMm"] + PITCH_MM, PITCH_MM)
    xyz = np.asarray(pose["contact"])[:, None, None] * UNIT_MM
    xyz = (
        xyz
        + np.asarray(pose["width"])[:, None, None] * x[None, None, :]
        + np.asarray(pose["beam"])[:, None, None] * y[None, :, None]
    )
    for key, field in reference_fields(xyz).items():
        segments = []
        for line in find_contours(field, 0):
            cuts = line[:, ::-1] * PITCH_MM + [x[0], y[0]]
            segments.extend(zip(cuts[:-1], cuts[1:], strict=True))
        yield key, segments


def candidate_segments(body, pose):
    origin = np.asarray(pose["contact"])
    edges = mesh_plane(body, np.cross(pose["width"], pose["beam"]), origin)
    return coordinates(pose, edges * UNIT_MM)


def crop_points(segments, pose, probe):
    points = sampled_segments(segments, pose)
    return points[crop_mask(points, pose, probe)]


def legacy_points(output, row, sample, key):
    labels = np.frombuffer((output / "ordinary" / sample["labelFile"]).read_bytes(), dtype=np.uint8)
    width, depth = row["raster"]["spanX"], row["raster"]["spanY"]
    rows, columns = sample["rows"], sample["columns"]
    return get_label_contour(labels.reshape(rows, columns), key, row["names"], width, depth)


def get_label_contour(labels, key, label_names, width, depth):
    mask = np.isin(labels, [label_names.index(item) for item in LEGACY[key]])
    polylines = find_contours(mask.astype(float), 0.5)
    if not polylines:
        return np.empty((0, 2))
    return np.concatenate(polylines)[:, ::-1] * [
        width / labels.shape[1],
        depth / labels.shape[0],
    ] + [-width / 2, 0]


def chord(edges, mark):
    center, direction = [np.asarray(mark["lineMm"][key]) for key in ("point", "direction")]
    normal = np.array([-direction[1], direction[0]])
    left, right = edges[:, 0], edges[:, 1]
    a, b = np.einsum("ij,j->i", left - center, normal), np.einsum("ij,j->i", right - center, normal)
    selected = (a > 0) != (b > 0)
    hit = (
        left[selected]
        + (right[selected] - left[selected]) * (a[selected] / (a[selected] - b[selected]))[:, None]
    )
    distance = np.einsum("ij,j->i", hit - center, direction)
    return np.array([center + np.min(distance) * direction, center + np.max(distance) * direction])


def endpoints(row, segments, chapter):
    (mark,) = chapter["marks"]
    measurement = row["chapter"]["measure"]
    expected = coordinates(chapter["pose"], [measurement["a"], measurement["b"]])
    actual = chord(segments, mark)
    error = np.linalg.norm(actual - expected, axis=1)
    return {
        "referenceEndpointsMm": expected.tolist(),
        "candidateEndpointsMm": actual.tolist(),
        "individualEndpointErrorMm": error.tolist(),
        "candidateLengthMm": float(np.linalg.norm(actual[1] - actual[0])),
        "pass": bool(np.max(error) <= LIMIT_MM),
    }


def accuracy(data, chapters, models, output, source):
    report = {
        "reference": "frozen saved planes, authored tissue fields, and separately compared ordinary raster labels",
        "limitMm": LIMIT_MM,
        "baselineManifest": BASE,
        "baselineRoutes": source,
        "chapters": {},
    }
    for row, chapter in zip(data["frozen"], chapters, strict=True):
        key = chapter["id"]
        main = chapter["evidenceFrame"]
        frames = {}
        for sample in row["samples"]:
            index = sample["frame"]
            pose = crop_pose(row["frames"][index], row["raster"])
            probe = chapter["probePoses"][index]
            parts = {}
            for part, ref in reference_sections(pose):
                if part not in LAYOUTS[key]:
                    continue
                mesh = models[part]
                candidate = candidate_segments(mesh, pose)
                actual = crop_points(candidate, pose, probe)
                expected = crop_points(ref, pose, probe)
                contour = contour_error(expected, actual, LIMIT_MM)
                old = legacy_points(output, row | {"names": data["names"]}, sample, part)
                contour["ordinaryRasterComparison"] = contour_error(old, actual, LIMIT_MM)
                parts[part] = contour
            pose["originalProbeContactMm"] = row["frames"][index]["contact"]
            pose["retainedProbeContactMm"] = (np.asarray(probe["contact"]) * UNIT_MM).tolist()
            frames[str(index)] = {"pose": pose, "ordinary": sample, "contours": parts}
        calipers = {}
        if chapter["marks"]:
            calipers["sac-width"] = endpoints(
                row, candidate_segments(models["tubal-wall"], chapter["pose"]), chapter
            )
        result = {
            "frame": main,
            "route": f"{PREFIX}{TOUR}.html?chapter={key}&frame={main}#exam",
            "frames": frames,
            "calipers": calipers,
        }
        result["pass"] = all(row["pass"] for row in frames[str(main)]["contours"].values()) and all(
            row["pass"] for row in calipers.values()
        )
        report["chapters"][key] = result
    report["pass"] = all(row["pass"] for row in report["chapters"].values())
    return report


def make_visit(args, data, specs, chapters, evidence, output):
    placed = dict(
        coordinates={"voxelMm": UNIT_MM, "rasMmFromVoxel": np.diag([UNIT_MM] * 3 + [1]).tolist()},
        mediaRoot=f"wave5d-{CASE}/",
        runtimeSource="early-right-ectopic",
        material={"mode": "authored-background"},
        parts=list(specs.values()),
        chapters=chapters,
        reportRequires={
            "chapters": ["right-adnexa", "tubal-measure"],
            "unavailable": "The right tubal impression is unavailable while required anatomy is missing.",
        },
    )
    visit = dict(
        version=2,
        owner="pregnancy",
        familyTitle="Early pregnancy",
        standaloneSweep="pregnancy-early",
        baselineManifest=BASE,
        workedReceiptSha256=RECEIPT,
        record=data["record"] | {"workedSlicer": placed},
        approvedExceptions={},
        proposedExceptions=[],
        heldChapters={},
        modules={},
        media={},
        evidence={
            "accuracy": {
                "bundle": "batch",
                "path": evidence.relative_to(output.parent).as_posix(),
                **claim(evidence.read_bytes()),
            }
        },
        verification={
            "accuracy": "accuracy",
            "missingMesh": [
                {"part": "ectopic-yolk", "affected": "tubal-measure", "healthy": "left-adnexa"},
                {"part": "right-ovary", "affected": "right-adnexa", "healthy": "tv-location"},
            ],
        },
    )
    raw = encoded(visit)
    if len(raw) > 250_000 or raw.count(b"\n") > 2_500:
        raise ValueError("Visit exceeds the compact declaration budget")
    args.visit.write_bytes(raw)
    registry = AssetRegistry.load_records(REPO, [FIT_RECORD, BLADDER, TORSO, FOLLICLES])
    visit_data(load_visit(args.visit)[0], registry)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("portable_player", type=Path)
    parser.add_argument("batch_bundle", type=Path)
    parser.add_argument("--visit", type=Path, default=HERE / "visit.json")
    parser.add_argument("--node", default="node")
    args = parser.parse_args()
    output = args.batch_bundle / "abnormal"
    data, source = replay_frozen(args, output)
    specs, models = {}, {}
    for key in PARTS:
        specs[key], models[key] = part_spec(key)
    chapters = [chapter_data(row, models) for row in data["frozen"]]
    report = accuracy(data, chapters, models, output, source)
    evidence = output / "accuracy.json"
    evidence.write_bytes(encoded(report))
    if not report["pass"]:
        raise SystemExit("Authored accuracy gate failed. See " + str(evidence))
    make_visit(args, data, specs, chapters, evidence, output)
    print(f"Qualified {len(chapters)} original saved frames in {CASE}.")


if __name__ == "__main__":
    main()
