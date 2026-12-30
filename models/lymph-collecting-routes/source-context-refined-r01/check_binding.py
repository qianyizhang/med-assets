from pathlib import Path
import hashlib
import json

if not __debug__:
    raise SystemExit("FAIL: optimized Python unsupported")

P = Path(__file__).parent
b = json.loads((P / "projection-binding.json").read_text())
assert b["selected_source_name"] == "Thoracic duct — left venous angle"
expected = {
    "en": "0f7bc051b5fa7f45c8a393a1b2374dfffd571447e1f51e6fe490c43ad2620b9f",
    "zh": "21d4a691d541ecd7c795aa84abf88fe2a57d3b7597946789a80ede4890378e0a",
}
assert b["input_plate_sha256"] == expected
for lang, digest in expected.items():
    assert hashlib.sha256((P / f"comparison-{lang}.png").read_bytes()).hexdigest() == digest
projection = json.loads((P / "projection.json").read_text())
assert (
    projection["source_sha256"]
    == b["source_scene_sha256"]
    == "5f7947838971b88f2c29e992290086e21169eee2c72bb5394948e72aee4bad25"
)
assert set(projection["views"]) == set(b["selected_projection"]) == {"overview", "detail"}
for view, y, hgt in [("overview", 205, 810), ("detail", 1180, 630)]:
    obj = projection["views"][view]["objects"][b["selected_source_name"]]
    vs = obj["vertices"]
    assert len(vs) == 40 and len(obj["triangles"]) == 76
    centers = [[sum(vs[i + j][k] for j in range(8)) / 8 for k in range(2)] for i in range(0, 40, 8)]
    assert centers == b["selected_projection"][view]["ring_centers_normalized"]
    assert [[800 + x * 648, y + z * hgt] for x, z in centers] == b["selected_projection"][view][
        "panel_points"
    ]

    proof = b["selected_projection"][view]
    assert proof["lower_to_upper_cap"] is True
    assert centers[0][1] > centers[-1][1]
    anchors = projection["views"][view]["camera"]["anchors"]
    for point, cap in [(centers[0], "lower"), (centers[-1], "upper")]:
        x, y = anchors[cap][:2]
        assert max(abs(point[0] - x), abs(point[1] - (1 - y))) < 1e-6
    assert proof["rings"] == 5 and proof["ring_vertices"] == 8 and proof["triangles"] == 76
assert b["source_object_count"] == 7 and b["total_triangles"] == 372
print("PASS both accepted plate hashes and two five-ring projections with matching cap anchors")
