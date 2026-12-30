"""Rebuild the molecular teaching geometry from pinned, hydrated deposits."""

import argparse
import gzip
import hashlib
import json
import os
import subprocess
from pathlib import Path

from assetkit.blobs import read_verified
from med_assets.artifacts import unique_keys

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "source"
RECIPES = HERE / "recipes"


def verify_inputs(source: Path = SOURCE) -> dict[str, str]:
    assets = json.loads((HERE / "asset.record.json").read_bytes(), object_pairs_hook=unique_keys)[
        "assets"
    ]
    outputs = {}
    for asset in assets:
        revision = next(r for r in asset["revisions"] if r["revisionId"] == "r01")
        for row in asset["sources"]:
            if "path" not in row:
                continue
            # Bio OS reads this deposit directly, even during an off-tree replay.
            name = Path(row["path"]).relative_to("source").as_posix()
            folder = SOURCE if name == "2DN1.pdb" else source
            read_verified(folder, name, row["sha256"], row["bytes"])
        for row in [revision["recipeEvidence"], *asset.get("artifacts", ())]:
            if "path" in row:
                read_verified(HERE, row["path"], row["sha256"], row["bytes"])
        for export in revision["exports"]:
            path = export["localPath"]
            name = Path(path).name.removesuffix(".gz")
            if name in outputs:
                raise ValueError(f"Conflicting output name: {name}")
            identity = export["sha256"]
            if path.endswith(".gz"):
                # Compare the recipe's JSON independently of gzip implementations.
                packed = read_verified(HERE, path, identity, export["bytes"])
                identity = hashlib.sha256(gzip.decompress(packed)).hexdigest()
            outputs[name] = identity
    return outputs


def check_groups(code: str, mapping: dict, ids: list[int]) -> None:
    head, rotor = mapping["head"], mapping["rotor"]
    ring, inhibitor = mapping["ring"], mapping["inhibitor"]
    # Entity numbers from the two deposited polymer tables. The order
    # of the alpha and beta groups determines the three catalytic markers.
    subunits, shaft, blades = {
        "6FKF": ([1, 2], {3, 9}, 14),
        "6ZPO": ([2, 3], {4, 5, 6}, 8),
    }[code]
    if (
        head != subunits
        or any(ids.count(n) != 3 for n in head)
        or ring != 8
        or ids.count(ring) != blades
        or set(rotor) != shaft | {ring}
        or len(set(rotor)) != len(rotor)
        or any(ids.count(n) != 1 for n in shaft)
    ):
        raise ValueError(f"Review changed rotary groups in {code}")
    if inhibitor != {"6FKF": None, "6ZPO": 7}[code] or (
        inhibitor is not None and (ids.count(inhibitor) != 1 or inhibitor in head + rotor)
    ):
        raise ValueError(f"Review inhibitor in {code}")


def rebuild(output: Path, offline: bool, source: Path = SOURCE) -> None:
    if not __debug__:
        raise ValueError("Run with Python assertions enabled")
    expected = verify_inputs(source)
    output.mkdir()
    subprocess.run(["node", RECIPES / "traces.mjs", source, output], check=True)
    for program, deposit, target in (
        ("core", "2CV5.pdb.gz", "nucleosome.json"),
        ("crystal", "1BNA.cif.gz", "1bna.json"),
        ("clock", "1TF7.pdb", "1tf7.json"),
    ):
        subprocess.run(
            ["node", RECIPES / f"{program}.mjs", source / deposit, output / target], check=True
        )
    # Keep the numerical environments that produced the two series distinct.
    for program in ("expression", "surfaces", "motor", "fork", "oxygenated", "metabolism"):
        requirements = "metabolism.txt" if program == "metabolism" else "cell.txt"
        subprocess.run(
            [
                "uv",
                "run",
                *(["--offline"] if offline else []),
                "--no-project",
                "--python",
                "3.12",
                "--with-requirements",
                RECIPES / requirements,
                "python",
                "-B",
                RECIPES / f"{program}.py",
            ],
            cwd=output,
            env={**os.environ, "MED_ASSETS_REPLAY_DEPOSITS": str(source)},
            check=True,
        )
    # The grouping and illustrative origin are authored data, not PDB output.
    spec = (HERE / "exports/r01/synthase.json").read_bytes()
    groups = json.loads(spec)
    if groups.keys() != {"6ZPO", "6FKF"}:
        raise ValueError("Expected bovine and spinach mappings")
    for code, mapping in groups.items():
        traces = json.loads((output / f"{code}.json").read_bytes())["traces"]
        check_groups(code, mapping, [number for number, runs in traces if runs])
    (output / "synthase.json").write_bytes(spec)
    actual = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in output.iterdir()}
    mismatches = sorted(
        k for k in actual.keys() | expected.keys() if actual.get(k) != expected.get(k)
    )
    if mismatches:
        raise ValueError(f"Review changed molecular exports: {', '.join(mismatches)}")
    print(
        f"Reproduced {len(actual) - 1} structural inputs and checked the authored ATP synthase groups."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, required=True, help="Fresh directory for the outputs"
    )
    parser.add_argument(
        "--offline", action="store_true", help="Only use cached Python dependencies"
    )
    parser.add_argument(
        "--deposits", type=Path, default=SOURCE,
        help="Verified local source directory for the 34 replay deposits. 2DN1 stays in the checkout.",
    )
    args = parser.parse_args()
    rebuild(args.output.absolute(), args.offline, args.deposits.absolute())
