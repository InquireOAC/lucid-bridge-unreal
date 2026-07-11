import pytest
from lucid_bridge.core import ManifestError, SchemaVersionError, parse_manifest


def test_parses_game_manifest(manifest_dict):
    m = parse_manifest(manifest_dict)
    assert m.project_type == "game"
    assert m.template == "clash"
    assert m.title == "Neon Rivals"
    assert len(m.characters) == 2
    assert len(m.environments) == 1
    assert m.gameplay["game_rules"] == "gameplay/game_rules.json"
    assert m.unreal["import_settings"] == "unreal/import_settings.json"
    assert m.remote_refs == ["https://cdn.example.com/splat_000.spz"]


def test_film_era_manifest_defaults_to_film(manifest_dict):
    manifest_dict.pop("project_type")
    manifest_dict.pop("game")
    m = parse_manifest(manifest_dict)
    assert m.project_type == "film"
    assert m.game is None
    assert m.template is None


def test_accepts_any_major_1_version(manifest_dict):
    for version in ("1.0.0", "1.1.0", "1.2.0", "1.9.3"):
        manifest_dict["schema_version"] = version
        assert parse_manifest(manifest_dict).schema_version == version


def test_rejects_major_2(manifest_dict):
    manifest_dict["schema_version"] = "2.0.0"
    with pytest.raises(SchemaVersionError):
        parse_manifest(manifest_dict)


def test_rejects_garbage():
    with pytest.raises(ManifestError):
        parse_manifest([1, 2, 3])
    with pytest.raises(ManifestError):
        parse_manifest({"schema_version": "banana"})


def test_referenced_paths_cover_all_sections(manifest_dict):
    m = parse_manifest(manifest_dict)
    paths = set(m.referenced_paths())
    assert m.characters[0]["rigged_model"] in paths
    assert m.characters[0]["animation_clips"][1]["path"] in paths
    assert m.characters[0]["abilities"] in paths
    assert m.environments[0]["collider_mesh"] in paths
    assert m.environments[0]["pano"] in paths
    assert "gameplay/map.json" in paths
    assert "unreal/CLAUDE.md" in paths
