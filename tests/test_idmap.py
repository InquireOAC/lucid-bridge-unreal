from lucid_bridge.core import IdMap


def test_round_trip(tmp_path):
    path = str(tmp_path / "lucid_mapping.json")
    idmap = IdMap(project_id="game-1", last_imported_at="2026-07-10T12:00:00Z",
                  bundle_schema_version="1.2.0")
    idmap.record("char-1", "character", "/Game/Lucid/G/Characters/A/SK_A", "READY_3D")
    idmap.record("env-1", "environment", "/Game/Lucid/G/Environments/W", "BLOCKOUT")
    idmap.save(path)

    loaded = IdMap.load(path)
    assert loaded.project_id == "game-1"
    assert loaded.bundle_schema_version == "1.2.0"
    assert loaded.get("char-1")["unrealPath"].endswith("SK_A")
    assert loaded.get("env-1")["readiness"] == "BLOCKOUT"
    assert loaded.get("missing") is None


def test_load_missing_or_corrupt(tmp_path):
    assert IdMap.load(str(tmp_path / "nope.json")).entities == {}
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    assert IdMap.load(str(bad)).entities == {}


def test_diff_classification():
    idmap = IdMap()
    idmap.record("a", "character", "/Game/A")
    idmap.record("b", "character", "/Game/B")
    diff = idmap.diff({"b", "c"})
    assert diff["new"] == ["c"]
    assert diff["existing"] == ["b"]
    assert diff["orphaned"] == ["a"]
