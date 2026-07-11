"""Import planning: turn a validated manifest + the set of extracted files
into an ordered, side-effect-free list of steps. The ue/ layer executes steps;
core decides. Keeping the decision logic here makes the whole import flow
pytest-able without an editor.

Coordinate conversion (documented in unreal/import_settings.json):
Lucid map markup is meters, right-handed, Y-up, +Z forward. Unreal is
centimeters, left-handed, Z-up, +X forward:
    UE.X = z * 100   (forward)
    UE.Y = x * 100   (right)
    UE.Z = y * 100   (up)
"""

from __future__ import annotations

from typing import Optional

from .idmap import IdMap
from .manifest import BundleManifest
from .readiness import (
    BLOCKOUT,
    READY_3D,
    REFERENCE_ONLY,
    derive_character_readiness,
    derive_environment_readiness,
)
from .templates import get_template


def lucid_to_ue(x: float, y: float, z: float) -> tuple:
    """Meters Y-up right-handed → centimeters Z-up left-handed."""
    return (z * 100.0, x * 100.0, y * 100.0)


def sanitize_asset_name(name: str, fallback: str = "Asset") -> str:
    cleaned = "".join(c if c.isalnum() or c == "_" else "_" for c in str(name)).strip("_")
    return cleaned or fallback


class ImportStep:
    __slots__ = ("op", "params", "entity_id", "mode")

    def __init__(self, op: str, params: Optional[dict] = None,
                 entity_id: Optional[str] = None, mode: str = "create") -> None:
        self.op = op
        self.params = params or {}
        self.entity_id = entity_id
        self.mode = mode  # 'create' | 'update' (id already mapped from a prior import)

    def __repr__(self) -> str:  # pragma: no cover - debug aid
        return f"ImportStep({self.op}, {self.entity_id or '-'}, {self.mode})"


class ImportPlan:
    def __init__(self, steps: list, content_root: str, notes: list) -> None:
        self.steps = steps
        self.content_root = content_root
        self.notes = notes

    def summary(self) -> dict:
        counts: dict = {}
        for step in self.steps:
            counts[step.op] = counts.get(step.op, 0) + 1
        return counts

    def steps_of(self, op: str) -> list:
        return [s for s in self.steps if s.op == op]


def _mode(idmap: Optional[IdMap], lucid_id: str) -> str:
    return "update" if idmap and idmap.get(lucid_id) else "create"


