import pytest
from lucid_bridge.core import ValidationError, validate_manifest
from lucid_bridge.core.schema import assert_valid, is_safe_relative_path


def test_valid_game_manifest_passes(manifest_dict):
    assert validate_manifest(manifest_dict) == []
    assert_valid(manifest_dict)  # no raise


def test_missing_required_fields():
    errors = validate_manifest({})
    assert any("schema_version" in e for e in errors)
    assert any("project" in e for e in errors)


def test_unknown_template_rejected(manifest_dict):
    manifest_dict["game"]["template"] = "battle_chess"
    errors = validate_manifest(manifest_dict)
    assert any("template" in e for e in errors)


def test_unknown_readiness_rejected(manifest_dict):
    manifest_dict["characters"][0]["readiness"] = "ALMOST_DONE"
    errors = validate_manifest(manifest_dict)
    assert any("readiness" in e for e in errors)


def test_game_bundle_requires_game_section(manifest_dict):
    manifest_dict.pop("game")
    errors = validate_manifest(manifest_dict)
    assert any("game section" in e for e in errors)


def test_splat_needs_path_or_url(manifest_dict):
    manifest_dict["environments"][0]["splats"] = [{"format": "spz"}]
    errors = validate_manifest(manifest_dict)
    assert any("splats" in e for e in errors)


@pytest.mark.parametrize("bad", [
    "/etc/passwd",
    "../outside.glb",
    "characters/../../x.glb",
    "C:/windows/system32",
    "chars\\model.glb",
    "",
    None,
])
def test_unsafe_paths_rejected(bad):
    assert not is_safe_relative_path(bad)


@pytest.mark.parametrize("good", [
    "characters/abc/model.glb",
    "gameplay/map.json",
    "README.txt",
])
def test_safe_paths_accepted(good):
    assert is_safe_relative_path(good)


def test_unsafe_model_path_reported(manifest_dict):
    manifest_dict["characters"][0]["rigged_model"] = "../../evil.glb"
    with pytest.raises(ValidationError) as exc:
        assert_valid(manifest_dict)
    assert "rigged_model" in str(exc.value)
