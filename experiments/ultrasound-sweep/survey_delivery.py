"""Identify the acquisition inputs used to build and verify the bilateral carotid survey."""

from delivery import sha256


def acquisition_recipe_sha256(source):
    names = ('build_survey.py', 'reconstruction.py', 'bmode_volume.py', 'survey_echo.py', 'branch_geometry.py', 'source-manifest.json',
             '../build_breast.py', '../build_study.py', '../geometry.py', '../prepare_scenes.py')
    return sha256(b''.join((source / name).read_bytes() for name in names))
