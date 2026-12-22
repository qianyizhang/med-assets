"""Verified anonymous Object Library reads and rate-limited collection uploads."""
import json
import os
import shlex
import time
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

from med_assets.artifacts import regular_path, repo_file, unique_keys, verify_bytes
from med_assets.collection_members import COLLECTION_NAMESPACE
from med_assets.governance import write_atomic

ORIGIN = "https://r2-object-library.landy123007.chatgpt.site"
FOLDER = COLLECTION_NAMESPACE.removeprefix("library/").rstrip("/")
PASSWORD = "OBJECT_LIBRARY_UPLOAD_PASSWORD"
UPLOAD_INTERVAL = 61
RATE_WINDOW = 600
MAX_UPLOAD_ATTEMPTS = 3


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def upload_password(root: Path) -> str:
    secret = os.environ.get(PASSWORD)
    env_file = root / ".env.local"
    if not secret and (env_file.exists() or env_file.is_symlink()):
        try:
            lines = repo_file(root, ".env.local").read_text().splitlines()
        except UnicodeError:
            raise ValueError("The .env.local file is not valid UTF-8") from None
        for line in lines:
            key, _, value = line.strip().removeprefix("export ").partition("=")
            if key.strip() == PASSWORD:
                try:
                    parts = shlex.split(value, comments=True)
                except ValueError:
                    raise ValueError(f"Invalid {PASSWORD} setting in .env.local") from None
                if len(parts) != 1:
                    raise ValueError(f"Invalid {PASSWORD} setting in .env.local")
                secret = parts[0]
                break
    if not secret or secret.strip() != secret or any(ord(char) < 32 or ord(char) > 126 for char in secret):
        raise ValueError(f"Set {PASSWORD} in .env.local or the process environment")
    return secret


def retry_delay(error: HTTPError, fallback: int) -> float:
    value = error.headers.get("Retry-After", "")
    if value.isascii() and value.isdecimal() and len(value) <= 12:
        return float(value)
    try:
        return max(0.0, parsedate_to_datetime(value).timestamp() - time.time())
    except (ValueError, OverflowError, OSError):
        return float(fallback)


class ObjectLibrary:
    """The readback always uses anonymous GET and never follows redirects."""

    def __init__(self):
        self.opener = build_opener(NoRedirect())

    def request(self, url: str, *, limit: int, data: bytes | None = None, headers=None) -> bytes:
        request = Request(url, data=data, headers={
            "User-Agent": "ObjectLibraryCLI/1.1", "Accept-Encoding": "identity", **(headers or {}),
        })
        try:
            with self.opener.open(request, timeout=180) as response:
                expected = {200} if data is None else {200, 201}
                if response.status not in expected:
                    raise ValueError(f"Unexpected Object Library HTTP {response.status}")
                if response.headers.get("Content-Encoding", "identity") != "identity":
                    raise ValueError("Unexpected Object Library transport encoding")
                raw = response.read(limit + 1)
        except HTTPError:
            raise
        except URLError:
            raise ValueError("Object Library request failed before a verified response") from None
        if len(raw) > limit:
            raise ValueError("Object Library response exceeds the expected byte bound")
        return raw

    def download(self, row: dict, *, absent_ok: bool = False) -> bytes | None:
        try:
            raw = self.request(ORIGIN + "/download?" + urlencode({"key": row["key"]}), limit=row["bytes"])
        except HTTPError as error:
            if absent_ok and error.code == 404:
                return None
            wait = f"; retry after {int(retry_delay(error, RATE_WINDOW))} seconds" if (
                error.code in (429, 503) and "Retry-After" in error.headers) else ""
            raise ValueError(f"Anonymous Object Library readback failed (HTTP {error.code}){wait}") from None
        return verify_bytes(raw, {**row, "path": row["file"]})

    def limit_uploads(self, path: Path, delay: float) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        write_atomic(path, json.dumps({"notBefore": time.time() + delay}) + "\n")

    def wait_to_upload(self, rate_file: Path) -> None:
        journal = regular_path(rate_file, exists=False)
        if journal.exists():
            deadline = json.loads(journal.read_bytes(), object_pairs_hook=unique_keys)["notBefore"]
            if type(deadline) not in (int, float) or not 0 <= deadline < 10**13:
                raise ValueError("Invalid Object Library upload rate journal")
            if (remaining := deadline - time.time()) > 0:
                time.sleep(remaining)
        # Record before issuing the request so interruption and failed attempts count.
        self.limit_uploads(journal, UPLOAD_INTERVAL)

    def upload(self, row: dict, data: bytes, secret: str, rate_file: Path) -> None:
        url = ORIGIN + "/api/upload?" + urlencode({"folder": FOLDER, "name": row["file"]})
        for attempt in range(MAX_UPLOAD_ATTEMPTS):
            self.wait_to_upload(rate_file)
            try:
                receipt = json.loads(self.request(url, limit=64 * 1024, data=data, headers={
                    "Content-Type": "application/octet-stream", "Content-Length": str(len(data)),
                    "x-upload-password": secret, "x-content-sha256": row["sha256"],
                }), object_pairs_hook=unique_keys)
            except HTTPError as error:
                code = error.code
                if code == 403:
                    if error.headers.get_content_type() == "application/json":
                        raise ValueError("Object Library API denied the upload (HTTP 403); check upload authorization") from None
                    raise ValueError("Object Library edge/client block (HTTP 403; non-JSON response)") from None
                if code == 429:
                    wait = max(RATE_WINDOW, retry_delay(error, RATE_WINDOW))
                    self.limit_uploads(rate_file, wait)
                    raise ValueError(f"Object Library rate limit (HTTP 429); retry after {int(wait)} seconds") from None
                if code != 503:
                    raise ValueError(f"Object Library upload refused (HTTP {code})") from None
                wait = max(UPLOAD_INTERVAL, retry_delay(error, UPLOAD_INTERVAL))
                self.limit_uploads(rate_file, wait)
                if attempt == MAX_UPLOAD_ATTEMPTS - 1:
                    raise ValueError(f"Object Library upload refused (HTTP 503); retry after {int(wait)} seconds") from None
                if self.download(row, absent_ok=True) is not None:
                    return
                continue
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise ValueError("Object Library upload returned an invalid receipt") from None
            if not isinstance(receipt, dict) or receipt.get("key") != row["key"]:
                raise ValueError("Object Library upload returned a key outside the approved content identity")
            return
