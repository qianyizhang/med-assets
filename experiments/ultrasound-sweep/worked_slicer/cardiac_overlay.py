"""Add the registered standalone cardiac exam to a verified Wave 5D player."""

from assetkit.recipe_inputs import load_recipe_asset

import argparse
import mimetypes
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from assetkit.blobs import read_verified
from assetkit.registry import AssetRegistry, RecordExportRef
from assetkit.ultrasound.runtime import RUNTIME_PACKAGE, runtime_file
from med_assets.artifacts import repo_file
from med_assets.copy_tree import copy_tree

from .compose_wave5c import verified_overlay
from .overlay import PREFIX, REPO, STUDY, encoded, replace_once, verify_tree
from .portable import PLAYER
from .verify_wave5c import candidate, fingerprint, read

NAMESPACE = PREFIX + "wave5e/"
EXAM = NAMESPACE + "cardiac/"
STAGE = "5e-2"
PROOF_DIR = Path("verification")
COMPONENT = PROOF_DIR / "stages" / STAGE
OWNERS = {
    name: f"models/cardiac_echo_{name}/asset.record.json"
    for name in ("chambers", "valves", "chest")
}
MODULES = {
    "chamber-motion.mjs": "models/cardiac_echo_chambers/motion.mjs",
    "valve-geometry.mjs": "models/cardiac_echo_valves/valve-geometry.mjs",
    "echo-phase.js": f"{RUNTIME_PACKAGE}/worked_slicer/echo-phase.js",
    "echo-flow.js": f"{RUNTIME_PACKAGE}/worked_slicer/echo-flow.js",
    "mesh-slicer.js": f"{RUNTIME_PACKAGE}/mesh-slicer.js",
}
ORIGINAL_CHECKS = {"cycle", "contact", "measure", "exam", "browser", "measurement-ui"}


def bind_geometry(cardiac):
    registry = AssetRegistry.load_records(REPO, list(OWNERS.values()))
    data = dict(parts={}, chest={}, modules={})
    registered = cardiac / "registered"
    (registered / "meshes").mkdir(parents=True)
    for family, owner in OWNERS.items():
        record = load_recipe_asset(REPO / owner)
        (revision,) = record["revisions"]
        for row in revision["exports"]:
            key = row["id"]
            if key.startswith("as-"):
                continue
            ref = RecordExportRef(
                record=owner, asset=record["assetId"], revision=revision["revisionId"], export=key
            )
            _, bound_revision, export = registry.require_record_export(ref)
            frame = export.frame or bound_revision.frame
            if frame is None or frame.convention != "packed-mesh-mm" or frame.units != "mm":
                raise ValueError(f"{key} needs its native packed cardiac frame")
            if export.sha256 is None or export.bytes is None:
                raise ValueError(f"{key} needs its exact packed payload identity")
            native = read_verified(REPO, export.path, export.sha256, export.bytes)
            binding = dict(sha256=export.sha256, bytes=export.bytes, ref=ref.model_dump())
            if family == "chest":
                file = f"torso/{key}.raw"
                if (cardiac / file).read_bytes() != native:
                    raise ValueError(f"Native torso differs from its governed source: {key}")
                data["chest"][key] = dict(binding, file=file)
            else:
                if key in data["parts"]:
                    raise ValueError(f"Duplicate registered cardiac part: {key}")
                file = f"meshes/{key}.mesh"
                (registered / file).write_bytes(native)
                data["parts"][key] = dict(binding, file=file, referencePhase=0)
    for name, source in MODULES.items():
        copyfile(repo_file(REPO, source), registered / name)
        data["modules"][name] = fingerprint(registered / name)
    index = registered / "geometry-bindings.json"
    index.write_bytes(encoded(data))
    return fingerprint(index)


