"""Rebuild the Q12 feet display mesh from the exact authored gestational source."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from gestational_anatomy import Gestation
from prepare_scenes import mesh_bytes
from q10_rebuild import replay
from repair_feet import identity, repair

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    inputs = json.loads((HERE / "inputs.json").read_bytes())
    for name, expected in inputs["recipeFiles"].items():
        if identity((HERE / name).read_bytes()) != expected:
            raise ValueError(f"Feet recipe input differs: {name}")
    repair_plan = json.loads((HERE / "repair-plan.json").read_bytes())
    stock = mesh_bytes(*Gestation("mid").mesh("feet"))
    with TemporaryDirectory() as scratch:
        source = Path(scratch) / "q10"
        replay(REPO, HERE / "q10/plan.json", source)
        body = repair(
            (source / "feet.mesh").read_bytes(),
            stock,
            (HERE / "q10/guard-faces.txt").read_bytes(),
            repair_plan,
        )
    if identity(body) != inputs["output"]:
        raise ValueError("Q12 packed feet bytes differ from the declared identity")
    args.output.mkdir(parents=True)
    (args.output / "feet.mesh").write_bytes(body)
    print(identity(body), flush=True)


if __name__ == "__main__":
    main()
