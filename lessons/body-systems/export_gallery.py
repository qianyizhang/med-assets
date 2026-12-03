"""Verify Body Systems renders and reconstruct the issued display in a fresh directory."""

import argparse
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from gallery_plan import REPO, WORKSHOP_CONFIG, core_scenes, workshop_scenes

from assetkit.body_systems import DISPLAY_INDEX, read_body_systems
from med_assets.artifacts import regular_path, repo_file, unique_keys, verify_bytes, verify_payload
from med_assets.body_systems_replay import (
    encode_display_frame,
    verify_colon_audit,
    verify_scene_receipt,
)
from med_assets.delivery_catalog import assets_by_path
from med_assets.gallery_recovery import replay_input

DELIVERY = "sites/anatomy-gallery/app/src/content/assets/delivery-index.json"
REVIEWED_STOPS = "lessons/body-systems/reviewed-stops.json"


def _read_json(path: Path, expected=None):
    raw = regular_path(path.absolute()).read_bytes()
    digest = sha256(raw).hexdigest()
    if expected is not None and digest != expected:
        raise ValueError(f"File differs from its recorded SHA-256: {path}")
    return json.loads(raw, object_pairs_hook=unique_keys), digest


def _scene_receipts(bindings, workshop, fresh_renders):
    historical = fresh_renders is None
    config = bindings.workshop.config
    if REPO / config.path != WORKSHOP_CONFIG:
        raise ValueError("Body Systems Workshop recipe differs from its binding")
    _read_json(WORKSHOP_CONFIG, config.sha256)
    expected_receipt = bindings.workshop.receipt
    expected_audit = bindings.workshop.mask_audit
    workshop = (REPO / expected_receipt.path).parent if historical else workshop.absolute()
    _, workshop_digest = _read_json(
        workshop / "assemblies.json", expected_receipt.sha256 if historical else None
    )
    audit, audit_digest = _read_json(
        workshop / "mask-audit.json", expected_audit.sha256 if historical else None
    )
    verify_colon_audit(audit, allow_legacy=historical)
    jobs = {job["id"]: job for job in (*core_scenes(), *workshop_scenes(workshop))}
    pins = {pin.path: pin for pin in bindings.inputs}
    verified = set()
    scenes = {}
    for name, approved in bindings.scenes.items():
        job = jobs[name]
        for actual, expected in zip(job["inputs"], approved.inputs, strict=True):
            pin = pins[expected.path]
            if actual["path"] != pin.path and not (not historical and pin.workshop is not None):
                raise ValueError(f"Body Systems render source changed: {name}/{actual['path']}")
            if actual["sha256"] != pin.sha256:
                raise ValueError(
                    f"Body Systems mesh differs from its issued identity: {name}/{pin.path}"
                )
            if actual["path"] not in verified:
                claim = {"path": actual["path"], "sha256": pin.sha256, "bytes": pin.bytes}
                verify_payload(replay_input(REPO, claim), claim)
                verified.add(actual["path"])
        location = (
            (REPO / approved.receipt.path) if historical else fresh_renders / name / "renders.json"
        )
        record, digest = _read_json(location, approved.receipt.sha256 if historical else None)
        verify_scene_receipt(location.parent, job, record)
        views = {view["id"]: view for view in record["views"]}
        for name_, frames in approved.views.items():
            actual = views[name_]["images"]
            if [frame["file"] for frame in actual] != [frame.file for frame in frames]:
                raise ValueError(f"Body Systems plate differs from its issued view: {name}/{name_}")
            if historical and [frame["sha256"] for frame in actual] != [
                frame.sha256 for frame in frames
            ]:
                raise ValueError(
                    f"Body Systems original PNGs differ from their binding: {name}/{name_}"
                )
        scenes[name] = dict(
            folder=location.parent,
            blender=record["blender"],
            sha256=digest,
            inputs=record["inputs"],
            views=views,
        )
    return scenes, {
        "configSha256": config.sha256,
        "receiptSha256": workshop_digest,
        "maskAuditSha256": audit_digest,
    }


