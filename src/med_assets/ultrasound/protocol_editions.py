"""Read current view membership or restore the originally issued v0.2 catalog."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from med_assets.artifacts import unique_keys
from med_assets.contracts import validate

type Row = dict[str, Any]


def read_json(path: Path) -> Any:
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


def read_catalog(
    root: Path, *, v02: bool, load: Callable[[Path], Row] = read_json
) -> tuple[Row, dict[str, Row], dict[str, Row]]:
    """Share unchanged rows, restoring only the original definitions affected by merges.

    Regional replay also reads the archived titles and preset families. The live index,
    never a directory scan, determines which definitions are current.
    """
    index = load(root / ("v02-index.json" if v02 else "index.json"))
    validate("ProtocolViewIndex", index)
    order = index["viewOrder"]
    specs: dict[str, Row] = {}
    previous: dict[str, Row] = {}
    for family in index["families"]:
        spec = load(root / f"{family}.json")
        validate("ProtocolViewFamily", spec)
        if spec["family"] != family:
            raise ValueError(f"Unexpected protocol family: {family}")
        specs[family] = spec
        archive = root / f"v02-{family}.json"
        if not archive.exists():
            continue
        delta = load(archive)
        if delta["family"] != family:
            raise ValueError(f"Unexpected archived family: {family}")
        for row in delta["views"]:
            if row["id"] in previous:
                raise ValueError(f"Duplicate archived view: {row['id']}")
            validate("AuthoredView", row)
            previous[row["id"]] = dict(row, family=family)
        if v02:
            members = {row["id"]: row for row in spec["views"]}
            members.update({row["id"]: row for row in delta["views"]})
            spec["views"] = [members[key] for key in order if key in members]
            validate("ProtocolViewFamily", spec)
    return index, specs, previous


def alias_owners(
    specs: dict[str, Row], order: list[str], previous: dict[str, Row]
) -> dict[str, str]:
    """An alias preserves the former representative, station, side and retry."""
    aliases: dict[str, str] = {}
    members: dict[str, set[str]] = {family: set() for family in specs}
    for family, spec in specs.items():
        routes = members[family]
        for row in spec["views"]:
            routes.update(row["governs"])
            for key in row.get("aliases", []):
                old = previous.get(key)
                if (
                    key in aliases
                    or key in order
                    or not old
                    or not set(old["governs"]) <= set(row["governs"])
                    or any(old[k] != row[k] for k in ("status", "probe", "archetype"))
                ):
                    raise ValueError(f"Invalid protocol alias: {key}")
                aliases[key] = row["id"]
                # A family comparison can still use its own late-pregnancy
                # chapters after their common view moves to another family.
                members[old["family"]].update(old["governs"])
    for family, spec in specs.items():
        if not set(spec["comparison"]["cases"]) <= members[family]:
            raise ValueError(f"Comparison needs two distinct chapters in {family}")
    if set(previous) - set(order) != aliases.keys():
        raise ValueError("Archived view has no live alias")
    return aliases
