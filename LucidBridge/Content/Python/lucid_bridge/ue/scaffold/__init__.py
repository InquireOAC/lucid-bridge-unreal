"""Template scaffolding dispatch. CLASH gets the full v1 scaffold; the other
five templates get the base scaffold (GameMode/pawn Blueprints, Enhanced Input
assets, rules copied into Content) plus structured TODO report lines from the
core template registry — template-BASED configuration, never generated
Blueprint graphs (brief §6)."""

from __future__ import annotations

from . import base, clash, generic


def build(step_params: dict, staging_dir: str, report) -> None:
    template_id = step_params.get("template")
    if template_id == "clash":
        clash.build(step_params, staging_dir, report)
    else:
        generic.build(step_params, staging_dir, report)


__all__ = ["build", "base", "clash", "generic"]
