"""Plan and verify Wave 5A's exact standalone pregnancy load budgets."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Literal, TypedDict

from pydantic import Field

from med_assets.artifacts import repo_file, unique_keys

from .errors import AssetKitError
from .models import AssetModel
from .ultrasound import TORSO_SLOT, standalone_mesh_slots

if TYPE_CHECKING:
    from .delivery import Consumer
    from .registry import AssetRegistry

STUDY_PATH = "experiments/ultrasound-sweep"
RECORD = "records/campaigns/ultrasound-refinement/wave-5a/standalone-load-budgets.json"
RECORD_SHA256 = "8f94345f1474b77d64a56215af94b0113b4062867c6fe25711867038c53dcab5"
# RGC-007 changes standalone player code and adds the checked arm-weight input.
# Wave 2 Slice 2A adds two exact mesh qualifications to the pose export table.
# All three runtimes use the same role inventory, geometry rules and pregnancy byte limits.
POSE_RUNTIME_SUCCESSORS = {
    "5962e85b5d23f96edcc3f0bd0774c0d49655278f3086b70680595e69da54577a": (
        "9ed2cd57e884db8d9a8025c0e9451fee6ebaf9cff46e26ec44fb9183dbaa6530",
        "5e21e4eceb2f4bc5e875608e451f3dcd6ec033db025ead2dfb598e5cddeff05e",
    ),
}
CAMPAIGN_LOCK = "records/campaigns/ultrasound-refinement/wave-5-metadata.json"
DESCRIPTOR = "abdomen-tours.js"
ANATOMY_FIELDS = frozenset({"meshPaths", "meshSha256", "sceneAssets"})
MESH_ROUTE = re.compile(r"geometry/([0-9a-f]{64})\.mesh")
ConsumerId = Annotated[
    str,
    Field(pattern=r"^ultrasound:sweep:(pregnancy-tracks|gestational-tracks):pregnancy-[a-z0-9-]+$"),
]
Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
Role = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]*$")]
MeshBytes = Annotated[int, Field(strict=True, gt=0)]


class PackedSweep(TypedDict):
    id: str
    assetRoot: str
    parts: list[dict[str, str]]
    meshPaths: dict[str, str]
    meshSha256: dict[str, str]
    sceneAssets: dict[str, object]


class SweepLoadProjection(AssetModel):
    """Economy projection against a prior packed runtime load."""

    hard_loads: int
    projected_mesh_bytes: int
    baseline_mesh_bytes: int
    baseline_manifest_sha256: str


class SweepLoadBudgets(AssetModel):
    """The role names and mesh sizes of the approved unchanged-request routes."""

    version: Literal[1]
    baseline_manifest_sha256: Digest
    runtime_sha256: Digest
    declaration_sha256: Digest
    baseline_geometry: frozenset[Digest]
    routes: dict[ConsumerId, dict[Role, MeshBytes]]

    @classmethod
    def read(cls, repo: Path, *, required: bool = False) -> SweepLoadBudgets | None:
        campaign = (repo / CAMPAIGN_LOCK).is_file()
        path = repo_file(repo, RECORD, exists=required or campaign)
        if not path.exists():
            return None
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != RECORD_SHA256:
            raise AssetKitError(
                "Wave 5A standalone load budget record differs from its approved SHA-256"
            )
        budgets = cls.model_validate(json.loads(raw, object_pairs_hook=unique_keys))
        if not budgets.routes or any(TORSO_SLOT not in roles for roles in budgets.routes.values()):
            raise AssetKitError("Wave 5A load budgets require exact standalone anatomy roles")
        return budgets

    def validate_consumers(self, consumers: tuple[Consumer, ...]) -> None:
        matched = {consumer.id: consumer for consumer in consumers if consumer.id in self.routes}
        for cid in self.routes:
            track = cid.split(":")[2]
            consumer = matched.get(cid)
            if consumer is None:
                raise AssetKitError(f"Unknown Wave 5A load budget consumer: {cid}")
            if (consumer.kind, consumer.owner_path) != (
                "ultrasound-sweep",
                f"{STUDY_PATH}/{track}.json",
            ):
                raise AssetKitError(f"Wrong Wave 5A load budget consumer kind or owner: {cid}")

    def project(self, consumer: Consumer, registry: AssetRegistry) -> SweepLoadProjection:
        baseline = self.routes[consumer.id]
        if {req.id for req in consumer.requirements} != {f"part:{role}" for role in baseline}:
            raise AssetKitError(f"Wave 5A planned anatomy roles changed: {consumer.id}")
        bytes_by_role = baseline.copy()
        seen: set[str] = set()
        for pin in consumer.runtime_pins:
            role = (pin.requirement_id or "").removeprefix("part:")
            if role not in baseline or role in seen or pin.parts:
                raise AssetKitError(
                    f"Wave 5A expected one anatomy mesh per role: {consumer.id}/{role}"
                )
            seen.add(role)
            match = registry.resolve_export(pin.asset_id, pin.revision_id, pin.export_id)
            if match is None:
                raise AssetKitError(f"Missing planned Wave 5A anatomy mesh: {consumer.id}/{role}")
            _, _, mesh = match
            if (
                mesh.format != "mesh"
                or mesh.bytes is None
                or mesh.bytes <= 0
                or mesh.sha256 is None
                or mesh.storage_status not in {"verified", "pointer-match"}
            ):
                raise AssetKitError(f"Missing planned Wave 5A mesh identity: {consumer.id}/{role}")
            bytes_by_role[role] = mesh.bytes
        return SweepLoadProjection(
            hard_loads=len(baseline),
            projected_mesh_bytes=_check_bytes(consumer.id, baseline, bytes_by_role),
            baseline_mesh_bytes=sum(baseline.values()),
            baseline_manifest_sha256=self.baseline_manifest_sha256,
        )

    def verify_release(
        self, tours: Sequence[PackedSweep], routes: Mapping[str, Mapping[str, object]]
    ) -> None:
        """Recheck the scoped loads using the already byte-verified player and packed routes."""
        runtime = {}
        geometry = {}
        for path, claim in routes.items():
            match = MESH_ROUTE.fullmatch(path)
            if match is None:
                runtime[path] = claim
                continue
            digest = match[1]
            if (
                claim.get("sha256") != digest
                or claim.get("name") != f"{digest}.mesh"
                or claim.get("mediaType") != "application/octet-stream"
                or claim.get("immutable") is not True
                or claim.get("localOnly")
            ):
                raise AssetKitError(f"Invalid Wave 5A content-addressed geometry route: {path}")
            geometry[digest] = claim
        if runtime.get("") != runtime.get("index.html"):
            raise AssetKitError(
                "Wave 5A portable player entrypoint differs from the verified index"
            )
        runtime[DESCRIPTOR] = {
            key: value
            for key, value in runtime[DESCRIPTOR].items()
            if key not in {"sha256", "bytes"}
        }
        if _fingerprint(runtime) not in (
            self.runtime_sha256,
            *POSE_RUNTIME_SUCCESSORS.get(self.runtime_sha256, ()),
        ):
            raise AssetKitError("Unreviewed Wave 5A standalone runtime routes or bytes")
        declaration = [
            {key: value for key, value in tour.items() if key not in ANATOMY_FIELDS}
            for tour in tours
        ]
        if _fingerprint(declaration) != self.declaration_sha256:
            raise AssetKitError("Unreviewed Wave 5A standalone declaration fields")

        sweep_ids = {}
        governed = set()
        for tour in tours:
            sweep = tour["id"]
            expected_root = "./" if sweep == "gallbladder" else f"sweeps/{sweep}/"
            pose = expected_root.removeprefix("./") + "sweep.js"
            if tour["assetRoot"] != expected_root or pose not in runtime:
                raise AssetKitError(f"Unexpected Wave 5A sweep pose script: {sweep}")
            roles = standalone_mesh_slots(tour["parts"])
            paths, digests = tour["meshPaths"], tour["meshSha256"]
            if paths.keys() != set(roles) or digests.keys() != paths.keys():
                raise AssetKitError(f"Wave 5A packed anatomy bindings changed: {sweep}")
            sizes = {}
            for role in roles:
                digest = digests[role]
                size = geometry.get(digest, {}).get("bytes")
                if paths[role] != f"geometry/{digest}.mesh" or type(size) is not int or size <= 0:
                    raise AssetKitError(f"Invalid packed Wave 5A anatomy mesh: {sweep}/{role}")
                if role in tour["sceneAssets"]:
                    governed.add(digest)
                elif digest not in self.baseline_geometry:
                    raise AssetKitError(f"Unpinned new Wave 5A anatomy mesh: {sweep}/{role}")
                sizes[role] = size
            sweep_ids[sweep] = (sizes, len(set(paths.values())))
        if extra := geometry.keys() - self.baseline_geometry - governed:
            raise AssetKitError(f"Unbound new Wave 5A geometry routes: {sorted(extra)}")
        for cid, baseline in self.routes.items():
            sweep = cid.rsplit(":", 1)[1]
            sizes, loads = sweep_ids[sweep]
            if sizes.keys() != baseline.keys() or loads != len(baseline):
                raise AssetKitError(f"Wave 5A packed anatomy roles or loads changed: {cid}")
            _check_bytes(cid, baseline, sizes)


def _fingerprint(value: object) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    return sha256(raw).hexdigest()


def _check_bytes(consumer_id: str, baseline: dict[str, int], sizes: dict[str, int]) -> int:
    count = sum(sizes.values())
    ceiling = sum(baseline.values())
    if count > ceiling:
        raise AssetKitError(
            f"Wave 5A anatomy mesh bytes grew for {consumer_id} ({count} > {ceiling})"
        )
    return count