def link_study(scope, player):
    native = (player / "index.html").read_bytes()
    native = replace_once(native, b"<head>", b'<head>\n    <base href="../" />')
    native = replace_once(native, b'src="study-picker.js"', b'src="wave5e/study-picker.js"')
    (scope / "index.html").write_bytes(native)
    picker = replace_once(
        (player / "study-picker.js").read_bytes(),
        b"location.assign(new URL(examPath, root));",
        (
            b"const destination = picker.value === cardiacId ? root : new URL('../', root);\n"
            b"      location.assign(new URL(examPath, destination));"
        ),
    )
    (scope / "study-picker.js").write_bytes(picker)

    index = scope / "cardiac/index.html"
    cardiac = index.read_bytes()
    for before, after in (
        (b'href="../study.css"', b'href="../../study.css"'),
        (b'src="../abdomen-tours.js"', b'src="../../abdomen-tours.js"'),
        (b'href="../tours/index.html#echo"', b'href="../../worked/tours/index.html#echo"'),
        (b'href="../cases/index.html#echo"', b'href="../../worked/cases/index.html#echo"'),
    ):
        cardiac = replace_once(cardiac, before, after)
    index.write_bytes(cardiac)


def assemble(previous, release, dispatch_path, dispatch_pin, output):
    from assemble_tours import copy_cardiac_study

    from .echo_standalone_runtime import apply_runtime

    if output.exists() or output.is_symlink():
        raise ValueError("Choose a fresh standalone cardiac overlay output")
    if fingerprint(dispatch_path) != dispatch_pin:
        raise ValueError("Cardiac dispatch evidence differs from its independent identity")
    dispatch = read(dispatch_path)
    windows = dispatch["windows"]
    groups = [window["group"] for window in windows.values()]
    if (
        dispatch["isolatedEntry"] != EXAM
        or set(groups) != {"Apical", "Parasternal", "Subcostal", "Suprasternal"}
        or [groups.count(group) for group in ("Parasternal", "Apical", "Subcostal", "Suprasternal")]
        != [7, 5, 4, 1]
    ):
        raise ValueError("Expected the 17 independently scoped cardiac windows")

    receipt, routes, proof = verified_overlay(previous, release)
    if (
        receipt["routeNamespace"] != "wave5d-"
        or "cardiac" in receipt
        or STAGE in receipt.get("stages", {})
    ):
        raise ValueError("Use the accepted Wave 5D overlay as the cardiac predecessor")
    overlay_pin = fingerprint(previous / "overlay-receipt.json")
    verification_pin = fingerprint(previous / PROOF_DIR / "verification.json")

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".cardiac-overlay-", dir=output.parent) as directory:
        stage = Path(directory) / "overlay"
        copy_tree(previous, stage, symlinks=True)
        player = stage / PLAYER
        scope = player / NAMESPACE.removeprefix(PREFIX)
        scope.mkdir()
        copy_cardiac_study(STUDY / "cardiac", scope)
        cardiac = scope / "cardiac"
        native_cardiac = PREFIX + "worked/cardiac/"
        for route, claim in routes.items():
            if not route.startswith(native_cardiac):
                continue
            if fingerprint(cardiac / route.removeprefix(native_cardiac)) != claim["sha256"]:
                raise ValueError(f"Frozen cardiac source has drifted: {route}")
        geometry_pin = bind_geometry(cardiac)
        link_study(scope, player)
        (cardiac / "heart-geometry.js").rename(cardiac / "heart-geometry-source.js")
        copyfile(runtime_file(REPO, "worked_slicer/echo-heart-frame.js"), cardiac / "heart-geometry.js")
        apply_runtime(cardiac)
        torso = cardiac / "torso/torso-view.js"
        runtime = replace_once(torso.read_bytes(), b"'../../vendor/", b"'../../../vendor/")
        torso.write_bytes(replace_once(runtime, b"'../../scene.js'", b"'../../../scene.js'"))

        additions = {}
        for file in sorted(path for path in scope.rglob("*") if path.is_file()):
            relative = file.relative_to(player).as_posix()
            additions[PREFIX + relative] = dict(
                name=file.name,
                bytes=file.stat().st_size,
                sha256=fingerprint(file),
                mediaType=mimetypes.guess_type(relative)[0] or "application/octet-stream",
                immutable=False,
                inline=True,
            )
        for directory_route in (NAMESPACE, EXAM):
            additions[directory_route] = additions[directory_route + "index.html"]
        if routes.keys() & additions.keys():
            raise ValueError("Standalone cardiac attempted to replace a verified route")
        routes.update(additions)
        verify_tree(player, routes)
        raw = encoded(routes)
        (stage / "routes.json").write_bytes(raw)

        component = stage / COMPONENT
        component.mkdir(parents=True)
        copyfile(previous / "overlay-receipt.json", component / "previous-overlay.json")
        (stage / PROOF_DIR / "verification.json").rename(component / "previous-verification.json")
        receipt["visits"] = [
            dict(visit, routeNamespace=visit.get("routeNamespace", receipt["routeNamespace"]))
            for visit in receipt["visits"]
        ]
        receipt["routeNamespace"] = "wave5e-"
        receipt["routesSha256"] = sha256(raw).hexdigest()
        receipt["addedRoutes"] = sorted(set(receipt["addedRoutes"]) | additions.keys())
        receipt["cardiac"] = dict(
            route=EXAM,
            navigationRoute=NAMESPACE,
            views=list(windows),
            governedMeshesSha256=geometry_pin,
            dispatchSha256=dispatch_pin,
        )
        receipt.setdefault("stages", {})[STAGE] = dict(
            previousOverlaySha256=overlay_pin,
            previousVerificationSha256=verification_pin,
            dispatchSha256=dispatch_pin,
        )
        if proof["visits"].keys() != {visit["id"] for visit in receipt["visits"]}:
            raise ValueError("Standalone coverage must preserve the verified Worked visits")
        (stage / "overlay-receipt.json").write_bytes(encoded(receipt))
        if output.exists() or output.is_symlink():
            raise ValueError("Output appeared while assembling the cardiac overlay")
        stage.rename(output)
    return len(additions)


