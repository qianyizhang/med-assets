"""Rebuild this stage’s torso from its authored fields and protected probe seats."""

from pathlib import Path

from med_assets.ultrasound.authored_torso import main


if __name__ == "__main__":
    main(Path(__file__).resolve().parents[4])
