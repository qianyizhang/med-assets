#!/usr/bin/env python3
"""Check the known maintained rebuild graph without Blender or hydrated LFS media."""

from pathlib import Path

from med_assets.recipe_dependencies import recipe_roots, verify_graph

ROOT = Path(__file__).resolve().parents[1]


def main():
    checked = verify_graph(ROOT, recipe_roots(ROOT))
    print(f"Verified {len(checked)} maintained recipe inputs, commands and identity declarations.")


if __name__ == "__main__":
    main()
