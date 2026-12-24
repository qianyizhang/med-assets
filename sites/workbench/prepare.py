"""Prepare only the local inputs needed to inspect a qualification snapshot."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from med_assets.artifacts import POINTER_PREFIX, repo_file
from med_assets.ultrasound.qualification.assembly import assemble
from med_assets.ultrasound.qualification.inputs import OWNER, lesson_files
from med_assets.ultrasound.qualification.report import qualify
from sites.workbench.baseline import open_baseline
from sites.workbench.regional_player import REPO, VIEWER, viewer_files


def validate_inputs(inputs: Path, baseline: Path | None) -> None:
    store = media = None
    if baseline:
        _, store, media = open_baseline(inputs, baseline)
    snapshot, _ = assemble(REPO, inputs, store, media)
    report = qualify(snapshot)
    for view in report["views"]:
        for item in view["media"]:
            if item["kind"] == "overlay" and item["state"] != "verified":
                raise ValueError(f"Invalid target overlay for {view['viewId']}")


def prepare(source: Path, output: Path, baseline: Path | None = None) -> int:
    """Install a new, private input directory only after the staged files pass replay."""
    if output.exists() or output.is_symlink():
        raise ValueError("Choose a new output directory")
    source = source.resolve(strict=True)
    files = lesson_files(source, baseline=baseline is not None)
    viewer = viewer_files(source / VIEWER)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / "inputs"
        staged.mkdir(mode=0o700)
        for name in sorted(files):
            path = repo_file(source, name.as_posix())
            if name == OWNER / "rulings.ndjson" and path.stat().st_nlink != 1:
                raise ValueError("Ruling history must be an independent file")
            raw = path.read_bytes()
            if raw.startswith(POINTER_PREFIX):
                raise ValueError(f"Unresolved input pointer: {name}")
            dest = staged / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(raw)
        for relative, data in viewer.items():
            dest = staged / VIEWER / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)

        validate_inputs(staged, baseline)
        if output.exists() or output.is_symlink():
            raise ValueError("Output appeared during preparation")
        staged.rename(output)
    return len(files) + len(viewer)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True, help="Trusted local lesson checkout")
    parser.add_argument("--output", type=Path, required=True, help="New private directory")
    parser.add_argument(
        "--baseline",
        type=Path,
        help="Include the adopted baseline's local decisions and verifier inputs",
    )
    args = parser.parse_args()
    try:
        count = prepare(args.inputs, args.output, args.baseline)
    except (ValueError, OSError, KeyError, RuntimeError) as error:
        parser.error(str(error))
    print(f"Prepared {count} local files in {args.output}")


if __name__ == "__main__":
    main()
