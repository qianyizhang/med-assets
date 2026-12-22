"""Index the exact registered inputs of package-owned portable recipes."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator, Mapping
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Any

from med_assets.recipe_dependencies import portable_inputs, portable_recipes

from .delivery import Consumer, Pin
from .errors import AssetKitError
from .registry import AssetRegistry, BytePin, ExportRef


def check_recipe_pin(registry: AssetRegistry, ref: ExportRef, row: Mapping[str, Any]) -> None:
    """Cross-check the replay path and the independent pin against the named export."""
    export = registry.require_export(ref, expected=BytePin(row["sha256"], row["bytes"]))
    if export.local_path != registry.repository_root / row["path"]:
        raise AssetKitError(f"Recipe path differs from {ref.key}: {row['path']}")


def portable_consumers(repo: Path, registry: AssetRegistry | None) -> Iterator[Consumer]:
    registry = registry or AssetRegistry.discover(repo)
    refs: dict[str, list[ExportRef]] = defaultdict(list)
    for asset, revision, export in registry.iter_exports():
        refs[export.path].append(ExportRef(asset=asset.id, revision=revision.id, export=export.id))

    def resolve(row: dict[str, Any]) -> ExportRef:
        if "ref" in row:
            ref = ExportRef.model_validate(row["ref"])
        else:
            matches = refs[row["path"]]
            if len(matches) != 1:
                raise AssetKitError(f"Recipe needs an exact export ref: {row['path']}")
            (ref,) = matches
        check_recipe_pin(registry, ref, row)
        return ref

    graph: TopologicalSorter[str] = TopologicalSorter()
    for asset, revision, export in registry.iter_exports():
        if revision.upstream:
            graph.add(
                f"{asset.id}@{revision.id}:{export.id}", *(ref.key for ref in revision.upstream)
            )
    for folder in sorted({a.owner_dir for a in registry.assets if a.package_schema == 2}):
        for path, recipe in portable_recipes(repo, repo / folder):
            owner = path.relative_to(repo).as_posix()
            output = resolve(recipe["output"])
            pins = []
            for source in portable_inputs(recipe):
                if "ref" not in source and source["path"] not in refs:
                    # Raw donor files remain under the maintained recipe graph.
                    continue
                ref = resolve(source)
                if ref.asset != output.asset and "ref" not in source:
                    raise AssetKitError(
                        f"Cross-package recipe input requires an export ref: {owner}"
                    )
                asset = registry.get(ref.asset)
                assert asset is not None
                graph.add(output.key, ref.key)
                pins.append(
                    Pin(
                        asset_id=ref.asset,
                        revision_id=ref.revision,
                        export_id=ref.export,
                        sha256=source["sha256"],
                        stage="recipe",
                        record=asset.source_manifest,
                    )
                )
            if pins:
                yield Consumer(
                    id=f"recipe:{output.key}",
                    title=f"Rebuild {output.key}",
                    kind="other",
                    owner_path=owner,
                    pins=tuple(pins),
                )
    try:
        graph.prepare()
    except CycleError as exc:
        raise AssetKitError(f"Cycle in asset sources or portable recipes: {exc.args[1]}") from exc
