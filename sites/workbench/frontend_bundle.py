"""Load, hash and verify the complete compiled Workbench bundle."""

import json
from collections.abc import Mapping
from hashlib import sha256
from pathlib import Path

APP_DIST = Path(__file__).resolve().parent / "guides/dist"


def files_under(directory: Path) -> dict[str, bytes]:
    files = {}
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Unexpected symlink in Workbench bundle: {path}")
        if path.is_file():
            files[path.relative_to(directory).as_posix()] = path.read_bytes()
    return files


def file_hashes(files: Mapping[str, bytes]) -> dict[str, str]:
    return {name: sha256(data).hexdigest() for name, data in files.items()}


def compiled_app(distribution: Path, *, guides_only: bool = False) -> dict[str, bytes]:
    app = files_under(distribution)
    receipt = app.pop(".bundle-sha256.json", None)
    pages = {"index.html"} if guides_only else {"index.html", "scanner/index.html"}
    if not pages <= app.keys() or not receipt:
        raise ValueError("Build the Workbench app before serving")
    if any(name not in pages and not name.startswith("assets/") for name in app):
        raise ValueError("Unexpected Workbench bundle path outside assets/")
    if json.loads(receipt) != file_hashes(app):
        raise ValueError("The compiled bundle differs from its build receipt")
    return app