def finish(overlay, release, report_path):
    receipt, _ = candidate(overlay, release)
    component = overlay / COMPONENT
    pins = receipt["stages"][STAGE]
    previous_path = component / "previous-verification.json"
    old = read(previous_path)
    if (
        fingerprint(component / "previous-overlay.json") != pins["previousOverlaySha256"]
        or fingerprint(previous_path) != pins["previousVerificationSha256"]
        or old["overlayReceiptSha256"] != pins["previousOverlaySha256"]
        or old["status"] != "passed"
    ):
        raise ValueError("Standalone cardiac proof requires the exact accepted predecessor")
    report = read(report_path)
    cardiac = receipt["cardiac"]
    profile = report["browser"]
    views = report["views"]
    if (
        report["status"] != "passed"
        or report["route"] != EXAM
        or report["routesSha256"] != receipt["routesSha256"]
        or fingerprint(overlay / PLAYER / "wave5e/cardiac/registered/geometry-bindings.json")
        != cardiac["governedMeshesSha256"]
        or views.keys() != set(cardiac["views"])
        or (profile["chromium"], profile["viewport"], profile["dpr"])
        != ("153.0.8010.12", [1280, 800], 1)
        or set(report["checks"]) != ORIGINAL_CHECKS
        or any(check["status"] != "passed" for check in report["checks"].values())
        or report["controls"] != 9
    ):
        raise ValueError(
            "Standalone cardiac verification does not match the verified candidate and its controls"
        )
    for view, entry in views.items():
        if (
            entry["status"] != "passed"
            or set(entry["timing"]) != {"grayscale", "overlay"}
            or any(
                not 0 <= row["p95"] <= 16 or not row["p95"] <= row["max"] <= 33
                for row in entry["timing"].values()
            )
        ):
            raise ValueError(f"Standalone cardiac idle timing or view verification failed: {view}")

    destination = overlay / PROOF_DIR / "cardiac-verification.json"
    copyfile(report_path, destination)
    proof = dict(
        old,
        overlayReceiptSha256=fingerprint(overlay / "overlay-receipt.json"),
        stages=receipt["stages"],
        controls=max(old["controls"], report["controls"]),
        cardiac=dict(route=EXAM, views=len(views), reportSha256=fingerprint(destination)),
    )
    (overlay / PROOF_DIR / "verification.json").write_bytes(encoded(proof))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("assemble")
    build.add_argument("previous", type=Path)
    build.add_argument("--release", required=True, type=Path)
    build.add_argument("--dispatch", required=True, type=Path)
    build.add_argument("--dispatch-sha256", required=True)
    build.add_argument("--output", required=True, type=Path)
    completed = commands.add_parser("finish")
    completed.add_argument("overlay", type=Path)
    completed.add_argument("--release", required=True, type=Path)
    completed.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "assemble":
        routes = assemble(
            args.previous, args.release, args.dispatch, args.dispatch_sha256, args.output
        )
        print(f"Added {routes} isolated cardiac routes to the verified Wave 5D overlay")
    else:
        finish(args.overlay, args.release, args.report)


if __name__ == "__main__":
    main()
