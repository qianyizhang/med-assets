"""Development inventory entry point for the frozen study generator."""

from pathlib import Path

from med_assets.ultrasound import validate_reviews as validate_reviews

from assetkit.ultrasound.development import write_asset_inventory as write_inventory

REPO = Path(__file__).resolve().parents[2]


def write_asset_inventory(destination, grouped, families, evidence, tours):
    return write_inventory(REPO, destination, grouped, families, evidence, tours)
