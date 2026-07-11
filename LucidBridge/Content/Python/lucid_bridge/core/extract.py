"""Zip-slip-safe extraction of .lucidbundle archives (brief security rule:
"Sanitize paths to prevent archive traversal and writes outside the selected
extraction directory" — plus symlink, bomb, and volume guards).
"""

from __future__ import annotations

import os
import re
import stat
import zipfile
from typing import Optional

_DRIVE_RE = re.compile(r"^[A-Za-z]:")

MAX_ENTRIES = 10_000
MAX_TOTAL_UNCOMPRESSED = 8 * 1024 * 1024 * 1024  # 8 GiB
# Bomb guard: suspicious ratio only matters once a file is non-trivial.
MAX_RATIO = 400
RATIO_MIN_SIZE = 10 * 1024 * 1024


class ExtractError(Exception):
    """The archive is unsafe or unreadable — refuse to extract."""


def _entry_is_symlink(info: zipfile.ZipInfo) -> bool:
    return stat.S_ISLNK(info.external_attr >> 16)


def _reject(reason: str) -> None:
    raise ExtractError(f"Refusing to extract bundle: {reason}")


def _check_entry_name(name: str) -> None:
    if not name:
        _reject("empty entry name")
    if name.startswith("/") or _DRIVE_RE.match(name):
        _reject(f"absolute path entry '{name}'")
    if "\\" in name:
        _reject(f"backslash path entry '{name}'")
    if any(part in ("..", "") for part in name.split("/") if not name.endswith("/") or part != ""):
        # Directory entries end with '/'; ignore the trailing empty segment.
        parts = [p for p in name.split("/") if p != ""]
        if any(p == ".." for p in parts):
            _reject(f"path traversal entry '{name}'")


def safe_extract(bundle_path: str, dest_dir: str,
                 max_entries: int = MAX_ENTRIES,
                 max_total: int = MAX_TOTAL_UNCOMPRESSED) -> list:
    """Extract every file entry of the archive into dest_dir.

    Returns the list of extracted relative paths (forward-slash). Raises
    ExtractError on any unsafe entry — nothing is partially trusted.
    """
    extracted: list = []
    dest_root = os.path.realpath(dest_dir)
    os.makedirs(dest_root, exist_ok=True)

    try:
        archive = zipfile.ZipFile(bundle_path, "r")
    except (OSError, zipfile.BadZipFile) as exc:
        raise ExtractError(f"Cannot open bundle: {exc}") from exc

    with archive:
        infos = archive.infolist()
        if len(infos) > max_entries:
            _reject(f"{len(infos)} entries exceeds the limit of {max_entries}")

        total = 0
        for info in infos:
            name = info.filename
            _check_entry_name(name)
            if _entry_is_symlink(info):
                _reject(f"symlink entry '{name}'")
            if name.endswith("/"):
                continue  # directory entry

            total += info.file_size
            if total > max_total:
                _reject("uncompressed size exceeds the safety limit")
            compressed = max(1, info.compress_size)
            if info.file_size > RATIO_MIN_SIZE and info.file_size / compressed > MAX_RATIO:
                _reject(f"suspicious compression ratio on '{name}'")

            target = os.path.realpath(os.path.join(dest_root, *name.split("/")))
            if target != dest_root and not target.startswith(dest_root + os.sep):
                _reject(f"entry '{name}' escapes the extraction directory")

            os.makedirs(os.path.dirname(target), exist_ok=True)
            with archive.open(info, "r") as src, open(target, "wb") as dst:
                while True:
                    chunk = src.read(1024 * 1024)
                    if not chunk:
                        break
                    dst.write(chunk)
            extracted.append(name)

    return extracted


def read_manifest_bytes(bundle_path: str) -> Optional[bytes]:
    """Read manifest.json without extracting (for validate-before-extract)."""
    try:
        with zipfile.ZipFile(bundle_path, "r") as archive:
            with archive.open("manifest.json", "r") as fh:
                return fh.read()
    except KeyError:
        return None
    except (OSError, zipfile.BadZipFile) as exc:
        raise ExtractError(f"Cannot open bundle: {exc}") from exc
