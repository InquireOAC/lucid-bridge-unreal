"""The import orchestrator: validate → safe-extract → plan (core) → execute
(ue) → mapping + report. Executes core's ImportPlan step-by-step; every step
is defensive so one failed asset degrades the result instead of aborting."""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone

import unreal

from ..core import (
    IdMap,
    build_import_plan,
    parse_manifest,
    safe_extract,
    verify_declared_readiness,
)
from ..core.extract import read_manifest_bytes
from ..core.schema import validate_manifest
from . import scaffold
from .assets import copy_json_into_content, create_data_asset, ensure_folders, import_file
from .level import (
    create_level,
    place_blockout,
    place_default_spawns,
    place_environment_mesh,
    place_map_markup,
    place_reference_card,
    save_level,
)
from .report import ImportReport


def _mapping_dir(game_name: str) -> str:
    return os.path.join(unreal.Paths.project_content_dir(), "Lucid", game_name)


def import_bundle(bundle_path: str) -> None:
    """Full import of a .lucidbundle. Safe to re-run: existing Lucid ids update
    in place via lucid_mapping.json instead of duplicating."""
    report = ImportReport(os.path.basename(bundle_path))

    # 1. Manifest first (validate before extracting anything).
    raw = read_manifest_bytes(bundle_path)
    if raw is None:
        report.error("bundle has no manifest.json")
        report.show()
        return
    try:
        data = json.loads(raw)
    except ValueError as exc:
        report.error(f"manifest.json is not valid JSON: {exc}")
        report.show()
        return
    errors = validate_manifest(data)
    if errors:
        for line in errors[:12]:
            report.error(line)
        report.show()
        return
    manifest = parse_manifest(data)
    report.game_title = manifest.game.get("title") if manifest.game else manifest.title

    if manifest.project_type != "game":
        report.add("film bundle detected — film import lands in the next LucidBridge "
                   "release; use the Lucid pre-viz importer for now")
        report.show()
        return

    # 2. Extract to a temp staging directory (zip-slip safe).
    staging = tempfile.mkdtemp(prefix="lucid_bridge_")
    with unreal.ScopedSlowTask(4, "Lucid Bridge import") as task:
        task.make_dialog(True)
        task.enter_progress_frame(1, "Extracting bundle…")
        extracted = set(safe_extract(bundle_path, staging))
        report.add(f"extracted {len(extracted)} files")
        for note in verify_declared_readiness(manifest, extracted):
            report.add(note)

        # 3. Plan against the mapping from any previous import.
        game_name_probe = build_import_plan(manifest, extracted)
        mapping_path = os.path.join(
            _mapping_dir(game_name_probe.content_root.rsplit("/", 1)[-1]), "lucid_mapping.json",
        )
        idmap = IdMap.load(mapping_path)
        plan = build_import_plan(manifest, extracted, idmap)
        for note in plan.notes:
            report.add(note)
        updates = sum(1 for s in plan.steps if s.mode == "update")
        if updates:
            report.add(f"re-import: {updates} steps update existing assets in place")

        # 4. Execute.
        task.enter_progress_frame(1, "Importing assets…")
        imported_mesh_by_entity: dict = {}
        texture_by_entity: dict = {}
        fighters: list = []

        for step in plan.steps:
            params = step.params
            if step.op == "ensure_folders":
                ensure_folders(params["content_root"], params["subfolders"])
            elif step.op == "import_skeletal":
                path = import_file(staging, params["file"], params["dest"],
                                   params["asset_name"], report,
                                   {"lucid.id": step.entity_id, "lucid.kind": "character"})
                if path:
                    imported_mesh_by_entity[step.entity_id] = path
                    fighters.append({
                        "name": params["asset_name"].removeprefix("SK_"),
                        "lucid_id": step.entity_id,
                        "mesh_path": path,
                    })
            elif step.op == "import_clip":
                import_file(staging, params["file"], params["dest"],
                            f"A_{os.path.splitext(os.path.basename(params['file']))[0]}",
                            report, {"lucid.id": step.entity_id, "lucid.kind": "animation",
                                     "lucid.clip": str(params.get("clip_name", ""))})
            elif step.op == "import_static":
                path = import_file(staging, params["file"], params["dest"],
                                   params["asset_name"], report,
                                   {"lucid.id": step.entity_id})
                if path:
                    imported_mesh_by_entity[step.entity_id] = path
            elif step.op == "import_texture":
                path = import_file(staging, params["file"], params["dest"],
                                   params["asset_name"], report,
                                   {"lucid.id": step.entity_id, "lucid.kind": "pano"})
                if path:
                    texture_by_entity[step.entity_id] = path
            elif step.op == "gas_stub":
                game_dir = plan.content_root.rsplit("/", 1)[-1]
                copy_json_into_content(
                    staging, params["file"],
                    f"Lucid/{game_dir}/Gameplay/abilities_{params['character']}.json",
                    report,
                )
                report.add(f"GAS note: {params['character']} abilities preserved as data — "
                           "compiled GameplayAbility classes are a C++ follow-up")
            elif step.op == "data_asset":
                create_data_asset(params["dest"], params["asset_name"], params["metadata"],
                                  params["reference_images"], staging, report)

        # 5. Level + markup + placement.
        task.enter_progress_frame(1, "Building level…")
        level_step = plan.steps_of("create_level")[0]
        create_level(level_step.params["dest"], level_step.params["asset_name"], report)

        for step in plan.steps_of("place_map_markup"):
            place_map_markup(staging, step.params["file"], report)
        for step in plan.steps_of("place_default_spawns"):
            place_default_spawns(step.params["count"], report)

        card_index = 0
        for env in manifest.environments:
            lucid_id = str(env.get("id"))
            mesh = imported_mesh_by_entity.get(lucid_id)
            if mesh:
                place_environment_mesh(mesh, str(env.get("name")), lucid_id, report)
            elif texture_by_entity.get(lucid_id):
                report.add(f"environment {env.get('name')}: pano imported — build a sky "
                           f"sphere with T_*_Pano ({texture_by_entity[lucid_id]})")
            else:
                place_reference_card(str(env.get("name")), lucid_id, "environment",
                                     "", card_index, report)
                card_index += 1
        for char in manifest.characters:
            lucid_id = str(char.get("id"))
            if lucid_id in imported_mesh_by_entity:
                continue  # pawns spawn at PlayerStarts; mesh already imported
            if char.get("static_model"):
                place_blockout(str(char.get("name")), lucid_id, "character", report)
            else:
                place_reference_card(str(char.get("name")), lucid_id, "character",
                                     "", card_index, report)
                card_index += 1

        # 6. Template scaffold.
        task.enter_progress_frame(1, "Scaffolding game template…")
        for step in plan.steps_of("scaffold_template"):
            scaffold.build({**step.params, "fighters": fighters}, staging, report)

        save_level(report)

        # 7. Mapping + report.
        mapping_step = plan.steps_of("write_mapping")[0]
        idmap.project_id = mapping_step.params["project_id"]
        idmap.bundle_schema_version = mapping_step.params["schema_version"]
        idmap.last_imported_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for step in plan.steps:
            if not step.entity_id:
                continue
            kind = "character" if step.op in ("import_skeletal",) else None
            if step.op == "data_asset":
                kind = step.params["metadata"].get("lucid.kind")
            path = imported_mesh_by_entity.get(step.entity_id, "")
            if kind:
                readiness = ""
                if step.op == "data_asset":
                    readiness = step.params["metadata"].get("lucid.readiness", "")
                idmap.record(step.entity_id, kind,
                             path or f"{plan.content_root}/Data/{step.params.get('asset_name', '')}",
                             readiness)
        idmap.save(mapping_path)
        report.add(f"mapping saved: {mapping_path}")
        report_path = report.write(os.path.dirname(mapping_path))
        report.add(f"report: {report_path}")

    report.show()
