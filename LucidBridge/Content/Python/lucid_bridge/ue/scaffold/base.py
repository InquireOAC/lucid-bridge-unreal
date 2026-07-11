"""Shared scaffold builders: Blueprint classes parented to engine bases, CDO
defaults, and Enhanced Input assets. Factories vary across UE 5.3–5.8, so
every creation path is hasattr-guarded with a report fallback."""

from __future__ import annotations

import unreal

from ..assets import tag_asset


def _tools():
    return unreal.AssetToolsHelpers.get_asset_tools()


def create_blueprint(asset_name: str, dest: str, parent_class, metadata: dict, report) -> str:
    """Blueprint asset parented to an engine class (structure only — the user
    wires graphs). Returns the asset path or ''."""
    path = f"{dest}/{asset_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        report.add(f"blueprint exists, kept: {path}")
        return path
    try:
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("parent_class", parent_class)
        asset = _tools().create_asset(asset_name, dest, None, factory)
        if not asset:
            report.error(f"could not create blueprint {asset_name}")
            return ""
        unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=True)
        tag_asset(path, metadata)
        report.add(f"blueprint {path} (parent: {parent_class.get_name()})")
        return path
    except Exception as exc:  # pragma: no cover - editor variance
        report.error(f"BlueprintFactory failed for {asset_name}: {exc}")
        return ""


def set_default_pawn(game_mode_path: str, pawn_path: str, report) -> None:
    """Point the GameMode Blueprint's CDO at the generated pawn class."""
    try:
        gm_bp = unreal.EditorAssetLibrary.load_asset(game_mode_path)
        pawn_bp = unreal.EditorAssetLibrary.load_asset(pawn_path)
        if not gm_bp or not pawn_bp:
            return
        gm_class = gm_bp.generated_class()
        pawn_class = pawn_bp.generated_class()
        cdo = unreal.get_default_object(gm_class)
        cdo.set_editor_property("default_pawn_class", pawn_class)
        unreal.EditorAssetLibrary.save_asset(game_mode_path, only_if_is_dirty=True)
        report.add(f"default pawn: {pawn_path.split('/')[-1]}")
    except Exception as exc:  # pragma: no cover
        report.error(f"could not set default pawn: {exc} — set it in the GameMode BP")


def create_input_assets(intents: list, dest: str, context_name: str, metadata: dict, report) -> None:
    """Enhanced Input: one InputAction per intent + a mapping context. The
    factories exist from UE 5.1; guarded for editors without them."""
    if not hasattr(unreal, "InputActionFactory") or not hasattr(unreal, "InputMappingContextFactory"):
        report.add("Enhanced Input factories unavailable — create IA_*/IMC assets manually "
                   f"({', '.join(name for name, _, _ in intents)})")
        return
    try:
        for name, default_key, description in intents:
            path = f"{dest}/{name}"
            if unreal.EditorAssetLibrary.does_asset_exist(path):
                continue
            action = _tools().create_asset(name, dest, None, unreal.InputActionFactory())
            if action:
                unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=True)
                tag_asset(path, {**metadata, "lucid.default_key": default_key,
                                 "lucid.description": description})
        imc_path = f"{dest}/{context_name}"
        if not unreal.EditorAssetLibrary.does_asset_exist(imc_path):
            imc = _tools().create_asset(context_name, dest, None, unreal.InputMappingContextFactory())
            if imc:
                unreal.EditorAssetLibrary.save_asset(imc_path, only_if_is_dirty=True)
                tag_asset(imc_path, metadata)
        report.add(f"input assets: {len(intents)} actions + {context_name} "
                   "(bind keys in the mapping context)")
    except Exception as exc:  # pragma: no cover
        report.error(f"Enhanced Input creation failed: {exc}")
