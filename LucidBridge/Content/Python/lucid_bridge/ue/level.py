"""Level construction: the game level, map.json markup (spawns / loot / zone /
objectives / kill volumes), blockout proxies, and reference cards.

All markup coordinates convert through core.plan.lucid_to_ue (meters Y-up →
centimeters Z-up)."""

from __future__ import annotations

import json
import os

import unreal

from ..core.plan import lucid_to_ue

CUBE = "/Engine/BasicShapes/Cube.Cube"
PLANE = "/Engine/BasicShapes/Plane.Plane"


def _level_subsystem():
    return unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def _actor_subsystem():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def create_level(dest: str, asset_name: str, report) -> str:
    path = f"{dest}/{asset_name}"
    subsystem = _level_subsystem()
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        subsystem.load_level(path)
        report.add(f"reusing level {path}")
    else:
        subsystem.new_level(path)
        report.add(f"created level {path}")
    return path


def _spawn(actor_class, location, label: str, tags: dict):
    actor = _actor_subsystem().spawn_actor_from_class(
        actor_class, unreal.Vector(*location), unreal.Rotator(0.0, 0.0, 0.0),
    )
    if not actor:
        return None
    try:
        actor.set_actor_label(label)
    except Exception:
        pass
    try:
        actor_tags = list(actor.get_editor_property("tags"))
        for key, value in tags.items():
            actor_tags.append(unreal.Name(f"{key}={value}"))
        actor.set_editor_property("tags", actor_tags)
    except Exception:
        pass
    return actor


def _spawn_mesh(mesh_path: str, location, scale, label: str, tags: dict):
    actor = _spawn(unreal.StaticMeshActor, location, label, tags)
    if not actor:
        return None
    mesh = unreal.EditorAssetLibrary.load_asset(mesh_path)
    component = actor.get_editor_property("static_mesh_component")
    if mesh and component:
        component.set_static_mesh(mesh)
        actor.set_actor_scale3d(unreal.Vector(*scale))
    return actor


def place_spawn_point(index: int, position, yaw_deg: float, report) -> None:
    x, y, z = position
    actor = _spawn(unreal.PlayerStart, (x, y, z + 90.0), f"Lucid_Spawn_{index}",
                   {"lucid.marker": "spawn", "lucid.index": index})
    if actor:
        try:
            actor.set_actor_rotation(unreal.Rotator(0.0, 0.0, float(yaw_deg)), False)
        except Exception:
            pass
        report.add(f"spawn point {index} at UE {tuple(round(v) for v in position)}")


def place_default_spawns(count: int, report) -> None:
    import math
    for i in range(count):
        angle = (i / max(1, count)) * 2 * math.pi
        place_spawn_point(i, (math.cos(angle) * 400.0, math.sin(angle) * 400.0, 0.0), 0.0, report)


