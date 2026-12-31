"""Check matched scanner controls, probe contact and chest-wall clearance."""

import argparse
import gzip
import hashlib
import json
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from med_assets.artifacts import repo_file
from med_assets.ultrasound.ledger import digest
from med_assets.ultrasound.ledger import read as parse
from sites.workbench.validation.bake_regional_volumes import unpack
from sites.workbench.volumetric import RegionalBundle

HERE = Path(__file__).resolve().parent
CONTROL_PIN = "b950fc6a78dc0ab2feef7e0a32a0240edba17d26b78c999790882a92b03d32d6"
NODE_ID = "breast-axillary-node--axillary-node-"
TAIL_ID = "breast-axillary-node--axillary-tail-diagnostic"
BREAST_LEFT = "breast-left-hra"
BREAST_LABELS = {
    "left-extended-gland": 7,
    "left-axillary-vein": 34,
    "left-axillary-artery": 35,
    "left-deep-muscle": 36,
}
RV_INFLOW = "echo-normal--rv-inflow-section"
SCREEN = "breast-supplemental-screening--breast-screen-right-"
RETROAREOLAR = {
    "breast-cyst-radial",
    "breast-retroareolar-cyst--breast-cyst-anti",
    "breast-limited--breast-retro-limited",
    "breast-limited--breast-retro-limited-repeat",
}


def read(path):
    return parse(path.read_bytes())


def file_sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def registered(root, *, cardiac=False):
    volume = RegionalBundle(root)
    pin = read(
        HERE.parents[2]
        / "packages/ultrasound-runtime/regional"
        / ("cardiac.json" if cardiac else "consolidated.json")
    )["bundle"]
    if volume.digest != pin:
        raise ValueError("Expected the registered sealed volume")
    return volume


def verify_captures(volume, folder):
    receipt = read(repo_file(folder, "browser.json"))
    if (
        receipt["bundle"] != volume.digest
        or receipt["renderer"] != volume.manifest["renderer"]
        or receipt["errors"]
    ):
        raise ValueError("Wrong bundle, renderer or browser errors")
    expected = {
        "breast-cyst-radial",
        "breast-retroareolar-cyst--breast-cyst-anti",
        *(NODE_ID + s for s in ("long", "short", "opposite")),
        "thyroid-normal--thyroid-node",
        "thyroid-nodule-trans",
        "thyroid-normal--thyroid-node-central",
        "abdomen-survey--abd-right-kidney",
        "abdomen-renal-obstruction--renal-right-hydro",
        RV_INFLOW,
        "rv-inflow-obstruction-control",
    }
    if set(receipt["controls"]) != expected:
        raise ValueError("Incomplete matched controls")
    for view, arms in receipt["controls"].items():
        preset = volume.presets.get(view)
        initial = arms["initial"]["sha256"]
        off = arms["off"]["sha256"]
        if (
            initial != file_sha(repo_file(folder, view + "-bound.png"))
            or off != file_sha(repo_file(folder, view + "-off.png"))
            or initial != arms["restored"]["sha256"]
            or off != arms["offAgain"]["sha256"]
            or (preset and preset["capture"]["sha256"] != initial)
            or (initial != off) != bool(preset and preset.get("patchId"))
        ):
            raise ValueError(f"Changed or unmatched control: {view}")
    if (
        receipt["controls"][RV_INFLOW]["initial"]
        == receipt["controls"]["rv-inflow-obstruction-control"]["initial"]
    ):
        raise ValueError("Expected distinct inflow and obstruction controls")
    return receipt


def labels(root, stem):
    data = read(root / (stem + ".json"))
    return np.memmap(root / (stem + ".bin"), mode="r", dtype="u1", shape=(*data["dims"][::-1], 4))[
        ..., 3
    ]


def sample_labels(root, stem, points):
    meta = read(root / (stem + ".json"))
    index = np.rint((points - meta["origin"]) / meta["spacing"]).astype(int)
    if np.any(index < 0) or np.any(index >= meta["dims"]):
        raise ValueError(f"Registration witness fell outside {stem}")
    return labels(root, stem)[tuple(index[..., axis] for axis in (2, 1, 0))]


