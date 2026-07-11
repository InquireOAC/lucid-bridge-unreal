from lucid_bridge.core import (
    BLOCKOUT,
    READY_3D,
    REFERENCE_ONLY,
    derive_character_readiness,
    derive_environment_readiness,
    parse_manifest,
    verify_declared_readiness,
)


def test_character_matrix():
    files = {"characters/x/model.glb", "characters/x/static.glb"}
    assert derive_character_readiness({"rigged_model": "characters/x/model.glb"}, files) == READY_3D
    assert derive_character_readiness({"static_model": "characters/x/static.glb"}, files) == BLOCKOUT
    assert derive_character_readiness({}, files) == REFERENCE_ONLY
    # Declared file missing from the archive ⇒ degraded.
    assert derive_character_readiness({"rigged_model": "characters/x/missing.glb"}, files) == REFERENCE_ONLY


def test_environment_matrix():
    files = {"environments/e/collider.glb", "environments/e/pano.jpg"}
    assert derive_environment_readiness({"collider_mesh": "environments/e/collider.glb"}, files) == READY_3D
    assert derive_environment_readiness({"pano": "environments/e/pano.jpg"}, files) == BLOCKOUT
    assert derive_environment_readiness({}, files) == REFERENCE_ONLY


def test_declared_mismatch_reported(manifest_dict):
    m = parse_manifest(manifest_dict)
    files = set(m.referenced_paths())
    assert verify_declared_readiness(m, files) == []

    files.remove(manifest_dict["characters"][0]["rigged_model"])
    notes = verify_declared_readiness(m, files)
    assert len(notes) == 1
    assert "Lyra" in notes[0]
    assert "READY_3D" in notes[0]
