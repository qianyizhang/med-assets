"""Replay a half-face Blender collapse trial on the exact Wave 4 consumer meshes."""

import argparse
import json
import struct
import sys
from hashlib import sha256
from pathlib import Path

import bpy
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if bpy.app.build_hash != b"fab76e95306d":
        parser.error("Use the pinned Blender build fab76e95306d")
    args.destination.mkdir(parents=True)
    seen = set()
    repo = Path(__file__).resolve().parents[4]
    cases = repo / "experiments/ultrasound-sweep/cases"
    for consumer in sorted(cases.glob("*/consumer.json")):
        for row in json.loads(consumer.read_text())["consumers"]:
            if row.get("presentation") != "pathology-companion":
                continue
            for pin in row["pins"]:
                record = json.loads((repo / pin["record"]).read_text())
                revision = next(
                    r for r in record["revisions"] if r["revisionId"] == pin["revision"]
                )
                export = next(e for e in revision["exports"] if e["id"] == pin["export"])
                raw = (repo / export["path"]).read_bytes()
                digest = sha256(raw).hexdigest()
                if not digest == export["sha256"] == pin["sha256"]:
                    raise ValueError(f"Mesh differs from its exact export: {export['path']}")
                path = args.destination / f"{digest}.mesh"
                if digest in seen:
                    continue
                seen.add(digest)
                nv, nf = struct.unpack_from("<II", raw)
                points = np.frombuffer(raw, "<f4", count=3 * nv, offset=8).reshape(-1, 3)
                faces = np.frombuffer(raw, "<u4", offset=8 + nv * 12).reshape(nf, 3)
                mesh = bpy.data.meshes.new("Original")
                mesh.from_pydata(points.tolist(), [], faces.tolist())
                obj = bpy.data.objects.new("Trial", mesh)
                bpy.context.collection.objects.link(obj)
                modifier = obj.modifiers.new("Half as many faces", "DECIMATE")
                modifier.ratio = 0.5
                result = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
                vertices = np.array([tuple(v.co) for v in result.vertices], dtype="<f4")
                triangles = np.array([tuple(f.vertices) for f in result.polygons], dtype="<u4")
                path.write_bytes(
                    struct.pack("<II", len(vertices), len(triangles))
                    + vertices.tobytes()
                    + triangles.tobytes()
                )
                bpy.data.objects.remove(obj, do_unlink=True)
                bpy.data.meshes.remove(mesh)


if __name__ == "__main__":
    main()
