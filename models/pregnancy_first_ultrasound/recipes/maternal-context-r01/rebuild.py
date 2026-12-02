"""Build the exact reviewed first pregnancy maternal display mesh."""

from pathlib import Path

from pregnancy_anatomy import FIELDS, mesh_for
from delivery import decode_mesh
from med_assets.ultrasound.maternal_mesh import main
from prepare_scenes import mesh_bytes


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    main(here.parents[3], here / "inputs.json", fields=FIELDS,
         mesh_for=mesh_for, decode_mesh=decode_mesh, encode_mesh=mesh_bytes)
