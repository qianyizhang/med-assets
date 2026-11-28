"""Replay the measured hand-outline corrections over an exact fetal mesh."""

import argparse
import json
import math
import struct
from hashlib import sha256
from pathlib import Path

HEADER = struct.Struct("<2I")
VERTEX = struct.Struct("<3f")
HERE = Path(__file__).resolve().parent


def apply(raw, patch):
    base = patch["baseline"]
    if len(raw) != base["bytes"] or sha256(raw).hexdigest() != base["sha256"]:
        raise ValueError("The baseline mesh differs from the pinned r01 export")
    nv, nf = HEADER.unpack_from(raw)
    if nf != base["triangles"] or len(raw) != HEADER.size + (nv + nf) * VERTEX.size:
        raise ValueError("Invalid packed mesh")
    output = bytearray(raw)
    seen = set()
    for row in patch["updatedVertices"]:
        index = row["index"]
        if not 0 <= index < nv or index in seen:
            raise ValueError(f"Invalid or repeated vertex index {index}")
        seen.add(index)
        offset = HEADER.size + index * VERTEX.size
        before = VERTEX.unpack_from(raw, offset)
        if tuple(row["from"]) != before:
            raise ValueError(f"Baseline vertex {index} no longer matches the reviewed patch")
        after = tuple(row["to"])
        mm = math.dist(before, after) * patch["millimetresPerUnit"]
        if not math.isfinite(mm) or mm > patch["maxDisplacementMm"]:
            raise ValueError(f"Vertex {index} exceeds the reviewed displacement")
        VERTEX.pack_into(output, offset, *after)
    expected = patch["expected"]
    if len(output) != expected["bytes"] or sha256(output).hexdigest() != expected["sha256"]:
        raise ValueError("The replay did not produce the reviewed r03 export")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="fresh replay directory")
    parser.add_argument(
        "--base-mesh", type=Path, help="exact clean r01 replay instead of the package export"
    )
    args = parser.parse_args()
    patch = json.loads((HERE / "fetus-corrections.json").read_bytes())
    raw = (args.base_mesh or (HERE / patch["baseline"]["path"])).read_bytes()
    corrected = apply(raw, patch)
    args.output.mkdir(parents=True)
    (args.output / "fetus.mesh").write_bytes(corrected)


if __name__ == "__main__":
    main()
