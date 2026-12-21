"""Logical identity of a modeled acquisition, independent of any saved capture."""

from dataclasses import dataclass

from med_assets.ultrasound.protocol_specs import ProtocolSpecs


@dataclass(frozen=True, slots=True)
class ModeledAcquisition:
    """A protocol view realized for one case and authored side or station.

    The station ID is opaque. Worked visits already give it a stable spelling
    that distinguishes sides, stations and repeats. Keep the original route in
    receipts so existing selections and evidence digests remain replayable.
    """

    view_id: str
    case_id: str
    station_id: str

    @property
    def chapter_ref(self) -> str:
        return f"{self.case_id}/{self.station_id}"


def modeled_acquisition(
    specs: ProtocolSpecs, view_id: str, chapter_ref: str | None = None
) -> ModeledAcquisition | None:
    """Resolve an explicit Worked route, defaulting only to its authored representative."""
    canonical = specs.resolve(view_id)
    view = specs.legacy.get(view_id, specs.authored[canonical])
    route = view["representative"] if chapter_ref is None else chapter_ref
    if not isinstance(route, str) or route not in view["governs"]:
        raise ValueError(f"Unknown chapter for {view_id}: {route}")
    case, _, station = route.partition("/")
    if not case or not station or "/" in station:
        raise ValueError(f"Invalid Worked route: {route}")
    if view["status"] == "held" or view["archetype"] == "composite-chart":
        return None
    return ModeledAcquisition(canonical, case, station)
