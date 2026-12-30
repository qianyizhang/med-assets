"""Read the same verified input directory as the Node recipes."""

import os
from pathlib import Path

LOCAL_SOURCE = Path(__file__).resolve().parents[1] / "source"
SOURCE = Path(os.environ.get("MED_ASSETS_REPLAY_DEPOSITS", LOCAL_SOURCE))
