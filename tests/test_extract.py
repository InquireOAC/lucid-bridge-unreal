import json
import os
import zipfile

import pytest
from conftest import zip_bytes
from lucid_bridge.core import ExtractError, safe_extract
from lucid_bridge.core.extract import read_manifest_bytes


def test_extracts_full_bundle(bundle_path, tmp_path, manifest_dict):
    dest = str(tmp_path / "staging")
    extracted = safe_extract(bundle_path, dest)
    assert "manifest.json" in extracted
    assert manifest_dict["characters"][0]["rigged_model"] in extracted
    for rel in extracted:
        assert os.path.exists(os.path.join(dest, *rel.split("/")))


def test_read_manifest_without_extracting(bundle_path, manifest_dict):
    raw = read_manifest_bytes(bundle_path)
    assert raw is not None
    assert json.loads(raw)["project_type"] == "game"


def _write_bytes(tmp_path, data: bytes) -> str:
    path = str(tmp_path / "evil.lucidbundle")
    with open(path, "wb") as fh:
        fh.write(data)
    return path


def test_rejects_path_traversal(tmp_path):
    path = _write_bytes(tmp_path, zip_bytes({"../evil.txt": b"x"}))
    with pytest.raises(ExtractError, match="traversal"):
        safe_extract(path, str(tmp_path / "out"))


def test_rejects_nested_traversal(tmp_path):
    path = _write_bytes(tmp_path, zip_bytes({"characters/../../evil.txt": b"x"}))
    with pytest.raises(ExtractError, match="traversal"):
        safe_extract(path, str(tmp_path / "out"))


def test_rejects_absolute_paths(tmp_path):
    path = _write_bytes(tmp_path, zip_bytes({"/etc/evil": b"x"}))
    with pytest.raises(ExtractError, match="absolute"):
        safe_extract(path, str(tmp_path / "out"))


def test_rejects_drive_letters(tmp_path):
    path = _write_bytes(tmp_path, zip_bytes({"C:/windows/evil": b"x"}))
    with pytest.raises(ExtractError, match="absolute"):
        safe_extract(path, str(tmp_path / "out"))


def test_rejects_backslash_paths(tmp_path):
    path = _write_bytes(tmp_path, zip_bytes({"chars\\..\\evil": b"x"}))
    with pytest.raises(ExtractError, match="backslash"):
        safe_extract(path, str(tmp_path / "out"))


def test_rejects_symlinks(tmp_path):
    import io
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        info = zipfile.ZipInfo("link")
        info.external_attr = (0o120777 << 16)  # symlink mode
        zf.writestr(info, "/etc/passwd")
    path = _write_bytes(tmp_path, buf.getvalue())
    with pytest.raises(ExtractError, match="symlink"):
        safe_extract(path, str(tmp_path / "out"))


def test_rejects_too_many_entries(tmp_path):
    files = {f"f{i}.txt": b"x" for i in range(50)}
    path = _write_bytes(tmp_path, zip_bytes(files))
    with pytest.raises(ExtractError, match="entries"):
        safe_extract(path, str(tmp_path / "out"), max_entries=10)


def test_rejects_oversize_total(tmp_path):
    files = {"big.bin": b"a" * 4096}
    path = _write_bytes(tmp_path, zip_bytes(files))
    with pytest.raises(ExtractError, match="size"):
        safe_extract(path, str(tmp_path / "out"), max_total=1024)


def test_rejects_garbage_file(tmp_path):
    path = _write_bytes(tmp_path, b"this is not a zip")
    with pytest.raises(ExtractError, match="Cannot open"):
        safe_extract(path, str(tmp_path / "out"))