def containment(controls):
    raw = repo_file(controls, "controls.json").read_bytes()
    if digest(raw) != CONTROL_PIN:
        raise ValueError("Unexpected physics controls")
    metadata = parse(raw)

    def slab(key):
        data = metadata[key]
        packed = repo_file(controls, key + ".gz").read_bytes()
        if digest(packed) != data["sha256"]:
            raise ValueError(f"Changed slab: {key}")
        return np.frombuffer(gzip.decompress(packed), "u1").reshape((*data["dims"][::-1], 4))[
            ..., 3
        ], data["sha256"]

    result = {}
    for region in ("mid", "late"):
        view = f"pregnancy-{region}-normal--biometry-head"
        body, body_pin = slab("body-" + view)
        native, native_pin = slab("before-" + view)
        fitted, fitted_pin = slab("embedded-" + view)
        if not (native.shape == fitted.shape == body.shape and body.shape[0] == 23):
            raise ValueError("The protected head control requires the complete 23-plane stack")
        background = [0, 1, 19, 20, 24]
        unshrunk_count = np.count_nonzero(~np.isin(native, background) & (body != 23), axis=(1, 2))
        fitted_count = np.count_nonzero(~np.isin(fitted, background) & (body != 23), axis=(1, 2))
        result[view] = dict(
            unshrunkOutsideByPlane=unshrunk_count.tolist(),
            fittedOutsideByPlane=fitted_count.tolist(),
            unshrunkTotal=int(unshrunk_count.sum()),
            fittedTotal=int(fitted_count.sum()),
            sourceSha256={
                "nativeBody": body_pin,
                "unshrunkSource": native_pin,
                "fittedControl": fitted_pin,
            },
        )
    return result


