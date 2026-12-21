"""Evaluate the frozen scientific measurements only on their exact mounted inputs."""

from pathlib import Path

from med_assets.artifacts import repo_file

from .captures import CaptureStore
from .ledger import Row, digest, read

CCA = "carotid-normal--right-cca-gray"
STONE = "abdomen-gallstones"
RENAL = "abdomen-renal-obstruction--renal-right-hydro"
PILOTS = {
    CCA: ("right-cca", "right-jugular"),
    STONE: ("biliary-wall", "biliary-lumen", "calculus-decubitus"),
    RENAL: ("right-kidney", "right-collecting"),
}
# Audited defaultConsole and shared draw path. Only the governed calculus
# patch and obstruction variant are selected. No analytic or override layer.
RENDERER = "632831074c6e0e259112a4b654b729ca49a1b02ea5d72fd8df198a36027c1bb9"


def verifier_digest(inputs: Path) -> str:
    """Hash the measurement sources without importing or executing the input checkout."""
    root = inputs / "experiments/ultrasound-sweep/volumetric"
    return digest(
        {
            name: digest(repo_file(root, name).read_bytes())
            for name in (
                "realism/pilot_evidence.py",
                "realism/metrics.py",
                "realism/boundary.py",
                "realism/qualification_sweep.py",
                "realism/capture.mjs",
                "bake_regional_volumes.py",
                "acquisitions.py",
                "regional_inputs.py",
                "crossings.c",
            )
        }
        | {"topology": digest((Path(__file__).parents[1] / "slicer_topology.py").read_bytes())}
    )


def check_frames(plan: Row, receipt: Row, report: Row) -> None:
    """Bind each measured neighbor to the planned frame, including the return cut."""
    frames = receipt["frames"]
    keys = [f"{trial['id']}_{trial['arm']}" for trial in plan["trials"]]
    if (
        plan["bundle"] != receipt["bundle"]
        or len(keys) != len(frames)
        or set(keys) != frames.keys()
        or any(set(f["files"]) != {"png", "overlay.png", "labels"} for f in frames.values())
    ):
        raise ValueError("Incomplete or repeated pilot frame")
    for view, entry in report.items():
        cuts = entry["cuts"]
        arms = ("minus2", "minus", "center", "plus", "plus2")
        if len(cuts) != len(arms) or any(
            frames.get(f"{view}_{arm}", {}).get("files") != cut["files"]
            for arm, cut in zip(arms, cuts, strict=True)
        ):
            raise ValueError("Mismatched spatial frame")
        if frames.get(view + "_restore", {}).get("files") != cuts[2]["files"]:
            raise ValueError("Pilot did not return to the center frame")


