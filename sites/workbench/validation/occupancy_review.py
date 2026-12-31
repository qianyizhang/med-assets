"""Package the verified measurements and original simulator captures for local inspection."""

import base64
import csv
import hashlib
import json
from pathlib import Path

from sites.workbench.volumetric import RegionalBundle


def coverage(report: dict, path: Path):
    """Keep zero-hit acquisitions in the retest inventory of each detected pair."""
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "region",
                "configuration",
                "left",
                "right",
                "left_sha256",
                "right_sha256",
                "volume_mm3",
                "shared_cells",
                "preset_or_plane",
                "positions",
                "center_positions",
                "sides_only_positions",
            ]
        )
        for key, region in report["regions"].items():
            for row in region["contacts"]:
                sources = [region["parts"][k]["sha256"] for k in row["parts"]]
                for case, item in row["uses"].items():
                    for view, n in region["cases"][case]["scans"].items():
                        hits = item["exposure"].get(view, {})
                        writer.writerow(
                            [
                                key,
                                case,
                                *row["roles"],
                                *sources,
                                row["solid"]["mm3"],
                                row["native"]["cells"],
                                view,
                                n,
                                *[
                                    " ".join(map(str, hits.get(kind, ())))
                                    for kind in ("center", "sidesOnly")
                                ],
                            ]
                        )


def render(study: RegionalBundle, data: bytes, output: Path):
    report = json.loads(data)
    if report["study"] != study.digest:
        raise ValueError("Report and acquisition study differ")
    template = Path(__file__).with_name("occupancy-review.html").read_text()
    script = Path(__file__).with_name("occupancy-review.js").read_text()
    images = {}
    for region, item in report["regions"].items():
        raw = study.read(item["example"]["capture"]["path"])
        images[region] = base64.b64encode(raw).decode("ascii")
    # No external fetches. A modified display name must never terminate the JSON element.
    template = template.replace("<!-- VIEWER -->", script).replace(
        "<!-- IMAGES -->", json.dumps(images)
    )
    template = template.replace("<!-- DIGEST -->", hashlib.sha256(data).hexdigest())
    html = template.replace("<!-- REPORT -->", data.decode("utf-8").replace("<", r"\u003c"))
    coverage(report, output / "exposure.csv")
    with (output / "index.html").open("x", encoding="utf-8") as f:
        f.write(html)
