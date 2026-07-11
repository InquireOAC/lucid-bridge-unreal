"""Hand-rolled manifest validation (no jsonschema dependency — UE's embedded
Python has no pip guarantee, the manifest surface is small, and hand-written
checks give domain-specific error messages).

``validate_manifest`` returns a list of error strings (empty = valid);
``ValidationError`` carries them when raised via strict mode.
"""

from __future__ import annotations

import re
from typing import Any

from .manifest import GAME_TEMPLATES, READINESS_STATES

_DRIVE_RE = re.compile(r"^[A-Za-z]:")


class ValidationError(Exception):
    def __init__(self, errors: list) -> None:
        super().__init__("Manifest validation failed:\n  " + "\n  ".join(errors))
        self.errors = errors


def is_safe_relative_path(path: Any) -> bool:
    """Relative, forward-slash, no traversal, no drive letters (spec §2.1)."""
    if not isinstance(path, str) or not path:
        return False
    if path.startswith("/") or "\\" in path or _DRIVE_RE.match(path):
        return False
    parts = path.split("/")
    return all(part not in ("", ".", "..") for part in parts)


def _check_entity(entity: Any, kind: str, index: int, errors: list) -> None:
    label = f"{kind}[{index}]"
    if not isinstance(entity, dict):
        errors.append(f"{label}: not an object")
        return
    if not isinstance(entity.get("id"), str) or not entity["id"]:
        errors.append(f"{label}: missing id")
    if not isinstance(entity.get("name"), str) or not entity["name"]:
        errors.append(f"{label}: missing name")

    readiness = entity.get("readiness")
    if readiness is not None and readiness not in READINESS_STATES:
        errors.append(f"{label}: unknown readiness '{readiness}'")

    for key in ("rigged_model", "static_model", "abilities", "collider_mesh", "pano"):
        value = entity.get(key)
        if value is not None and not is_safe_relative_path(value):
            errors.append(f"{label}.{key}: unsafe path '{value}'")

    for i, ref in enumerate(entity.get("reference_images") or []):
        if not is_safe_relative_path(ref):
            errors.append(f"{label}.reference_images[{i}]: unsafe path '{ref}'")

    for i, clip in enumerate(entity.get("animation_clips") or []):
        if not isinstance(clip, dict) or not clip.get("name") or not is_safe_relative_path(clip.get("path")):
            errors.append(f"{label}.animation_clips[{i}]: needs name + safe path")

    for i, splat in enumerate(entity.get("splats") or []):
        if not isinstance(splat, dict):
            errors.append(f"{label}.splats[{i}]: not an object")
            continue
        if splat.get("format") not in ("spz", "ply", "splat"):
            errors.append(f"{label}.splats[{i}]: unknown format '{splat.get('format')}'")
        has_path = splat.get("path") is not None
        has_url = isinstance(splat.get("url"), str) and splat["url"].startswith(("http://", "https://"))
        if has_path and not is_safe_relative_path(splat["path"]):
            errors.append(f"{label}.splats[{i}]: unsafe path '{splat['path']}'")
        if not has_path and not has_url:
            errors.append(f"{label}.splats[{i}]: needs a path or a url")


def validate_manifest(data: Any) -> list:
    """Structural validation of a parsed manifest dict. Returns error strings."""
    errors: list = []
    if not isinstance(data, dict):
        return ["manifest is not a JSON object"]

    for key in ("schema_version", "lucid_version", "target_dcc", "created_at", "project"):
        if key not in data:
            errors.append(f"missing required field '{key}'")

    project_type = data.get("project_type", "film")
    if project_type not in ("film", "game"):
        errors.append(f"unknown project_type '{project_type}'")

    project = data.get("project")
    if isinstance(project, dict):
        if not project.get("id"):
            errors.append("project.id is required")
        if not project.get("title"):
            errors.append("project.title is required")
    elif project is not None:
        errors.append("project is not an object")

    if not isinstance(data.get("shots", []), list):
        errors.append("shots must be an array")

    for i, char in enumerate(data.get("characters") or []):
        _check_entity(char, "characters", i, errors)
    for i, env in enumerate(data.get("environments") or []):
        _check_entity(env, "environments", i, errors)

    game = data.get("game")
    if project_type == "game":
        if not isinstance(game, dict):
            errors.append("game bundles require a game section")
        else:
            if not game.get("game_id"):
                errors.append("game.game_id is required")
            if game.get("template") not in GAME_TEMPLATES:
                errors.append(f"game.template '{game.get('template')}' is not a known template")

    gameplay = data.get("gameplay")
    if gameplay is not None:
        if not isinstance(gameplay, dict):
            errors.append("gameplay is not an object")
        else:
            for key in ("lucid_project", "game_rules"):
                if not is_safe_relative_path(gameplay.get(key)):
                    errors.append(f"gameplay.{key}: missing or unsafe path")
            if gameplay.get("map") is not None and not is_safe_relative_path(gameplay["map"]):
                errors.append("gameplay.map: unsafe path")

    unreal_section = data.get("unreal")
    if unreal_section is not None:
        if not isinstance(unreal_section, dict):
            errors.append("unreal is not an object")
        elif not is_safe_relative_path(unreal_section.get("import_settings")):
            errors.append("unreal.import_settings: missing or unsafe path")

    return errors


def assert_valid(data: Any) -> None:
    errors = validate_manifest(data)
    if errors:
        raise ValidationError(errors)
