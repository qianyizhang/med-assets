"""Resolve pinned display ports in their native sweep coordinates."""

from pathlib import Path

HERE = Path(__file__).resolve().parent


def scene_assets(track, scene_directory=None):
    """Read exact governed meshes, or verify their staged copies before assembly."""
    references = track.get('sceneAssets', {})
    if not references:
        return {}

    from assetkit.blobs import read_verified
    from assetkit.registry import AssetRegistry, VoxelGrid
    from assetkit.ultrasound import SweepSceneAssetRef

    repo = HERE.parents[1]
    registry = AssetRegistry.load(repo, include_legacy_adapters=False)
    case = track.get('case', 's1233')
    grid = None
    if case == 's1127':
        from build_thyroid import AFFINE, SHAPE

        grid = VoxelGrid(case=case, shape=SHAPE, rasMmFromVoxel=AFFINE.tolist())
    elif case == 's1233':
        from build_study import WORKSHOP

        grid = VoxelGrid.model_validate({key: WORKSHOP[key] for key in ('case', 'shape', 'rasMmFromVoxel')})
    slots = {entry['id'] for entry in track['parts']}
    meshes = {}
    for part, raw_ref in references.items():
        if part not in slots:
            raise ValueError(f'{track["id"]}: Unknown scene asset slot {part!r}')
        ref = SweepSceneAssetRef.model_validate(raw_ref)
        if ref.registration != 'native':
            raise ValueError(f'{track["id"]}: Expected native registration for {part}')
        if grid is not None:
            export = registry.require_voxel_export(ref, grid)
        else:
            resolved = registry.resolve_export(ref.asset, ref.revision, ref.export)
            if resolved is None:
                raise ValueError(f'{track["id"]}: Unknown scene export for {part}: {raw_ref!r}')
            export = resolved[2]
            frame = export.frame
            if (frame is None or frame.convention != 'authored-sweep' or frame.case != case
                    or frame.sweep not in (None, track['id'])
                    or frame.millimetres_per_unit != track.get('voxelMm')
                    or {p.id for p in export.parts} != {part.replace('_', '-')}):
                raise ValueError(f'{track["id"]}: Scene export is incompatible with the native frame or slot {part}')
        if export.format != 'mesh' or export.sha256 is None or export.bytes is None:
            raise ValueError(f'{track["id"]}: Expected an identity-pinned packed mesh for {part}')
        if scene_directory is None:
            meshes[part] = read_verified(repo, export.path, export.sha256, export.bytes)
        else:
            meshes[part] = read_verified(scene_directory, f'{part}.mesh', export.sha256, export.bytes)
    return meshes


def acquisition_meshes(track, governed):
    """Use an exact display mesh in the modeled scan when the track declares that change."""
    from delivery import decode_mesh

    meshes = {}
    for part in track.get('rasterSceneAssets', ()):
        if part in meshes or part not in governed:
            raise ValueError(f'{track["id"]}: Expected a unique native raster source for {part}')
        meshes[part] = decode_mesh(governed[part], f'{track["id"]}/{part}.mesh')
    return meshes