def load_proofs(inputs: Path, store: CaptureStore, paths: dict[str, Path]) -> Row:
    pins = store.candidate
    if not pins:
        return {}
    root = store.root.parent
    if (
        not store.ledger_pin
        or pins["files"].get("captures/captures.ndjson") != store.ledger_pin
        or store.bundle != pins["bundle"]
        or store.renderer != pins["renderer"]
        or verifier_digest(inputs) != pins["verifier"]
    ):
        raise ValueError("Stale candidate selection or verifier")
    required = {
        "matched-plan/plan.json",
        "matched/receipt.json",
        "pilot-measurements.json",
        "checked/browser.json",
        "physics.json",
        "captures/captures.ndjson",
    }
    if pins["files"].keys() != required:
        raise ValueError("Incomplete candidate file set")
    documents = {}
    for name, pin in pins["files"].items():
        raw = repo_file(root, name).read_bytes()
        if digest(raw) != pin:
            raise ValueError(f"Changed candidate input {name}")
        if name in ("matched-plan/plan.json", "matched/receipt.json", "pilot-measurements.json"):
            documents[name] = read(raw)
    if digest(repo_file(root, "bundle/manifest.json").read_bytes()) != store.bundle:
        raise ValueError("Candidate volume changed")
    report = documents["pilot-measurements.json"]
    receipt = documents["matched/receipt.json"]
    if (
        set(report) != set(PILOTS)
        or receipt["bundle"] != store.bundle
        or receipt["renderer"] != store.renderer
        or receipt["plan"] != pins["files"]["matched-plan/plan.json"]
        or receipt["errors"]
    ):
        raise ValueError("Mismatched pilot evidence")
    check_frames(documents["matched-plan/plan.json"], receipt, report)
    overlays = {}
    for name in {
        frame["stem"] + suffix
        for frame in receipt["frames"].values()
        for suffix in (".bin", ".json")
    } | {"abdomen-s1233/calculus-supine.patch.bin", "abdomen-s1233/calculus-supine.patch.json"}:
        region = store.regions[name.split("/")[0]]
        if (
            digest(repo_file(root, "bundle/" + name).read_bytes())
            != region["payloads"][name]["sha256"]
        ):
            raise ValueError("Changed comparison field")
    for key, frame in receipt["frames"].items():
        for ext, pin in frame["files"].items():
            name = key + "." + ext + (".gz" if ext == "labels" else "")
            path = repo_file(root, "matched/" + name)
            if digest(path.read_bytes()) != pin:
                raise ValueError("Changed pilot frame " + name)
            if ext == "overlay.png" and key.endswith("_center"):
                overlays[pin] = path
    renderer = Path(__file__).resolve().parents[4] / "packages/ultrasound-runtime/volumetric"
    source = digest("".join(digest(p.read_bytes()) for p in sorted(renderer.glob("*.js"))).encode())
    for view, entry in report.items():
        entry["frame"] = receipt["frames"][view + "_center"]
        entry["source"] = source
        entry["verifier"] = pins["verifier"]
        entry["controlsPin"] = digest(
            {
                k: v
                for k, v in receipt["frames"].items()
                if k.startswith(view + "_")
                or (view == STONE and k.endswith("_supine"))
                or (view == RENAL and k.endswith(("_normal", "hydro-trans_intact")))
            }
        )
    paths.update(overlays)
    return report


def visible(view: str, cut: Row) -> bool:
    samples = cut["samples"]
    if view == CCA:
        return (
            cut["displayedLumina"] == cut["nativeLumina"] == 2
            and len(cut["margins"]) == 2
            and min(cut["margins"]) > 0
            and cut["columns"] > 0
            and cut["wallContrast"] > 0
            and samples.get("3", 0) > 0
        )
    if view == STONE:
        return (
            all(samples.get(k, 0) > 0 for k in ("10", "11", "16"))
            and cut["stone"]["shadowDrop"] > 0
            and cut["stone"]["bright"] > cut["stone"]["bileMedian"]
            and cut["stone"]["rays"] > 0
        )
    return (
        view == RENAL
        and samples.get("14", 0) > 0
        and cut.get("fluidSpan", 0) > cut.get("kidneySpan", 0) / 3
        and cut.get("parenchymaContrast", 0) > 0
    )


def controls(view: str, measurements: Row) -> bool:
    control = measurements["controls"]
    center = measurements["cuts"][2]
    if view == CCA:
        return len(control["tilt"]) == 2 and all(
            n < center["samples"].get("12", 0) for n in control["tilt"]
        )
    if view == STONE:
        before = control["supine"]
        return (
            control["off"] == 0
            and before.get("shadowDrop", 0) > 0
            and before["bright"] > before["bileMedian"]
            and before["rays"] > 0
            and abs(before["x"] - center["stone"]["x"]) > 1
            and control["supineParts"]["calculus-supine"]["localized"] > 0
        )
    return view == RENAL and control["normal"] == 0 and control["transverse"] > 0