def _display_frames(index, bindings, scenes, deliveries):
    plates = {(plate.system, plate.kind, plate.id): plate for plate in bindings.plates}
    encoded = {}
    frames = {}
    used_views = set()
    for system in index:
        for plate in system["plates"]:
            selected = plates[system["id"], plate["kind"], plate["id"]]
            scene = scenes[selected.scene]
            view = scene["views"][selected.view]
            view_key = (selected.scene, selected.view)
            if view_key not in used_views:
                legend = [[item["label"], item["color"]] for item in view["legend"]]
                if plate["legend"] != legend:
                    raise ValueError(
                        f"Body Systems legend differs from the issued plate: {plate['id']}"
                    )
                used_views.add(view_key)
            if "scale" in plate:
                scale = f"Matched camera width · {view['orthographicScale'] * 100:.1f} cm in model units"
                if plate["scale"] != scale:
                    raise ValueError(
                        f"Body Systems scale differs from the issued plate: {plate['id']}"
                    )
            for frame, capture in zip(plate["frames"], view["images"], strict=True):
                name = frame["path"]
                if name in encoded:
                    continue
                path = repo_file(scene["folder"], capture["file"])
                source = path.read_bytes()
                verify_bytes(
                    source, {"path": str(path), "sha256": capture["sha256"], "bytes": len(source)}
                )
                webp = encode_display_frame(source)
                claim = deliveries.get(name)
                if claim is None or claim["mediaType"] != "image/webp":
                    raise ValueError(f"Body Systems display has no Gallery delivery: {name}")
                verify_bytes(webp, {**claim, "path": name})
                encoded[name] = webp
                frames[name] = {
                    "scene": selected.scene,
                    "view": selected.view,
                    "file": capture["file"],
                    "originalPngSha256": frame["sourceSha256"],
                    "png": {"sha256": capture["sha256"], "bytes": len(source)},
                    "webp": {key: claim[key] for key in ("sha256", "bytes")},
                }
    return encoded, frames


def export(fresh_renders=None, workshop=None, output=None):
    """Check original bindings, or rebuild exactly the issued WebPs from fresh renders."""
    if output is not None and (output.exists() or output.is_symlink()):
        raise ValueError(f"Choose a fresh Body Systems export directory: {output}")
    bindings, _ = read_body_systems(REPO)
    index_path = repo_file(REPO, DISPLAY_INDEX)
    stops_path = repo_file(REPO, REVIEWED_STOPS)
    index, index_digest = _read_json(index_path, bindings.display_index_sha256)
    stops, stops_digest = _read_json(stops_path)
    if stops["displayIndexSha256"] != index_digest:
        raise ValueError("Body Systems reviewed stops differ from the display index")
    scenes, workshop_evidence = _scene_receipts(bindings, workshop, fresh_renders)
    if fresh_renders is None:
        print(f"Verified exact historical Body Systems render receipts for {len(scenes)} scenes.")
        return

    delivery, _ = _read_json(repo_file(REPO, DELIVERY))
    encoded, frames = _display_frames(index, bindings, scenes, assets_by_path(delivery))
    evidence = {
        "schemaVersion": 1,
        "displayIndexSha256": index_digest,
        "reviewedStopsSha256": stops_digest,
        "workshop": workshop_evidence,
        "scenes": {
            name: {
                "receiptSha256": scene["sha256"],
                "blender": scene["blender"],
                "inputs": scene["inputs"],
            }
            for name, scene in scenes.items()
        },
        "frames": frames,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".body-systems-", dir=output.parent) as temporary:
        stage = Path(temporary) / "display"
        stage.mkdir()
        (stage / "index.json").write_bytes(
            verify_bytes(
                index_path.read_bytes(),
                {"path": DISPLAY_INDEX, "sha256": index_digest, "bytes": index_path.stat().st_size},
            )
        )
        (stage / "reviewed-stops.json").write_bytes(
            verify_bytes(
                stops_path.read_bytes(),
                {
                    "path": REVIEWED_STOPS,
                    "sha256": stops_digest,
                    "bytes": stops_path.stat().st_size,
                },
            )
        )
        for name, raw in encoded.items():
            (stage / Path(name).name).write_bytes(raw)
        (stage / "replay-evidence.json").write_text(
            json.dumps(evidence, ensure_ascii=False, indent=2) + "\n"
        )
        if output.exists() or output.is_symlink():
            raise ValueError(f"Body Systems output appeared during export: {output}")
        stage.rename(output)
    print(f"Reconstructed {len(encoded)} exact issued Body Systems WebPs in {output}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--check-replay-bindings",
        action="store_true",
        help="Verify the exact historical receipts and PNGs",
    )
    mode.add_argument(
        "--fresh-renders",
        type=Path,
        help="Directory of regenerated Blender scene receipts and PNGs",
    )
    parser.add_argument(
        "--workshop", type=Path, help="Regenerated Workshop geometry and build receipts"
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Fresh destination for verified display files and replay evidence",
    )
    args = parser.parse_args()
    if args.fresh_renders is not None and (args.workshop is None or args.output is None):
        parser.error("--fresh-renders requires --workshop and --output")
    if args.check_replay_bindings and (args.workshop is not None or args.output is not None):
        parser.error(
            "--check-replay-bindings verifies the original paths without writing an output"
        )
    try:
        export(args.fresh_renders, args.workshop, args.output)
    except (ValueError, OSError, LookupError) as exc:
        parser.exit(1, f"Body Systems replay failed: {exc}\n")


if __name__ == "__main__":
    main()
