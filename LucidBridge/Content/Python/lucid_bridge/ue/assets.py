"""Content-browser asset operations: folders, glTF/texture import tasks,
Lucid data assets, and stable-ID metadata tagging (BUNDLE_SPEC §9.5)."""

from __future__ import annotations

import json
import os

import unreal


def ensure_folders(content_root: str, subfolders: list) -> None:
    for path in [content_root] + [f"{content_root}/{sub}" for sub in subfolders]:
        if not unreal.EditorAssetLibrary.does_directory_exist(path):
            unreal.EditorAssetLibrary.make_directory(path)


def tag_asset(asset_path: str, metadata: dict) -> None:
    """Attach lucid.* metadata tags to a saved asset (the sync substrate)."""
    asset = unreal.EditorAssetLibrary.load_asset(asset_path)
    if not asset:
        return
    for key, value in metadata.items():
        try:
            unreal.EditorAssetLibrary.set_metadata_tag(asset, key, str(value))
        except Exception:  # pragma: no cover - metadata is best-effort
            pass
    unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=True)


def import_file(staging_dir: str, relative_file: str, dest: str, asset_name: str,
                report, metadata: dict) -> str:
    """Import one source file (GLB/texture) via AssetImportTask. Returns the
    imported asset path or '' on failure. Interchange handles .glb natively in
    UE 5.3+; skeletal vs static detection is automatic for skinned meshes."""
    source = os.path.join(staging_dir, *relative_file.split("/"))
    if not os.path.exists(source):
        report.error(f"missing source file {relative_file}")
        return ""

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", source)
    task.set_editor_property("destination_path", dest)
    task.set_editor_property("destination_name", asset_name)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    task.set_editor_property("replace_existing", True)

    tools = unreal.AssetToolsHelpers.get_asset_tools()
    tools.import_asset_tasks([task])

    imported = list(task.get_editor_property("imported_object_paths") or [])
    if not imported:
        report.error(f"import produced no assets for {relative_file}")
        return ""
    # Tag every asset the task produced (mesh + skeleton + textures…).
    for path in imported:
        tag_asset(path, metadata)
    primary = imported[0]
    report.add(f"imported {relative_file} -> {primary}")
    return primary


def create_data_asset(dest: str, asset_name: str, metadata: dict,
                      reference_images: list, staging_dir: str, report) -> str:
    """Create the semantic Lucid data asset for an entity. Primary path uses
    DataAssetFactory; if the running engine's factory needs a class it does not
    expose to Python, fall back to a JSON sidecar in Content/ (report notes it).
    Reference images are imported as textures next to it either way."""
    asset_path = f"{dest}/{asset_name}"
    created = ""
    try:
        factory = unreal.DataAssetFactory()
        if hasattr(factory, "set_editor_property") and hasattr(unreal, "PrimaryDataAsset"):
            try:
                factory.set_editor_property("data_asset_class", unreal.PrimaryDataAsset)
            except Exception:
                pass
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        asset = tools.create_asset(asset_name, dest, None, factory)
        if asset:
            unreal.EditorAssetLibrary.save_asset(asset_path, only_if_is_dirty=True)
            tag_asset(asset_path, metadata)
            created = asset_path
            report.add(f"data asset {asset_path} ({metadata.get('lucid.readiness', '')})")
    except Exception as exc:  # pragma: no cover - editor-version variance
        report.add(f"DataAssetFactory unavailable ({exc}) — writing JSON sidecar instead")

    if not created:
        sidecar_dir = os.path.join(
            unreal.Paths.project_content_dir(), "Lucid", "_Sidecars",
        )
        os.makedirs(sidecar_dir, exist_ok=True)
        sidecar = os.path.join(sidecar_dir, f"{asset_name}.json")
        with open(sidecar, "w", encoding="utf-8") as fh:
            json.dump(metadata, fh, indent=2, sort_keys=True)
        report.add(f"data sidecar {sidecar}")

    for i, ref in enumerate(reference_images):
        import_file(
            staging_dir, ref, dest, f"T_{asset_name}_Ref{i}", report,
            {**metadata, "lucid.role": "reference_image"},
        )
    return created


def copy_json_into_content(staging_dir: str, relative_file: str, dest_subpath: str, report) -> str:
    """Copy a bundle JSON (abilities, game_rules) to Content/Lucid/<…> on disk
    so it travels with the project without needing a custom asset class."""
    source = os.path.join(staging_dir, *relative_file.split("/"))
    if not os.path.exists(source):
        return ""
    target = os.path.join(unreal.Paths.project_content_dir(), *dest_subpath.split("/"))
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(source, "rb") as src, open(target, "wb") as dst:
        dst.write(src.read())
    report.add(f"copied {relative_file} -> Content/{dest_subpath}")
    return target