def verify(store: CaptureStore, view: str, capture: Row, data: Row, requirements: list[Row]) -> Row:
    from med_assets.ultrasound.slicer_topology import validate_closed_slicer_mesh

    f = data["frame"]
    settings = capture["settings"]
    preset = store.presets[view]
    region = store.regions[preset["regionId"]]
    field = next((v for v in region["variants"] if v["id"] == settings.get("variantId")), region)
    root = store.root.parent / "bundle"
    if (
        capture["bundle"] != store.bundle
        or capture["renderer"] != store.renderer
        or capture["scan"] != f["files"]["png"]
        or capture["phase"] != f.get("phase")
        or f["stem"] != field["volumeStem"]
        or f["patch"] != settings.get("patchId")
        or any(f[k] != settings[k] for k in ("seed", "console", "pose", "windowMm"))
    ):
        raise ValueError("Mismatched acquisition")
    for name, pin in capture["anatomy"].items():
        if digest(repo_file(root, name).read_bytes()) != pin:
            raise ValueError("Changed acoustic volume or contact surface")
    slicing = set(data["parts"]) == set(PILOTS[view])
    registered = preset["registration"]
    for role, part in data["parts"].items():
        name = next(m["path"] for m in field["displayMeshes"] if m["role"] == role)
        raw = repo_file(root, name).read_bytes()
        if digest(raw) != part["mesh"] or part["source"] != registered["regionalSourceParts"][role]:
            raise ValueError("Changed slicer geometry")
        validate_closed_slicer_mesh(raw, name)
        slicing &= part["localized"] > 0
    for use in requirements:
        if use["role"] == "Worked":
            slicing &= data["parts"].get(use["local"], {}).get("source") == use["identity"]
    if view == STONE:
        supine = data["controls"]["supineParts"]["calculus-supine"]
        name = next(m["path"] for m in field["displayMeshes"] if m["role"] == "calculus-supine")
        raw = repo_file(root, name).read_bytes()
        if digest(raw) != supine["mesh"]:
            raise ValueError("Changed supine control")
        validate_closed_slicer_mesh(raw, name)
    cuts = data["cuts"]
    if [c["offset"] for c in cuts] != [-1, -0.5, 0, 0.5, 1] or cuts[2]["files"] != f["files"]:
        raise ValueError("Incomplete spatial evidence")
    contact = all(
        c["contactMm"] is not None
        and abs(c["contactMm"]) <= registered["contactToleranceMm"]
        and 0 < c["aperture"] <= 1
        and 0 <= c["seatMm"] <= 16
        for c in cuts
    )
    contact = contact and visible(view, cuts[2]) and controls(view, data)
    neighbors = all(visible(view, c) for c in cuts)
    linear = view == CCA
    standard = dict(
        mode=0,
        frequency=12 if linear else 4,
        gain=-0.5 if linear else -15,
        dynamicRange=47,
        tgc=11.52 if linear else 3.84,
        speckleMix=0.86 if linear else 0.92,
        elevation=6.4,
    )
    calibration = (
        store.renderer == data["source"] == RENDERER
        and f["console"] == standard
        and f["patch"] == ("calculus-decubitus" if view == STONE else None)
        and settings.get("variantId") == ("obstruction" if view == RENAL else None)
        and not settings.get("analytic")
    )
    cue = {
        CCA: "Separate native and displayed lumina, tilt and return",
        STONE: "Stone and downstream shadow in both positions, calculus-off control",
        RENAL: "Connected fluid, transverse section and matched normal kidney",
    }[view]
    results = {
        "slicing": (
            slicing,
            "Closed registered meshes with material support · " + ", ".join(data["parts"]),
        ),
        "contact": (
            contact,
            f"{cue} · minimum coupled aperture {min(c['aperture'] for c in cuts):.1%}",
        ),
        "neighbors": (
            neighbors,
            "Five fixed-phase cuts from −1 to +1 mm · "
            + {
                CCA: "two native and displayed lumina",
                STONE: "bright focus with same-ray shadow",
                RENAL: "connected fluid span with darker signal than cortex",
            }[view],
        ),
        "calibration": (
            calibration,
            f"Audited Standard console · {f['patch'] or settings.get('variantId') or 'base'} · {store.renderer[:12]}",
        ),
    }
    return {
        key: ("PARTIAL" if ok else "FAIL", ("Verified · " if ok else "Failed · ") + note)
        for key, (ok, note) in results.items()
    }
