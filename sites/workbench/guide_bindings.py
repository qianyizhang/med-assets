"""Reproduce AssetKit's regional input index from an authorized selected study."""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from assetkit.guides import (
    BINDINGS,
    GuideBindings,
    Member,
    Region,
    Role,
    Scope,
    Target,
    match,
    mesh_index,
)
from assetkit.registry import AssetRegistry, ExportRef
from med_assets.artifacts import repo_file
from med_assets.governance import write_atomic

from .delivery.candidate import learner_study, pinned_inputs
from .delivery.packs import digest
from .guides.__main__ import filling_assets
from .regional_player import REPO, selected_study


def generate(study: Path, filling: Path) -> GuideBindings:
    bundle = selected_study(study)
    raw = repo_file(bundle.root, "manifest.json").read_bytes()
    if digest(raw) != bundle.digest:
        raise ValueError("Study changed during indexing")
    manifest = json.loads(raw)
    learner = digest(learner_study(manifest))
    if learner != pinned_inputs()["study"]:
        raise ValueError("Unexpected learner study")
    index = mesh_index(AssetRegistry.discover(REPO))
    regions = {}
    for region in manifest["regions"]:
        key = region["id"]
        regions[key] = project(
            region, [p for p in manifest["presets"] if p["regionId"] == key], index
        )
    raw_filling = filling_assets(filling)["api/filling"]
    valves = tuple(
        Member(
            role="display",
            part=v["role"],
            sha256=v["fileSha256"],
            ref=match(index.get(v["fileSha256"], []), "pregnancy-mid", v["role"]),
        )
        for v in json.loads(raw_filling)["valves"]
    )
    return GuideBindings(
        version=1,
        study=bundle.digest,
        learner=learner,
        filling=digest(raw_filling),
        valves=valves,
        regions=regions,
    )


def project(
    region: dict[str, Any], presets: list[dict[str, Any]], index: dict[str, list[ExportRef]]
) -> Region:
    # One row per observed role, part and digest. Collapse identical membership
    # sets instead of duplicating a regional assembly at every preset.
    slots: dict[Member, set[str]] = defaultdict(set)
    targets = {}
    volumes = {"base": region, **{v["id"]: v for v in region["variants"]}}
    for preset in presets:
        name = preset["id"]
        variant = preset.get("variantId", "base")
        targets[name] = Target(volume=variant, patch=preset.get("patchId"))
        volume = volumes[variant]

        def observe(role: Role, part: str, sha: str, station: str = name) -> None:
            ref = match(index.get(sha, []), region["id"], part)
            slots[Member(role=role, part=part, sha256=sha, ref=ref)].add(station)

        for part, sha in preset["registration"]["regionalSourceParts"].items():
            observe("regional-source", part, sha)
        for part, sha, _placement in preset["registration"]["sourceParts"]:
            observe("acquisition", part, sha)
        for mesh in volume["displayMeshes"]:
            observe("display", mesh["role"], region["payloads"][mesh["path"]]["sha256"])
        for path in volume.get("skinMeshes", region["skinMeshes"]):
            observe("contact", "skin", region["payloads"][path]["sha256"])

    grouped: dict[tuple[str, ...], list[Member]] = defaultdict(list)
    for member, names in slots.items():
        grouped[tuple(sorted(names))].append(member)
    scopes = tuple(
        Scope(
            presets=names, members=tuple(sorted(members, key=lambda m: (m.role, m.part, m.sha256)))
        )
        for names, members in sorted(grouped.items())
    )
    return Region(title=region["title"], targets=targets, scopes=scopes)


def render(doc: GuideBindings) -> str:
    """One member per line for compact, reviewable diffs."""
    lines = [
        "{",
        f'  "version": {doc.version},',
        f'  "study": "{doc.study}",',
        f'  "learner": "{doc.learner}",',
        f'  "filling": "{doc.filling}",',
        '  "valves": [' + ", ".join(m.model_dump_json(by_alias=True) for m in doc.valves) + "],",
        '  "regions": {',
    ]

    def dump(row: Any) -> str:
        return json.dumps(row, ensure_ascii=False, separators=(",", ":"))

    for i, (key, region) in enumerate(sorted(doc.regions.items())):
        if i:
            lines[-1] += ","
        lines.extend(
            [f"    {dump(key)}: {{", f'      "title": {dump(region.title)},', '      "targets": {']
        )
        lines.append(
            ",\n".join(
                f"        {dump(k)}: {dump(t.to_dict())}" for k, t in sorted(region.targets.items())
            )
        )
        lines.extend(["      },", '      "scopes": ['])
        for n, group in enumerate(region.scopes):
            if n:
                lines[-1] += ","
            lines.extend(
                [
                    "        {",
                    f'          "presets": {dump(group.presets)},',
                    '          "members": [',
                ]
            )
            lines.append(",\n".join("            " + dump(m.to_dict()) for m in group.members))
            lines.extend(["          ]", "        }"])
        lines.extend(["      ]", "    }"])
    return "\n".join([*lines, "  }", "}", ""])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, default=REPO / ".local/ultrasound/v1/study")
    parser.add_argument("--filling", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    doc = generate(args.study, args.filling or args.study.parent / "filling")
    output = render(doc)
    path = REPO / BINDINGS
    if args.write:
        if path.resolve() != path:
            raise ValueError("Expected a local binding record")
        write_atomic(path, output)
    if path.read_text() != output:
        raise ValueError(
            f"Stale {BINDINGS}. Compare the selected study and regenerate with --write"
        )
    refs = {
        member.ref
        for region in doc.regions.values()
        for group in region.scopes
        for member in group.members
        if member.ref
    }
    refs.update(m.ref for m in doc.valves if m.ref)
    print(
        f"Verified {len(doc.regions)} regions, {sum(len(r.targets) for r in doc.regions.values())} presets, "
        f"{len(refs)} matching exports across {len({ref.asset for ref in refs})} assets"
    )


if __name__ == "__main__":
    main()
