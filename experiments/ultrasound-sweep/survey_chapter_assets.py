"""Historical command entry point for the ultrasound chapter inventory."""

import json as json
import sys
from functools import partial
from pathlib import Path

from assetkit.ultrasound import chapter_survey as _survey
from assetkit.ultrasound.chapter_survey import (
    PLAYER_PREFIX as PLAYER_PREFIX,
    STUDY_PATH as STUDY_PATH,
    check_membership as check_membership,
    index_rows as index_rows,
    read_json as read_json,
    ref_key as ref_key,
    repo_file as repo_file,
    source_path as source_path,
    unique_keys as unique_keys,
    verify_bytes as verify_bytes,
)

STUDY = Path(__file__).resolve().parent
ROOT = STUDY.parents[1]
CAMPAIGN = ROOT / _survey.CAMPAIGN

PackedPlayer = partial(_survey.PackedPlayer, ROOT)
check_release_files = partial(_survey.check_release_files, ROOT)
metadata_gate = partial(_survey.metadata_gate, ROOT)
retained_inventory = partial(_survey.retained_inventory, ROOT)


def main():
    command = sys.argv[1:2]
    if command == ["gate-worked-release"]:
        from worked_slicer.inventory import cli

        cli(sys.argv[2:])
    elif command == ["mesh-preflight"]:
        from mesh_preflight import cli

        cli(sys.argv[2:])
    else:
        _survey.survey_cli(ROOT, sys.argv[1:])


if __name__ == "__main__":
    main()
