"""Build same-scene teaching mesh trials from pinned GLBs and render clean imports."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(ROOT / "src")]
from cameras import camera_views
from med_assets.mesh_contraction import contract


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--only", action="append", default=[])
    parser.add_argument("--no-render", action="store_true")
    parser.add_argument("--recovered", action="append", default=[], metavar="NAME=PATH")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    rows = json.loads((HERE / "trials.json").read_text())
    selected = [row for row in rows if not args.only or row["name"] in args.only]
    recovered = {}
    for argument in args.recovered:
        name, sep, path = argument.partition("=")
        if not sep or not path:
            parser.error("--recovered requires NAME=PATH")
        recovered[name] = path
    reuse_names = {row["name"] for row in selected if row["plan"] == "reuse"}
    if recovered.keys() - reuse_names:
        parser.error("A recovery path must name a selected owner trial")
    for row in selected:
        if row["name"] in recovered:
            path = Path(recovered[row["name"]]).resolve()
            if not path.is_relative_to(ROOT / ".artifacts"):
                parser.error("A recovered candidate must be in the ignored .artifacts directory")
            row["candidate"]["path"] = str(path.relative_to(ROOT))
    if args.only and set(args.only) != {row["name"] for row in selected}:
        parser.error("Unknown trial name")
    out = args.out.resolve()
    if not out.is_relative_to(ROOT / ".artifacts"):
        parser.error("Choose a new output directory under .artifacts")
    out.mkdir(exist_ok=False, parents=True)
    index = []
    for row in selected:
        folder = out / row["name"]
        folder.mkdir()
        print(f"START {row['name']}", flush=True)
        try:
            result = contract(row, folder, None if args.no_render else camera_views)
            index.append(result)
            print(f"DONE {row['name']}", flush=True)
        except (OSError, ValueError) as error:
            index.append({"name": row["name"], "error": str(error)})
            print(f"FAILED {row['name']}: {error}", flush=True)
        (out / "index.json").write_text(json.dumps(index, indent=2) + "\n")
    if any("error" in row for row in index):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