def ray_clearance(root, manifest, browser, receipt, controls):
    echo = next(row for row in manifest["regions"] if row["id"] == "echo-thorax")
    triangles = []
    bone_faces = []
    for mesh in echo["displayMeshes"]:
        if mesh["role"] in ("bones", "cartilage"):
            pts, idx = unpack((root / mesh["path"]).read_bytes(), mesh["path"])
            triangles.append(pts[idx].astype("f8"))
            bone_faces.append(np.full(len(idx), mesh["role"] == "bones"))
    bone = np.concatenate(bone_faces) if bone_faces else np.array([], dtype=bool)
    if not bone.any() or bone.all():
        raise ValueError("RV clearance requires separate bone and cartilage meshes")
    tri = np.concatenate(triangles)
    low, high = tri.min(1), tri.max(1)
    witness = repo_file(controls, "rv-targets.json")
    if file_sha(witness) != "3bfc6bcae288bef302812dce155cf6992e0185cea8ded457166965efae974c06":
        raise ValueError("Reviewed RV target identities differ")
    data = read(witness)
    targets = {
        name: np.asarray(data["contact"]) + np.asarray(value) @ [data["width"], data["beam"]]
        for name, value in data["points"].items()
    }

    def intersections(origin, target):
        keep = (
            (high >= np.minimum(origin, target) - 1e-6) & (low <= np.maximum(origin, target) + 1e-6)
        ).all(axis=1)
        a, b, c = tri[keep].transpose(1, 0, 2)
        e1, e2 = b - a, c - a
        distance = np.linalg.norm(target - origin)
        ray = (target - origin) / distance
        perpendicular = np.cross(ray, e2)
        determinant = np.einsum("ij,ij->i", e1, perpendicular)
        inv = np.divide(
            1, determinant, where=abs(determinant) > 1e-8, out=np.zeros_like(determinant)
        )
        w = origin - a
        u = inv * np.einsum("ij,ij->i", w, perpendicular)
        q = np.cross(w, e1)
        v = inv * (q @ ray)
        t = inv * np.einsum("ij,ij->i", e2, q)
        hit = (inv != 0) & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0.001) & (t < distance - 0.05)
        kinds = bone[keep][hit]
        return kinds.any(), (~kinds).any()

    blocked_id = "rv-inflow-obstruction-control"
    active = next(row for row in manifest["presets"] if row["id"] == RV_INFLOW)
    blocked = next(
        (row for row in manifest.get("exploratory", []) if row["id"] == blocked_id), None
    )
    settings = ("regionId", "probe", "console", "seed", "windowMm", "phase")
    field = (
        "fieldDepthMm",
        "fieldWidthMm",
        "sectorHalfAngleDeg",
        "lensRadiusMm",
        "gelFilmMm",
        "compression",
    )
    if (
        not blocked
        or any(active[key] != blocked[key] for key in settings)
        or any(active["pose"][key] != blocked["pose"][key] for key in field)
        or active["regionId"] != echo["id"]
        or active["phase"] != data["phase"]
        or any(
            view.get("variantId")
            or view.get("patchId")
            or view["registration"]["frame"] != data["frame"]
            for view in (active, blocked)
        )
    ):
        raise ValueError(
            "RV controls must use matched settings at the reviewed base phase and frame"
        )
    results = {}
    for view in (active, blocked):
        origin = np.asarray(view["pose"]["contact"])
        normal = np.cross(view["pose"]["width"], view["pose"]["beam"])
        result = {"centralPaths": {}}
        for offset in (-2, 0, 2):
            result[str(offset)] = {}
            for name, points in targets.items():
                hits = np.array(
                    [intersections(origin + offset * normal, point) for point in points]
                )
                result[str(offset)][name] = int(np.count_nonzero(~hits.any(axis=1)))
                if offset == 0 and name in ("RV", "TV", "RA"):
                    # Sample the same straight segments as the mesh test. This is
                    # a material witness, independent of the GPU's receive model.
                    steps = math.ceil(np.linalg.norm(points - origin, axis=1).max() / 0.1)
                    samples = np.linspace(origin, points, steps + 1, axis=1)
                    tissue = sample_labels(root, echo["volumeStem"], samples)
                    result["centralPaths"][name] = {
                        "targets": len(points),
                        "boneMesh": int(hits[:, 0].sum()),
                        "cartilageMesh": int(hits[:, 1].sum()),
                        "chestWallLabel6": int((tissue == 6).any(axis=1).sum()),
                        "corticalRibLabel9": int((tissue == 9).any(axis=1).sum()),
                    }
        result["priorSha256"] = view["prior"]["sha256"]
        image = browser / (view["id"] + "-bound.png")
        result["renderedControlSha256"] = file_sha(image)
        results[view["id"]] = result
    for view_id, offsets, expected in (
        (RV_INFLOW, ("-2", "0", "2"), (85, 16)),
        (blocked_id, ("0",), (0, 0)),
    ):
        result = results.get(view_id)
        control = receipt["controls"].get(view_id)
        if (
            not control
            or not result
            or not result["renderedControlSha256"]
            or result["renderedControlSha256"] != control["initial"]["sha256"]
        ):
            raise ValueError(f"Missing or mismatched RV control capture: {view_id}")
        for offset in offsets:
            hits = result[offset]
            if (hits["RV"], hits["TV"]) != expected:
                raise ValueError(
                    f"RV and tricuspid clearance changed: {view_id}, offset {offset} mm"
                )
    return results


def capture_masks(browser, view, masks, controls):
    """Check the raw captures and report both image arms before grading."""
    data = {}
    if len(masks) == 0 or any(not mask for mask in masks.values()):
        raise ValueError(f"Empty registered target mask for {view}")
    for arm, key in (("bound", "initial"), ("off", "off")):
        path = browser / f"{view}-{arm}.png"
        if file_sha(path) != controls[key]["sha256"]:
            raise ValueError(f"Breast {arm} capture differs from its receipt: {view}")
        with Image.open(path) as image:
            pixels = np.asarray(image)[..., 0].reshape(-1)
        data[arm] = {
            name: dict(pixels=len(mask), median=float(np.median(pixels[mask])))
            for name, mask in masks.items()
        }
    data.update(
        exactOffRecovery=controls["off"]["sha256"] == controls["offAgain"]["sha256"],
        exactOnRecovery=controls["initial"]["sha256"] == controls["restored"]["sha256"],
        changed=controls["initial"]["sha256"] != controls["off"]["sha256"],
    )
    return data


