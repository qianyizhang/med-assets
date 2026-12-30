from pathlib import Path
import hashlib
import json

R = Path(__file__).parent
proj = json.loads((R / "projection.json").read_text())
name = "Thoracic duct — left venous angle"
binding = {}
for view, y, h in [("overview", 205, 810), ("detail", 1180, 630)]:
    obj = proj["views"][view]["objects"][name]
    v = obj["vertices"]
    assert len(v) == 40 and len(obj["triangles"]) == 76
    centers = [[sum(v[i + j][k] for j in range(8)) / 8 for k in range(2)] for i in range(0, 40, 8)]
    old = proj["views"][view]["camera"]["anchors"]
    for idx, key in [(0, "lower"), (-1, "upper")]:
        assert (
            max(abs(centers[idx][0] - old[key][0]), abs(centers[idx][1] - (1 - old[key][1]))) < 1e-6
        )
    points = [[800 + x * 648, y + z * h] for x, z in centers]
    binding[view] = {
        "ring_centers_normalized": centers,
        "panel_points": points,
        "lower_to_upper_cap": True,
        "triangles": 76,
        "rings": 5,
        "ring_vertices": 8,
    }
hashes = {
    lang: hashlib.sha256((R / f"comparison-{lang}.png").read_bytes()).hexdigest()
    for lang in ("en", "zh")
}
(R / "projection-binding.json").write_text(
    json.dumps(
        {
            "input_plate_sha256": hashes,
            "source_scene_sha256": proj["source_sha256"],
            "selected_source_name": name,
            "source_object_count": 7,
            "total_triangles": 372,
            "selected_projection": binding,
            "semantics": "Illustrative lower-to-upper direction only; cap is model limit, not verified venous junction or lumen. Other six paths static.",
        },
        indent=2,
    )
)
