from lucid_bridge.core import IdMap, build_import_plan, parse_manifest
from lucid_bridge.core.plan import lucid_to_ue, sanitize_asset_name


def _plan(manifest_dict, files=None, idmap=None):
    m = parse_manifest(manifest_dict)
    files_present = set(m.referenced_paths()) if files is None else files
    return build_import_plan(m, files_present, idmap)


def test_full_plan_shape(manifest_dict):
    plan = _plan(manifest_dict)
    summary = plan.summary()
    assert plan.content_root == "/Game/Lucid/Neon_Rivals"
    assert summary["ensure_folders"] == 1
    assert summary["import_skeletal"] == 1          # Lyra
    assert summary["import_clip"] == 2              # idle + walk
    assert summary["gas_stub"] == 1                 # abilities.json present
    assert summary["import_static"] == 1            # environment collider
    assert summary["import_texture"] == 1           # pano
    assert summary["data_asset"] == 3               # 2 characters + 1 environment
    assert summary["create_level"] == 1
    assert summary["place_map_markup"] == 1         # map.json in bundle
    assert summary["scaffold_template"] == 1
    assert summary["write_mapping"] == 1
    assert summary["show_report"] == 1
    # Reference-only character gets NO mesh import step.
    skeletal = plan.steps_of("import_skeletal")
    assert all("Lyra" in s.params["asset_name"] for s in skeletal)


def test_missing_model_degrades_not_fails(manifest_dict):
    m = parse_manifest(manifest_dict)
    files = set(m.referenced_paths())
    files.remove(manifest_dict["characters"][0]["rigged_model"])
    plan = build_import_plan(m, files)
    assert plan.steps_of("import_skeletal") == []
    # Data asset still created; readiness recorded as degraded.
    lyra_data = [s for s in plan.steps_of("data_asset") if s.params["metadata"]["lucid.name"] == "Lyra"]
    assert lyra_data[0].params["metadata"]["lucid.readiness"] == "REFERENCE_ONLY"


def test_missing_map_places_default_spawns(manifest_dict):
    m = parse_manifest(manifest_dict)
    files = set(m.referenced_paths())
    files.remove("gameplay/map.json")
    plan = build_import_plan(m, files)
    assert plan.steps_of("place_map_markup") == []
    assert plan.steps_of("place_default_spawns")[0].params["count"] == 2


def test_reimport_marks_existing_ids_update(manifest_dict):
    idmap = IdMap(project_id="d1000000-0000-0000-0000-000000000001")
    lyra_id = manifest_dict["characters"][0]["id"]
    idmap.record(lyra_id, "character", "/Game/Lucid/Neon_Rivals/Characters/Lyra/SK_Lyra")
    plan = _plan(manifest_dict, idmap=idmap)
    lyra_steps = [s for s in plan.steps if s.entity_id == lyra_id]
    assert lyra_steps and all(s.mode == "update" for s in lyra_steps)
    other_steps = [s for s in plan.steps if s.entity_id and s.entity_id != lyra_id]
    assert all(s.mode == "create" for s in other_steps)


def test_scaffold_carries_template_spec_and_settings(manifest_dict):
    plan = _plan(manifest_dict)
    scaffold = plan.steps_of("scaffold_template")[0]
    assert scaffold.params["template"] == "clash"
    assert scaffold.params["spec"]["fully_scaffolded"] is True
    assert scaffold.params["settings"]["rules"]["roundsToWin"] == 2
    assert scaffold.params["input_dest"].endswith("/Input")


def test_template_todos_flow_into_notes(manifest_dict):
    manifest_dict["game"]["template"] = "mythos"
    plan = _plan(manifest_dict)
    assert any("MYTHOS: TODO" in n for n in plan.notes)


def test_coordinate_conversion():
    # 2m forward (+z), 1m right (+x), 0.5m up (+y) → UE cm
    assert lucid_to_ue(1.0, 0.5, 2.0) == (200.0, 100.0, 50.0)


def test_sanitize_asset_name():
    assert sanitize_asset_name("Neon Rivals!") == "Neon_Rivals"
    assert sanitize_asset_name("///") == "Asset"
