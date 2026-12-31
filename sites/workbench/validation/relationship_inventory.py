"""Join registered measurements to the approved case-specific questions."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, replace
from functools import cache

import numpy as np

from assetkit.occupancy import Grid
from med_assets.ultrasound.validation.relationships import RULES, classify
from med_assets.ultrasound.validation.repair import Comparison

from .audit_occupancy import digest
from .relationship_measurements import Pair, part, record


def checksum(value):
    return digest(
        json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()
    )


def exposures(view):
    return frozenset(
        f"{preset}/{j}/{band}"
        for preset, hit in view.get("exposure", {}).items()
        for band in ("center", "sidesOnly")
        for j in hit[band]
    )


def contacts(region, case):
    return {tuple(row["roles"]): row for row in region["contacts"] if case in row["uses"]}


def scans(region, state):
    return {
        ("filling/" if state == "filling" else "") + view: n
        for view, n in region["cases"][state]["scans"].items()
    }


def inventory(key, region):
    """Classify each use, without multiplying raw pair totals across configurations."""
    for index, pair in enumerate(region["contacts"]):
        a, b = pair["roles"]
        kind = classify(key, a, b)
        for state, view in pair["uses"].items():
            yield dict(
                region=key,
                case=state,
                first=a,
                second=b,
                kind=kind,
                pair=index,
                mm3=pair["solid"]["mm3"],
                cells=pair["native"]["cells"],
                sampledPositions=len(exposures(view)),
                views=sorted(view["exposure"]),
            )


def sampling(audit):
    """One sampling observation per registered source. Never promote topology counts to a diagnosis."""
    for key, region in audit["regions"].items():
        for path, source in sorted(region["parts"].items()):
            uses = {
                case: row
                for case, state in region["cases"].items()
                for row in state["parts"].values()
                if row["key"] == path
            }
            solid = source.get("solid", {})
            native = source.get("native", {})
            pieces = len(solid.get("pieces", []))
            groups = len(native.get("corners", []))
            faces = len(native.get("faces", []))
            if not solid:
                signal = "unavailable"
            elif not native["cells"]:
                signal = "absent"
            elif groups != pieces:
                signal = "more" if groups > pieces else "fewer"
            elif faces != groups:
                signal = "adjacency"
            else:
                signal = "equal"
            yield dict(
                region=key,
                role=source["role"],
                signal=signal,
                source=pieces if solid else None,
                corners=groups if solid else None,
                faces=faces if solid else None,
                cells=native.get("cells"),
                cases=sorted(uses),
                views=sorted({v for row in uses.values() for v in row.get("exposure", {})}),
                path=path,
                sha256=source["sha256"],
            )


def identity(region, state):
    return sorted(tuple(sorted(item["names"])) for item in region["cases"][state]["parts"].values())


def changes(key, state, before, trial):
    """Unreviewed contacts remain pending. Any new one needs an explicit reading."""
    alerts = set()
    missing = set()
    prefix = f"{key}/{state}"
    controls = contacts(before, state)
    observed = contacts(trial, state)
    if identity(before, state) != identity(trial, state):
        missing.add(prefix + "/part-identities")
    # Fresh dataclass tuples become lists in the stored report. Compare the same
    # serialized representation on both sides of this boundary.
    same_grid = checksum(before["grid"]) == checksum(trial["grid"])
    if not same_grid:
        alerts.add(prefix + "/changed-grid")
    old, new = before["cases"][state], trial["cases"][state]
    for name, item in old["parts"].items():
        latest = new["parts"].get(name)
        if not latest:
            missing.add(prefix + "/" + name)
            continue
        prior = before["parts"][item["key"]]
        part = trial["parts"][latest["key"]]
        if "solid" in prior and "solid" not in part:
            missing.add(prefix + "/" + name)
            continue
        if same_grid and prior["sha256"] == part["sha256"] and item == latest:
            continue
        if "solid" not in part or "solid" not in prior:
            alerts.add(prefix + "/surface/" + name)
            continue

        def topology(p):
            return (
                len(p["solid"]["pieces"]),
                p["solid"]["cavities"],
                p["crossesGrid"],
                len(p["native"]["faces"]),
                len(p["native"]["corners"]),
            )

        if topology(part) != topology(prior) or not part["native"]["cells"]:
            alerts.add(prefix + "/sampling/" + name)
        if set(item.get("materials", {})) - set(latest.get("materials", {})):
            alerts.add(prefix + "/material/" + name)
        views = set(item.get("exposure", {}))
        now = set(latest.get("exposure", {}))
        if views - now:
            alerts.add(prefix + "/lost-view/" + name)
        if now - views:
            alerts.add(prefix + "/new-view/" + name)
        if prior["sha256"] != part["sha256"] and any(
            rule.kind == "contain"
            and rule.region == key
            and rule.first == name
            and rule.second in old["parts"]
            for rule in RULES
        ):
            alerts.add(prefix + "/footprint/" + name)
    for a, b in set(controls) | set(observed):
        first, last = controls.get((a, b)), observed.get((a, b))
        kind = classify(key, a, b)
        if kind == "bounded" and not first:
            kind = "pending"
        if kind not in ("bounded", "review", "pending"):
            continue

        def evidence(q):
            if not q:
                return None
            return q["solid"], q["native"], q["boundsMm"], q["section"], q["uses"][state]

        if checksum(evidence(first)) != checksum(evidence(last)) or (
            first
            and last
            and any(
                before["parts"][p]["sha256"] != trial["parts"][q]["sha256"]
                for p, q in zip(first["parts"], last["parts"], strict=True)
            )
        ):
            alerts.add(f"{prefix}/{kind}/{a}+{b}")
    return alerts, missing


def inspect_region(study, trial, key, before, after, raster):
    """Sample both operands on the control lattice, even when the trial grid changed."""

    def lattice(grid):
        return Grid(key, tuple(grid["dims"]), tuple(grid["spacing"]), tuple(grid["origin"]))

    control_grid = lattice(before["grid"])
    native_grid = lattice(after["grid"])
    sampled = {}

    @cache
    def load(is_trial, path, name, grid):
        return part(trial if is_trial else study, grid, raster, path, name)

    def values(rule, region, case, is_trial, grid):
        files = region["cases"][case]["parts"]
        roles = (rule.first, rule.second)
        ids = tuple(files[n]["key"] for n in roles)
        hashes = tuple(region["parts"][p]["sha256"] for p in ids)
        cache_key = (rule.name, hashes, grid)
        if cache_key not in sampled:
            a, b = (load(is_trial, p, n, grid) for p, n in zip(ids, roles, strict=True))
            sampled[cache_key] = Pair(rule, a, b)
        return sampled[cache_key]

    fixed = {}

    def observe(pair, site, overlay):
        # Cases can share the geometry, not the exposure or the decision.
        if id(pair) not in fixed:
            fixed[id(pair)] = pair.measure(site, frozenset())
        return replace(fixed[id(pair)], exposure=exposures(overlay))

    def both(grid, rule, case, base_hit, sample):
        latest = after["cases"].get(case)
        names = (rule.first, rule.second)
        reference = values(rule, before, case, False, grid)
        site = reference.anchor(raster) if rule.kind in ("attachment", "origin") else None
        old = observe(reference, site, base_hit["uses"][case] if base_hit else {})
        now = None
        if (
            latest
            and set(names) <= latest["parts"].keys()
            and all("solid" in after["parts"][latest["parts"][n]["key"]] for n in names)
        ):
            candidate = values(rule, after, case, True, grid)
            now = observe(candidate, site, sample["uses"][case] if sample else {})
        return old, now, site

    for case, control in before["cases"].items():
        baseline_pairs = contacts(before, case)
        latest = after["cases"].get(case)
        trial_pairs = contacts(after, case) if latest else {}
        for rule in RULES:
            names = (rule.first, rule.second)
            if rule.region != key or not set(names) <= control["parts"].keys():
                continue
            pair_key = tuple(sorted(names))
            base_hit = baseline_pairs.get(pair_key)
            sample = trial_pairs.get(pair_key)

            args = (rule, case, base_hit, sample)
            old, now, site = both(control_grid, *args)
            native = both(native_grid, *args)[:2] if control_grid != native_grid else None
            lost = 0
            if rule.name == "plaque" and now is not None:
                # Shrinking the plaque cannot hide the loss of a protected cell in its host.
                ref = values(rule, before, case, False, control_grid)
                trial_pair = values(rule, after, case, True, control_grid)
                protected = ref.a.support.shared(ref.b.support).indices()
                lost = int(np.setdiff1d(protected, trial_pair.b.support.indices()).size)
            comparison = Comparison(
                rule, case, old, now, frozenset(scans(before, case)), native, lost
            )
            location = None
            if site:
                location = dict(
                    boundsMm=np.round(site.main.bounding_box(), 6).tolist(),
                    cells=int(site.native.sum()),
                    sha256=site.area_id,
                )
            yield comparison, location, base_hit, sample


def summarize(row: Comparison, site, hit):
    measure = record(row.before)
    # The ledger uses the audit's display precision. Decisions use both raw volumes.
    measure["mm3"] = round(row.before.mm3, 6)
    measure["exposure"] = checksum(measure["exposure"])
    return dict(
        region=row.rule.region,
        case=row.case,
        rule=row.rule.kind,
        work=row.rule.work,
        roles=[row.rule.first, row.rule.second],
        baseline=measure,
        protectedSite=site,
        pairMm3=hit["solid"]["mm3"] if hit else 0,
        sharedCells=hit["native"]["cells"] if hit else 0,
        positions=len(row.before.exposure),
    )


def freeze(audit_hash, audit, lines, uses):
    parts = list(sampling(audit))
    return dict(
        version=1,
        audit=audit_hash,
        study=audit["study"],
        catalog=audit["catalog"],
        filling=audit["filling"],
        uses=dict(Counter(row["kind"] for row in uses)),
        acquisitions={
            key: {case: scans(region, case) for case in region["cases"]}
            for key, region in audit["regions"].items()
        },
        contactDigest=checksum(uses),
        sampling=dict(Counter(row["signal"] for row in parts)),
        samplingDigest=checksum(parts),
        checks={c.key: summarize(c, site, base_hit) for c, site, base_hit, _ in lines},
    )


def delta(lines):
    for row, _, _, hit in lines:
        yield (
            row.key,
            dict(
                decision=asdict(row.decision()),
                lostHostCells=row.lost_host_cells,
                before=record(row.before),
                after=record(row.after) if row.after else None,
                trialNativeSharedCells=hit["native"]["cells"] if hit else 0,
                nativeComparison=[record(m) if m else None for m in row.native]
                if row.native
                else None,
            ),
        )