def build_import_plan(manifest: BundleManifest, files_present: set,
                      idmap: Optional[IdMap] = None) -> ImportPlan:
    """Plan a full (re-)import. ``files_present`` is the set of relative paths
    that actually exist after extraction — anything missing degrades."""
    notes: list = []
    steps: list = []
    game = manifest.game or {}
    game_name = sanitize_asset_name(game.get("title") or manifest.title, "LucidGame")
    content_root = f"/Game/Lucid/{game_name}"
    template_id = manifest.template
    template = get_template(template_id)

    steps.append(ImportStep("ensure_folders", {
        "content_root": content_root,
        "subfolders": ["Characters", "Environments", "Gameplay", "Maps", "Data", "Input"],
    }))

    # ── Characters ──
    for char in sorted(manifest.characters, key=lambda c: str(c.get("id"))):
        lucid_id = str(char.get("id"))
        name = sanitize_asset_name(char.get("name"), "Character")
        state = derive_character_readiness(char, files_present)
        dest = f"{content_root}/Characters/{name}"
        mode = _mode(idmap, lucid_id)

        if state == READY_3D:
            steps.append(ImportStep("import_skeletal", {
                "file": char["rigged_model"], "dest": dest, "asset_name": f"SK_{name}",
                "display_name": char.get("name"),
            }, lucid_id, mode))
            for clip in char.get("animation_clips") or []:
                path = clip.get("path") if isinstance(clip, dict) else None
                if path in files_present:
                    steps.append(ImportStep("import_clip", {
                        "file": path, "dest": f"{dest}/Animations",
                        "clip_name": clip.get("name"), "skeleton_of": f"{dest}/SK_{name}",
                    }, lucid_id, mode))
                elif path:
                    notes.append(f"character {name}: clip '{clip.get('name')}' missing from bundle — skipped")
            abilities = char.get("abilities")
            if abilities in files_present:
                steps.append(ImportStep("gas_stub", {
                    "file": abilities, "dest": f"{content_root}/Gameplay",
                    "character": name,
                }, lucid_id, mode))
        elif state == BLOCKOUT:
            steps.append(ImportStep("import_static", {
                "file": char["static_model"], "dest": dest, "asset_name": f"SM_{name}",
            }, lucid_id, mode))
            notes.append(f"character {name}: no rig — imported as a static blockout stand-in")
        else:
            notes.append(f"character {name}: reference only — data asset + reference card created")

        refs = [r for r in (char.get("reference_images") or []) if r in files_present]
        steps.append(ImportStep("data_asset", {
            "kind": "character", "dest": f"{content_root}/Data",
            "asset_name": f"DA_Character_{name}",
            "metadata": {
                "lucid.id": lucid_id,
                "lucid.kind": "character",
                "lucid.name": str(char.get("name") or name),
                "lucid.readiness": state,
                "lucid.description": str(char.get("description") or ""),
                "lucid.voice_id": str(char.get("voice_id") or ""),
                "lucid.lap_asset_id": str(char.get("lap_asset_id") or ""),
            },
            "reference_images": refs,
        }, lucid_id, mode))

    # ── Environments ──
    for env in sorted(manifest.environments, key=lambda e: str(e.get("id"))):
        lucid_id = str(env.get("id"))
        name = sanitize_asset_name(env.get("name"), "World")
        state = derive_environment_readiness(env, files_present)
        dest = f"{content_root}/Environments/{name}"
        mode = _mode(idmap, lucid_id)

        if state == READY_3D:
            steps.append(ImportStep("import_static", {
                "file": env["collider_mesh"], "dest": dest, "asset_name": f"SM_{name}_Collider",
            }, lucid_id, mode))
        if env.get("pano") in files_present:
            steps.append(ImportStep("import_texture", {
                "file": env["pano"], "dest": dest, "asset_name": f"T_{name}_Pano",
            }, lucid_id, mode))
        elif state == BLOCKOUT:
            notes.append(f"environment {name}: pano missing — blockout floor only")
        if state == REFERENCE_ONLY:
            notes.append(f"environment {name}: reference only — data asset + reference card created")
        bundled_splats = [
            s.get("path") for s in (env.get("splats") or [])
            if isinstance(s, dict) and s.get("path") in files_present
        ]
        remote_splats = [
            s.get("url") for s in (env.get("splats") or [])
            if isinstance(s, dict) and s.get("url")
        ]
        if bundled_splats or remote_splats:
            notes.append(
                f"environment {name}: gaussian splats present "
                f"({len(bundled_splats)} bundled, {len(remote_splats)} remote) — "
                "render with your splat plugin of choice; the collider carries gameplay"
            )

        refs = [r for r in (env.get("reference_images") or []) if r in files_present]
        steps.append(ImportStep("data_asset", {
            "kind": "environment", "dest": f"{content_root}/Data",
            "asset_name": f"DA_Environment_{name}",
            "metadata": {
                "lucid.id": lucid_id,
                "lucid.kind": "environment",
                "lucid.name": str(env.get("name") or name),
                "lucid.readiness": state,
                "lucid.description": str(env.get("description") or ""),
            },
            "reference_images": refs,
        }, lucid_id, mode))

    # ── Level + map markup ──
    level_step = ImportStep("create_level", {
        "dest": f"{content_root}/Maps", "asset_name": f"L_{game_name}",
        "environments": [str(e.get("id")) for e in manifest.environments],
        "characters": [str(c.get("id")) for c in manifest.characters],
    })
    steps.append(level_step)

    map_path = (manifest.gameplay or {}).get("map")
    if map_path and map_path in files_present:
        steps.append(ImportStep("place_map_markup", {"file": map_path}))
    else:
        notes.append("no map markup in bundle — default spawn ring placed")
        steps.append(ImportStep("place_default_spawns", {"count": max(2, len(manifest.characters))}))

    # ── Template scaffold ──
    steps.append(ImportStep("scaffold_template", {
        "template": template_id or "generic",
        "spec": template,
        "game_name": game_name,
        "dest": f"{content_root}/Gameplay",
        "input_dest": f"{content_root}/Input",
        "settings": dict(game.get("settings") or {}),
        "game_rules_file": (manifest.gameplay or {}).get("game_rules"),
    }))
    for todo in template.get("todo", []):
        notes.append(f"{template.get('display_name', template_id)}: TODO — {todo}")

    # ── Bookkeeping ──
    steps.append(ImportStep("write_mapping", {
        "project_id": str(game.get("game_id") or manifest.project.get("id") or ""),
        "schema_version": manifest.schema_version,
    }))
    steps.append(ImportStep("show_report", {}))

    return ImportPlan(steps, content_root, notes)
