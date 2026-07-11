"""CLASH (fighter) — the fully-scaffolded v1 template.

Creates the base scaffold plus: per-fighter pawn Blueprints tagged to their
imported skeletal meshes, and the round rules written both as Content JSON and
as metadata on the GameMode so a designer can read the whole configuration
from the asset browser. Round/combat logic itself is authored by the user on
top of these classes (template-based scaffolding, no generated graphs)."""

from __future__ import annotations

import unreal

from ..assets import copy_json_into_content, tag_asset
from . import base


def build(params: dict, staging_dir: str, report) -> None:
    spec = params["spec"]
    game_name = params["game_name"]
    dest = params["dest"]
    settings = params.get("settings") or {}
    rules = dict(spec.get("rules_defaults") or {})
    rules.update((settings.get("rules") or {}) if isinstance(settings.get("rules"), dict) else {})
    metadata = {"lucid.template": "clash", "lucid.game": game_name}

    # GameMode + shared fighter pawn base.
    gm_path = base.create_blueprint(
        f"BP_{game_name}GameMode", dest, unreal.GameModeBase, metadata, report,
    )
    pawn_path = base.create_blueprint(
        f"BP_{game_name}Fighter", dest, unreal.Character, metadata, report,
    )
    if gm_path and pawn_path:
        base.set_default_pawn(gm_path, pawn_path, report)

    # Round rules ride on the GameMode as metadata + as Content JSON.
    if gm_path:
        tag_asset(gm_path, {
            "lucid.rules.roundsToWin": rules.get("roundsToWin", 2),
            "lucid.rules.roundTimer": rules.get("roundTimer", 99),
        })
        report.add(
            f"CLASH rules: first to {rules.get('roundsToWin', 2)} rounds, "
            f"{rules.get('roundTimer', 99)}s timer (tagged on the GameMode)"
        )

    # One pawn Blueprint per imported fighter, tagged to its skeletal mesh so
    # assigning the mesh in the BP editor is a single click.
    for fighter in params.get("fighters") or []:
        fighter_bp = base.create_blueprint(
            f"BP_{fighter['name']}", dest, unreal.Character,
            {**metadata, "lucid.id": fighter.get("lucid_id", "")}, report,
        )
        if fighter_bp and fighter.get("mesh_path"):
            tag_asset(fighter_bp, {"lucid.skeletal_mesh": fighter["mesh_path"]})
            report.add(f"fighter BP_{fighter['name']} -> assign mesh {fighter['mesh_path']}")

    base.create_input_assets(
        spec.get("intents", []), params["input_dest"], f"IMC_{game_name}", metadata, report,
    )

    rules_file = params.get("game_rules_file")
    if rules_file:
        copy_json_into_content(
            staging_dir, rules_file, f"Lucid/{game_name}/Gameplay/game_rules.json", report,
        )

    report.add("CLASH scaffold complete: GameMode + fighter pawns + input assets + spawn points")
