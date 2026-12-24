"""Open Scanner against the Guides selection, or inspect an explicit local study."""

import argparse
import os
from pathlib import Path

from sites.workbench.frontend_bundle import APP_DIST
from sites.workbench.regional_player import (
    REPO,
    VIEWER,
    Player,
    player_assets,
    selected_study,
    serve,
)
from sites.workbench.volumetric import RegionalBundle

CHAMBER = "pregnancy-mid-normal--four-chamber"


def prepare(data: Path, study: Path | None = None, build: Path = APP_DIST) -> tuple[Player, str]:
    volume = RegionalBundle(study) if study else selected_study(data / "study")
    app = Player(player_assets(build, data / "inputs" / VIEWER, volume), volume)
    app.assets.pop("index.html", None)
    route = "scanner/#/volumetric"
    if CHAMBER in volume.presets:
        route += "?view=" + CHAMBER
    return app, route


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, default=APP_DIST)
    parser.add_argument("--study", type=Path, help="Local experiment or sealed saved-scan replay")
    parser.add_argument(
        "--data",
        type=Path,
        default=Path(os.environ.get("WORKBENCH_DATA", REPO / ".local/ultrasound")) / "v1",
    )
    parser.add_argument("--port", type=int, default=0)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Verify inputs without serving")
    mode.add_argument(
        "--no-open", action="store_true", help="Print the address without opening a browser"
    )
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("Port must be between 0 and 65535")
    try:
        app, route = prepare(args.data.resolve(), args.study, args.build.resolve())
    except (ValueError, OSError, KeyError, RuntimeError) as error:
        parser.error(str(error))
    if args.check:
        assert app.volume
        print("Verified", route, app.volume.digest)
        return
    serve(app, args.port, route=route, open_browser=not args.no_open)


if __name__ == "__main__":
    main()