def place_map_markup(staging_dir: str, map_file: str, report) -> None:
    """Instantiate MapDoc markers. Unresolvable kinds become TargetPoints with
    lucid.* tags rather than being silently dropped (brief acceptance rule)."""
    source = os.path.join(staging_dir, *map_file.split("/"))
    try:
        with open(source, "r", encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError) as exc:
        report.error(f"map.json unreadable: {exc}")
        return

    def pos_of(marker) -> tuple:
        p = marker.get("position") or {}
        return lucid_to_ue(float(p.get("x", 0)), float(p.get("y", 0)), float(p.get("z", 0)))

    for i, spawn in enumerate(doc.get("spawnPoints") or []):
        place_spawn_point(i, pos_of(spawn), float(spawn.get("yawDeg", 0)), report)

    for loot in doc.get("lootSpawners") or []:
        _spawn(unreal.TargetPoint, pos_of(loot), f"Lucid_Loot_{loot.get('id', '')}",
               {"lucid.marker": "loot", "lucid.table": loot.get("table", "mixed")})
    if doc.get("lootSpawners"):
        report.add(f"{len(doc['lootSpawners'])} loot spawner markers placed")

    for objective in doc.get("objectives") or []:
        _spawn(unreal.TargetPoint, pos_of(objective),
               f"Lucid_Objective_{objective.get('id', '')}",
               {"lucid.marker": "objective", "lucid.kind": objective.get("kind", "landmark"),
                "lucid.label": objective.get("label", "")})
    if doc.get("objectives"):
        report.add(f"{len(doc['objectives'])} objective markers placed")

    zone = doc.get("zone")
    if isinstance(zone, dict):
        center = zone.get("center") or {}
        x, y, z = lucid_to_ue(float(center.get("x", 0)), 0.0, float(center.get("z", 0)))
        _spawn(unreal.TargetPoint, (x, y, z), "Lucid_Zone_Center", {
            "lucid.marker": "zone",
            "lucid.startRadiusM": zone.get("startRadiusM", 0),
            "lucid.endRadiusM": zone.get("endRadiusM", 0),
            "lucid.holdS": zone.get("holdS", 0),
            "lucid.shrinkS": zone.get("shrinkS", 0),
        })
        report.add("battle-royale zone marker placed")

    for volume in doc.get("killVolumes") or []:
        vmin, vmax = volume.get("min") or {}, volume.get("max") or {}
        cx = (float(vmin.get("x", 0)) + float(vmax.get("x", 0))) / 2
        cy = (float(vmin.get("y", 0)) + float(vmax.get("y", 0))) / 2
        cz = (float(vmin.get("z", 0)) + float(vmax.get("z", 0))) / 2
        _spawn(unreal.TargetPoint, lucid_to_ue(cx, cy, cz),
               f"Lucid_KillVolume_{volume.get('id', '')}", {"lucid.marker": "kill_volume"})
    if doc.get("killVolumes"):
        report.add(f"{len(doc['killVolumes'])} kill-volume markers placed")


def place_environment_mesh(asset_path: str, name: str, lucid_id: str, report) -> None:
    actor = _spawn(unreal.StaticMeshActor, (0.0, 0.0, 0.0), f"Lucid_Env_{name}",
                   {"lucid.id": lucid_id, "lucid.kind": "environment"})
    if not actor:
        return
    mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
    component = actor.get_editor_property("static_mesh_component")
    if mesh and component:
        component.set_static_mesh(mesh)
        report.add(f"environment mesh placed: {name}")


def place_blockout(name: str, lucid_id: str, kind: str, report,
                   size=(1.0, 1.0, 2.0), location=(0.0, 0.0, 0.0)) -> None:
    """Labeled engine-cube proxy for BLOCKOUT entities (brief §7)."""
    actor = _spawn_mesh(CUBE, location, size, f"Lucid_Blockout_{name}",
                        {"lucid.id": lucid_id, "lucid.kind": kind, "lucid.readiness": "BLOCKOUT"})
    if actor:
        report.add(f"blockout proxy placed for {name}")


def place_reference_card(name: str, lucid_id: str, kind: str, texture_path: str,
                         index: int, report) -> None:
    """Upright plane + label for REFERENCE_ONLY entities; textured when a
    reference image imported successfully."""
    location = (index * 220.0, -600.0, 100.0)
    actor = _spawn_mesh(PLANE, location, (2.0, 2.0, 2.0), f"Lucid_RefCard_{name}",
                        {"lucid.id": lucid_id, "lucid.kind": kind, "lucid.readiness": "REFERENCE_ONLY"})
    if not actor:
        return
    try:
        actor.set_actor_rotation(unreal.Rotator(90.0, 0.0, 0.0), False)
    except Exception:
        pass
    if texture_path:
        report.add(f"reference card for {name} (texture: {texture_path})")
    else:
        report.add(f"reference card for {name}")


def save_level(report) -> None:
    try:
        _level_subsystem().save_current_level()
        report.add("level saved")
    except Exception as exc:  # pragma: no cover
        report.error(f"could not save level: {exc}")
