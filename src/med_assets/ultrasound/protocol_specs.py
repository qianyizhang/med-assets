"""Read the authored Protocol View catalog and resolve its source bindings."""

from collections.abc import Sequence
from pathlib import Path
from typing import Any, cast

from med_assets.artifacts import repo_file
from med_assets.contracts import validate
from med_assets.contracts.generated import (
    ClinicalCompanion,
    ProtocolView,
    Reference,
    Rubric,
    SyntheticBinding,
    Target,
)

from .protocol_editions import alias_owners, read_catalog
from .protocol_editions import read_json as read_json

LESSON = Path("lessons/ultrasound-anatomy")
SPECS = LESSON / "protocol-views"


class ProtocolSpecs:
    def __init__(self, repo: Path, *, v02: bool = False) -> None:
        root = repo / SPECS
        documents: set[Path] = set()

        def load(path: Path) -> dict[str, Any]:
            relative = path.relative_to(repo)
            data = read_json(repo_file(repo, relative.as_posix()))
            documents.add(relative)
            return data

        index, families, previous = read_catalog(root, v02=v02, load=load)
        self.v02 = v02
        self.aliases = alias_owners(families, index["viewOrder"], previous)
        self.legacy = {key: previous[key] for key in self.aliases}
        self.sources: dict[str, Any] = {}
        for name in index.get("referenceCatalogs", ["references"]):
            catalog = load(root / f"{name}.json")
            validate("ReferenceCatalog", catalog)
            if self.sources.keys() & catalog["sources"].keys():
                raise ValueError(f"Duplicate reference source in {name}")
            self.sources.update(catalog["sources"])
        self.documents = frozenset(documents)
        self.inventory_sha256: str = index["inventorySha256"]
        self.families: dict[str, Any] = {}
        self.comparisons: dict[str, Any] = {}
        self.authored: dict[str, dict[str, Any]] = {}
        views: dict[str, ProtocolView] = {}
        for family, spec in families.items():
            self.families[family] = spec["guideline"]
            self.comparisons[family] = spec["comparison"]
            for row in spec["views"]:
                view_id = row["id"]
                if view_id in views or row["representative"] not in row["governs"]:
                    raise ValueError(f"Invalid protocol view membership: {view_id}")
                views[view_id] = {
                    "id": view_id,
                    "family": family,
                    "title": row["title"],
                    "probe": row["probe"],
                    "representative": row["representative"],
                    "governs": row["governs"],
                    "landmarks": row["landmarks"],
                    "reference": row["references"]["primaryClinical"],
                }
                if "aliases" in row:
                    views[view_id]["aliases"] = row["aliases"]
                self.authored[view_id] = row
                self._check_references(row)
        if set(index["viewOrder"]) != views.keys():
            raise ValueError("The protocol view order differs from family membership")
        self.views = {key: views[key] for key in index["viewOrder"]}

    def resolve(self, view_id: str) -> str:
        """Resolve a historical ID for navigation, never for reattributing a ruling."""
        if view_id in self.aliases:
            return self.aliases[view_id]
        if view_id not in self.authored:
            raise ValueError(f"Unknown protocol view: {view_id}")
        return view_id

    def _check_references(self, row: dict[str, Any]) -> None:
        binding = row["references"]
        primary = binding["primaryClinical"]
        if primary is None and "missingPrimary" not in binding:
            raise ValueError(f"Missing clinical source need: {row['id']}")
        for key in [
            primary,
            *(entry["sourceId"] for entry in binding.get("clinicalCompanions", [])),
        ]:
            if key is not None:
                source = self._source(key, "clinical")
                if (source.get("selection") or source)["sha256"] != source["blobSha256"]:
                    raise ValueError(f"Source digest differs from served selection: {key}")
        for target in self.synthetic_bindings(row["id"]):
            source = self._source(target["sourceId"], "synthetic")
            if "cuePins" in target and (
                not primary
                or target["cuePins"]
                != {
                    "clinicalSha256": self.sources[primary]["blobSha256"],
                    "syntheticSha256": source["blobSha256"],
                }
            ):
                raise ValueError(f"Stale clinical or synthetic cue pin: {target['sourceId']}")
            if ("cuePins" in target) != ("cues" in target):
                raise ValueError(f"Cue coordinates need a paired image pin: {target['sourceId']}")
            for cue in target.get("cues", []):
                for mark in (cue["clinical"], cue["synthetic"]):
                    if isinstance(mark, str):
                        continue
                    x, y, path = mark
                    if not (
                        type(x) is int
                        and 0 <= x <= 100
                        and type(y) is int
                        and 0 <= y <= 100
                        and isinstance(path, str)
                    ):
                        raise ValueError(f"Invalid cue coordinates: {target['sourceId']}")

    def _source(self, key: str, kind: str) -> dict[str, Any]:
        if not (source := self.sources.get(key)) or source["kind"] != kind:
            raise ValueError(f"Unknown {kind} source: {key}")
        return source

    def clinical(self, key: str) -> Reference:
        source = self._source(key, "clinical")
        return cast(
            Reference,
            {k: v for k, v in source.items() if k not in ("kind", "blobSha256")}
            | {"sourceKey": key},
        )

    def primary(self, view_id: str, *, original_preset: bool = False) -> Reference:
        row = self.authored[self.resolve(view_id)]
        if original_preset and view_id in self.legacy:
            row = self.legacy[view_id]
        binding = row["references"]
        key = binding["primaryClinical"]
        reference = self.clinical(key) if key else binding["missingPrimary"]
        return {**reference, "quality": binding["quality"], "limits": binding["limits"]}

    def companions(self, view_id: str) -> list[ClinicalCompanion]:
        return [
            {
                "id": entry["sourceId"],
                "role": entry["role"],
                "reference": self.clinical(entry["sourceId"]),
            }
            for entry in self.authored[self.resolve(view_id)]["references"].get(
                "clinicalCompanions", []
            )
        ]

    def landmark_sources(self, view_id: str, route: str) -> dict[str, Any]:
        """Resolve chapter-local part IDs, with explicit exceptions for a different task."""
        row = self.authored[self.resolve(view_id)]
        if route not in row["governs"]:
            raise ValueError(f"Unknown chapter for {view_id}: {route}")
        if "landmarkSources" not in row:
            raise ValueError(f"Missing landmark sources for {view_id}")
        defaults = row["landmarkSources"]
        variants = row.get("chapterSources", {})
        if route not in variants:
            return defaults
        changes = variants[route]
        custom = changes.get("landmarks", {})
        replace = changes.get("replace", {})
        inherited = {p for k, b in defaults.items() if k not in custom for p in b["parts"]}
        if (
            custom.keys() - defaults.keys()
            or replace.keys() - inherited
            or any(p == q for p, q in replace.items())
            or not (custom or replace)
        ):
            raise ValueError(f"Unused landmark override for {route}")
        return {
            label: custom.get(label, {**b, "parts": [replace.get(p, p) for p in b["parts"]]})
            for label, b in defaults.items()
        }

    def rubric(self, view_id: str) -> tuple[Rubric | None, int | None]:
        view_id = self.aliases.get(view_id, view_id)
        row = self.authored.get(view_id)
        if not row or row["rubric"] is None:
            return None, None
        rubric = row["rubric"]
        return cast(
            Rubric,
            {k: v for k, v in rubric.items() if k != "version"}
            | {
                "family": self.views[view_id]["family"],
                **{k: row[k] for k in ("representative", "probe", "status")},
            },
        ), rubric["version"]

    def synthetic_bindings(self, view_id: str) -> list[dict[str, Any]]:
        binding = self.authored[self.resolve(view_id)]["references"]
        preferred = [binding["synthetic"]] if "synthetic" in binding else []
        return preferred + binding.get("alternateSynthetic", [])

    def paired_cues(
        self, view_id: str, clinical: Reference, targets: Sequence[Target]
    ) -> dict[str, SyntheticBinding]:
        primary_pin = (clinical.get("selection") or clinical).get("sha256")
        target_pins = {target["id"]: target["sha256"] for target in targets}
        return {
            target["sourceId"]: cast(SyntheticBinding, target)
            for target in self.synthetic_bindings(view_id)
            if primary_pin
            and target_pins.get(target["sourceId"])
            and target.get("cuePins")
            == {
                "clinicalSha256": primary_pin,
                "syntheticSha256": target_pins[target["sourceId"]],
            }
        }


def require_rubric_versions(previous: dict[str, dict[str, Any]], current: ProtocolSpecs) -> None:
    """Compare grading criteria with the preceding issued family specs."""
    for view_id, row in previous.items():
        previous_rubric = row.get("rubric")
        if not previous_rubric or view_id not in current.authored:
            continue
        view = current.authored[view_id]
        rubric = view.get("rubric")
        if rubric is None:
            continue
        prior_version = previous_rubric["version"]
        version = rubric["version"]
        grading = ("probe", "representative", "status")
        changed = any(row[key] != view[key] for key in grading) or {
            k: v for k, v in previous_rubric.items() if k != "version"
        } != {k: v for k, v in rubric.items() if k != "version"}
        if version < prior_version or (changed and version == prior_version):
            raise ValueError(
                f"Raise the rubric version when changing grading criteria for {view_id}"
            )
