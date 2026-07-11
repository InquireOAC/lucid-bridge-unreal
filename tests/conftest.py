import io
import json
import os
import sys
import zipfile

import pytest

# Make the plugin package importable without an editor.
sys.path.insert(
    0,
    os.path.join(os.path.dirname(__file__), "..", "LucidBridge", "Content", "Python"),
)

CHAR_READY_ID = "c1000000-0000-0000-0000-000000000001"
CHAR_REF_ID = "c2000000-0000-0000-0000-000000000002"
ENV_ID = "e1000000-0000-0000-0000-000000000001"
GAME_ID = "d1000000-0000-0000-0000-000000000001"


def game_manifest_dict() -> dict:
    """A representative v1.2.0 CLASH game manifest (mirrors the web repo's
    libs/lucid-bundle game-manifest test fixture)."""
    return {
        "schema_version": "1.2.0",
        "lucid_version": "0.1.0",
        "target_dcc": "unreal",
        "created_at": "2026-07-10T12:00:00Z",
        "project_type": "game",
        "project": {
            "id": "f1000000-0000-0000-0000-000000000001",
            "title": "Neon Rivals",
            "framerate": 30,
            "resolution": [1920, 1080],
            "duration_seconds": 0,
        },
        "shots": [],
        "characters": [
            {
                "id": CHAR_READY_ID,
                "name": "Lyra",
                "description": "Protagonist",
                "reference_images": [f"characters/{CHAR_READY_ID}/refs/ref_000.png"],
                "appearance_in_shots": [],
                "readiness": "READY_3D",
                "rigged_model": f"characters/{CHAR_READY_ID}/model.glb",
                "animation_clips": [
                    {"name": "idle", "path": f"characters/{CHAR_READY_ID}/clips/idle.glb"},
                    {"name": "walk", "path": f"characters/{CHAR_READY_ID}/clips/walk.glb"},
                ],
                "abilities": f"characters/{CHAR_READY_ID}/abilities.json",
                "lap_asset_id": "a1000000-0000-0000-0000-000000000001",
                "lap_version": 3,
                "voice_id": None,
            },
            {
                "id": CHAR_REF_ID,
                "name": "Orin",
                "reference_images": [f"characters/{CHAR_REF_ID}/refs/ref_000.png"],
                "appearance_in_shots": [],
                "readiness": "REFERENCE_ONLY",
            },
        ],
        "environments": [
            {
                "id": ENV_ID,
                "name": "Sky Castle",
                "reference_images": [],
                "appearance_in_shots": [],
                "readiness": "READY_3D",
                "collider_mesh": f"environments/{ENV_ID}/collider.glb",
                "pano": f"environments/{ENV_ID}/pano.jpg",
                "splats": [{"format": "spz", "url": "https://cdn.example.com/splat_000.spz"}],
            }
        ],
        "audio_tracks": [],
        "game": {
            "game_id": GAME_ID,
            "template": "clash",
            "title": "Neon Rivals",
            "universe_id": None,
            "settings": {"difficulty": "normal", "rules": {"roundsToWin": 2}},
        },
        "gameplay": {
            "lucid_project": "gameplay/lucid_project.json",
            "game_rules": "gameplay/game_rules.json",
            "map": "gameplay/map.json",
        },
        "unreal": {
            "import_settings": "unreal/import_settings.json",
            "claude_md": "unreal/CLAUDE.md",
        },
        "remote_refs": ["https://cdn.example.com/splat_000.spz"],
    }


def bundle_files(manifest: dict) -> dict:
    """Byte payloads for every path the manifest references."""
    files = {"manifest.json": json.dumps(manifest, indent=2).encode()}
    fake_glb = b"glTF-binary-placeholder"
    for char in manifest["characters"]:
        for ref in char.get("reference_images", []):
            files[ref] = b"\x89PNG fake"
        if char.get("rigged_model"):
            files[char["rigged_model"]] = fake_glb
        for clip in char.get("animation_clips", []):
            files[clip["path"]] = fake_glb
        if char.get("abilities"):
            files[char["abilities"]] = json.dumps({"abilities": []}).encode()
    for env in manifest["environments"]:
        if env.get("collider_mesh"):
            files[env["collider_mesh"]] = fake_glb
        if env.get("pano"):
            files[env["pano"]] = b"\xff\xd8 fake jpg"
    files["gameplay/lucid_project.json"] = json.dumps({"lucidProjectVersion": "1.0"}).encode()
    files["gameplay/game_rules.json"] = json.dumps({"template": "clash"}).encode()
    files["gameplay/map.json"] = json.dumps({
        "mapVersion": "1.0",
        "spawnPoints": [
            {"id": "spawn-1", "position": {"x": -4, "y": 0.5, "z": 0}},
            {"id": "spawn-2", "position": {"x": 4, "y": 0.5, "z": 0}},
        ],
        "lootSpawners": [{"id": "loot-1", "position": {"x": 0, "y": 0.5, "z": 3}, "table": "mixed"}],
        "objectives": [],
        "killVolumes": [],
        "navRegions": [],
    }).encode()
    files["unreal/import_settings.json"] = json.dumps({"content_root": "/Game/Lucid"}).encode()
    files["unreal/CLAUDE.md"] = b"# Port plan"
    files["README.txt"] = b"readme"
    return files


def write_zip(path: str, files: dict) -> None:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in sorted(files):
            zf.writestr(name, files[name])


@pytest.fixture()
def manifest_dict() -> dict:
    return game_manifest_dict()


@pytest.fixture()
def bundle_path(tmp_path, manifest_dict):
    path = str(tmp_path / "sample.lucidbundle")
    write_zip(path, bundle_files(manifest_dict))
    return path


@pytest.fixture()
def real_fixture_path():
    """The committed fixture generated by the Lucid Engine web repo's
    tools/make-unreal-fixture-bundle.ts — present once P5 lands."""
    path = os.path.join(os.path.dirname(__file__), "..", "fixtures", "clash_sample.lucidbundle")
    if not os.path.exists(path):
        pytest.skip("fixtures/clash_sample.lucidbundle not generated yet")
    return path


def zip_bytes(files: dict) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return buf.getvalue()