def breast_controls(root, manifest, browser, receipt):
    projection = json.loads(
        subprocess.check_output(["node", str(HERE / "breast-masks.mjs"), str(root)], text=True)
    )
    controls = receipt["controls"]
    cysts = {}
    expected_cysts = {view for view in RETROAREOLAR if "cyst" in view}
    if set(projection["cysts"]) != expected_cysts:
        raise ValueError("The two orthogonal cyst masks are required")
    for view, masks in projection["cysts"].items():
        data = capture_masks(browser, view, masks, controls[view])
        on = data["bound"]
        data["posteriorAboveFlank"] = on["posterior"]["median"] - on["flank"]["median"]
        data["thresholdPassed"] = (
            on["interior"]["median"] == 0 and data["posteriorAboveFlank"] >= 20
        )
        cysts[view] = data
    nodes = {}
    if set(projection["nodes"]) != {NODE_ID + suffix for suffix in ("long", "short", "opposite")}:
        raise ValueError("The three bound node views require registered masks")
    for view, masks in projection["nodes"].items():
        data = capture_masks(browser, view, masks, controls[view])
        data["hilumAboveCortex"] = (
            data["bound"]["hilum"]["median"] - data["bound"]["cortex"]["median"]
        )
        nodes[view] = data
    region = next(x for x in manifest["regions"] if x["id"] == BREAST_LEFT)
    field = labels(root, region["volumeStem"])
    healthy = {str(code): int(np.count_nonzero(field == code)) for code in (15, 17, 18, 22)}
    anatomy = {
        name: int(np.count_nonzero(field == BREAST_LABELS[name]))
        for name in (
            "left-extended-gland",
            "left-axillary-vein",
            "left-axillary-artery",
            "left-deep-muscle",
        )
    }
    patch_geometry = {}
    for patch in region["patches"]:
        if patch["id"].startswith("axillary-node-"):
            sample = labels(root, patch["stem"])
            meta = read(root / (patch["stem"] + ".json"))
            volume = float(np.prod(meta["spacing"]))
            patch_geometry[patch["id"]] = {
                "cortexMm3": volume * np.count_nonzero(sample == 22),
                "hilumMm3": volume * np.count_nonzero(sample == 2),
            }
    normal = patch_geometry["axillary-node-normal"]
    abnormal = patch_geometry["axillary-node-abnormal"]
    capsules = {
        mesh["patchId"]: unpack((root / mesh["path"]).read_bytes(), mesh["path"])[0]
        for mesh in region["displayMeshes"]
        if mesh["role"] in {"left-abnormal-capsule", "left-capsule"}
    }
    depth_by_role = {}
    columns_by_role = {}
    in_field_order = {}
    posterior_node_depth = {}
    roles = ("left-axillary-vein", "left-axillary-artery", "left-deep-muscle")
    for preset in (p for p in manifest["presets"] if p["id"] in nodes):
        view, pose = preset["id"], preset["pose"]
        origin = np.array(pose["contact"])
        beam, width = np.array(pose["beam"]), np.array(pose["width"])
        seating = projection["contact"][view]["seatingMm"] - pose.get("gelFilmMm", 0)
        plane_depths = np.arange(0.25, pose["fieldDepthMm"], 0.25) + seating
        lateral = np.arange(0.25 - pose["fieldWidthMm"] / 2, pose["fieldWidthMm"] / 2, 0.25)
        section = origin + np.outer(lateral, width)[:, None, :] + np.outer(plane_depths, beam)
        sampled = sample_labels(root, region["volumeStem"], section)
        posterior_node_depth[view] = float(((capsules[preset["patchId"]] - origin) @ beam).max())
        depth_by_role[view] = {}
        columns_by_role[view] = {}
        for name in roles:
            rows, depths = np.where(sampled == BREAST_LABELS[name])
            depth_by_role[view][name] = (
                float(np.median(plane_depths[depths])) if len(depths) else None
            )
            columns_by_role[view][name] = int(len(np.unique(rows)))
        depths = [posterior_node_depth[view], *depth_by_role[view].values()]
        in_field_order[view] = all(d is not None for d in depths) and depths == sorted(set(depths))
    contacts = {}
    tail = next(row for row in manifest["exploratory"] if row["id"] == TAIL_ID)
    for preset in [*manifest["presets"], tail]:
        view = preset["id"]
        registration = preset["registration"]
        info = projection["contact"][view]
        tolerance = (
            0.5
            if view in RETROAREOLAR
            else 1.0
            if preset["regionId"] == BREAST_LEFT
            else registration["contactToleranceMm"]
        )
        distance, recorded = info["distanceMm"], registration["contactDeltaMm"]
        passed = all(
            value is not None and math.isfinite(value) and abs(value) <= tolerance
            for value in (distance, recorded)
        )
        contacts[view] = {
            **info,
            "recordedDeltaMm": recorded,
            "toleranceMm": tolerance,
            "pass": passed,
        }
    outside = [preset["id"] for preset in manifest["presets"] if not contacts[preset["id"]]["pass"]]
    failures = []
    for group in (cysts, nodes):
        for view, item in group.items():
            if not (item["changed"] and item["exactOnRecovery"] and item["exactOffRecovery"]):
                failures.append(f"{view}: patch isolation or exact recovery")
            if not item.get("thresholdPassed", item.get("hilumAboveCortex", 0) > 0):
                failures.append(f"{view}: registered grayscale thresholds")
    if any(healthy.values()) or not all(anatomy.values()):
        failures.append("Healthy base roles")
    if not (
        0 < abnormal["hilumMm3"] < normal["hilumMm3"]
        and abnormal["cortexMm3"] > normal["cortexMm3"] > 0
    ):
        failures.append("Distinct node volume geometry")
    if not all(in_field_order.values()):
        failures.append("Left axillary depth order within the acquired fields")
    if outside or not contacts[TAIL_ID]["pass"] or contacts[SCREEN + "0"]["coupled"] < 304:
        failures.append("Delivered skin contact or upper survey coupling")
    return dict(
        cysts=cysts,
        nodes=nodes,
        healthyPathologyVoxels=healthy,
        anatomyVoxels=anatomy,
        nodePatchGeometry=patch_geometry,
        axillaryDepthMm=depth_by_role,
        axillaryColumns=columns_by_role,
        nodePosteriorDepthMm=posterior_node_depth,
        contacts=contacts,
        contactOutsideTolerance=outside,
        failures=failures,
    )


def verify(volume, browser, controls):
    receipt = verify_captures(volume, browser)
    heads = containment(controls)
    if any(item["fittedTotal"] or not item["unshrunkTotal"] for item in heads.values()):
        raise ValueError("Expected the fitted head only to remain inside its control")
    breast = breast_controls(volume.root, volume.manifest, browser, receipt)
    if breast["failures"]:
        raise ValueError(f"Breast controls failed: {breast['failures']}")
    rays = ray_clearance(volume.root, volume.manifest, browser, receipt, controls)
    return dict(
        headContainment=heads,
        breastControls=breast,
        rvPhysicalSkinRays=rays,
        contactOutsideTolerance=breast["contactOutsideTolerance"],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("browser", type=Path)
    parser.add_argument("controls", type=Path)
    parser.add_argument("--cardiac", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(
            verify(registered(args.bundle, cardiac=args.cardiac), args.browser, args.controls),
            indent=2,
            allow_nan=False,
        )
    )
