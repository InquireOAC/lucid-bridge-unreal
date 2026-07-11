"""Base scaffold shared by the five not-yet-fully-scaffolded templates
(last_light / protocol / among_the_stars / wander / mythos) and unknown ids:
GameMode + pawn Blueprints, Enhanced Input assets, rules JSON copied into
Content, and the template's TODO lines surfaced in the report."""

from __future__ import annotations

import unreal

from ..assets import copy_json_into_content
from . import base


def build(params: dict, staging_dir: str, report) -> None:
    spec = params["spec"]
    game_name = params["game_name"]
    dest = params["dest"]
    metadata = {"lucid.template": params.get("template", ""), "lucid.game": game_name}

    gm_path = base.create_blueprint(
        f"BP_{game_name}GameMode", dest, unreal.GameModeBase, metadata, report,
    )
    pawn_path = base.create_blueprint(
        f"BP_{game_name}Pawn", dest, unreal.Character, metadata, report,
    )
    if gm_path and pawn_path:
        base.set_default_pawn(gm_path, pawn_path, report)

    base.create_input_assets(
        spec.get("intents", []), params["input_dest"], f"IMC_{game_name}", metadata, report,
    )

    rules_file = params.get("game_rules_file")
    if rules_file:
        copy_json_into_content(
            staging_dir, rules_file, f"Lucid/{game_name}/Gameplay/game_rules.json", report,
        )

    display = spec.get("display_name", params.get("template", "template"))
    report.add(f"{display} scaffold created (base) — remaining wiring listed below")
    for todo in spec.get("todo", []):
        report.add(f"TODO [{display}]: {todo}")
