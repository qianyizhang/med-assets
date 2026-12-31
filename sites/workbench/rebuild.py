"""Rebuild the selected private Guides study from authored inputs and fresh Scanner frames."""

import argparse
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from med_assets.artifacts import repo_file, verify_bytes
from med_assets.ultrasound.ledger import digest, read
from sites.workbench.delivery import __main__ as delivery
from sites.workbench.recovery import members, supporting_files
from sites.workbench.regional_player import REPO, SELECTION
from sites.workbench.volumetric import RegionalBundle, keyed

HERE = Path(__file__).resolve().parent
# The v1.0.1 recipe preserves insertion order, including the original order of
# bytes and sha256 in each empty capture slot. Both affect the issued seal.
RECIPE = "e528f1b37bfdb4eefccd9556f7978c3c0685997a0aa8d0c772c02d7132208bfb"


def pretty(doc: dict) -> bytes:
    return (json.dumps(doc, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def capture_path(preset: dict) -> str:
    return f"{preset['regionId']}/fidelity-captures/{preset['id']}.png"


def write(root: Path, name: str, data: bytes):
    target = repo_file(root, name, exists=False)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(data)


def export_inputs(data: Path, output: Path):
    """Optional one-time extraction from a verified installation for independent rebuilds."""
    manifest = read(repo_file(data, "study/manifest.json").read_bytes())
    regions = keyed(manifest["regions"])
    for preset in manifest["presets"]:
        path = capture_path(preset)
        if preset.pop("capture")["path"] != path:
            raise ValueError("Unexpected saved image path")
        claims = regions[preset["regionId"]]["payloads"]
        claims[path] = dict.fromkeys(claims[path])
    recipe = pretty(manifest)
    if digest(recipe) != RECIPE:
        raise ValueError("Unexpected Guides source recipe")
    write(output, "recipe.json", recipe)
    for name, file in members(data, data / "builds"):
        if (
            name.startswith("builds/")
            or name == "study/manifest.json"
            or "/fidelity-captures/" in name
        ):
            continue
        write(output, name, file.read_bytes())


def prepare(source: Path, data: Path) -> dict:
    raw = repo_file(source, "recipe.json").read_bytes()
    if digest(raw) != RECIPE:
        raise ValueError("Changed Guides source recipe")
    recipe = read(raw)
    draft = read(raw)
    for region in draft["regions"]:
        fields = {k: v for k, v in region["payloads"].items() if not k.endswith(".png")}
        region["payloads"] = fields
        for name, claim in fields.items():
            payload = repo_file(source, "study/" + name).read_bytes()
            write(data, "study/" + name, verify_bytes(payload, dict(claim, path=name)))
    write(data, "study/manifest.json", pretty(draft))
    return recipe


def seal(recipe: dict, source: Path, study: Path, scans: Path):
    draft = RegionalBundle(study)
    receipt = read(repo_file(scans, "browser.json").read_bytes())
    if (
        receipt["bundle"] != draft.digest
        or receipt["renderer"] != SELECTION["renderer"]
        or receipt["captures"].keys() != draft.presets.keys()
    ):
        raise ValueError("Capture every saved preset on the prepared study and renderer")
    regions = keyed(recipe["regions"])
    for index, preset in enumerate(recipe["presets"]):
        key = preset["id"]
        raw = repo_file(scans, key + ".png").read_bytes()
        pin = digest(raw)
        if pin != receipt["captures"][key]:
            raise ValueError(f"Changed browser frame for {key}")
        name = capture_path(preset)
        claim = regions[preset["regionId"]]["payloads"][name]
        claim.update(sha256=pin, bytes=len(raw))
        recipe["presets"][index] = {"capture": {"path": name, "sha256": pin}, **preset}
        write(study, name, raw)
    for region in recipe["regions"]:
        for path, claim in region["payloads"].items():
            if "/prior/" in path:
                raw = repo_file(source, "study/" + path).read_bytes()
                write(study, path, verify_bytes(raw, dict(claim, path=path)))
    sealed = pretty(recipe)
    if digest(sealed) != SELECTION["cardiac"]:
        raise ValueError("Fresh scans differ from the issued study. Check browser and renderer")
    (study / "manifest.json").write_bytes(sealed)


def build(source: Path, root: Path):
    data = root / "v1"
    recipe = prepare(source, data)
    for name, file in supporting_files(source, recipe["presets"]):
        write(data, name, file.read_bytes())
    build_dir = data / "builds"
    subprocess.run(
        [REPO / "node_modules/.bin/vite", "build", "--outDir", build_dir],
        cwd=HERE / "guides",
        check=True,
    )
    # Scanner mounts only the draft and viewer. Add prior controls after capture.
    scans = root / "frames"
    subprocess.run(
        ["node", HERE / "tests/capture-volume.mjs", "--data", data, scans],
        check=True,
    )
    seal(recipe, source, data / "study", scans)
    # Check both players and every private reference before the smaller public build.
    list(members(data, build_dir))
    report = delivery.build(data, root / "selected", media="selected")
    print(json.dumps(dict(report, study=SELECTION["cardiac"])))


def run(source: Path, output: Path, *, export: bool = False):
    source = source.resolve(strict=True)
    output = output.absolute()
    if output.exists() or output.resolve() != output or output.is_relative_to(source):
        raise ValueError("Use a fresh, unlinked output directory outside the source")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "result"
        staged.mkdir(mode=0o700)
        (export_inputs if export else build)(source, staged)
        if output.exists() or output.is_symlink():
            raise ValueError("Destination appeared during rebuild")
        staged.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--export-inputs", action="store_true", help=export_inputs.__doc__)
    args = parser.parse_args()
    run(args.source, args.output, export=args.export_inputs)
