"""Window → Lucid Bridge menu registration + the file-picker entry point.
File dialog uses DesktopPlatformLibrary with an EditorDialogLibrary fallback
(the pattern proven by Lucid's pre-viz importer)."""

from __future__ import annotations

import unreal

MENU_OWNER = "LucidBridge"


def _pick_bundle_path() -> str:
    picked = None
    if hasattr(unreal, "DesktopPlatformLibrary"):
        try:
            picked = unreal.DesktopPlatformLibrary.open_file_dialog(
                "Import Lucid bundle", "", "",
                "Lucid bundle (*.lucidbundle;*.zip)|*.lucidbundle;*.zip",
            )
        except Exception:
            picked = None
    if not picked and hasattr(unreal, "EditorDialogLibrary"):
        try:
            picked = unreal.EditorDialogLibrary.open_file_dialog(
                "Import Lucid bundle", "",
                "Lucid bundle (*.lucidbundle;*.zip)|*.lucidbundle;*.zip",
            )
        except Exception:
            picked = None
    if isinstance(picked, (list, tuple)):
        picked = picked[0] if picked else None
    return picked or ""


@unreal.uclass()
class LucidBridgeImportEntry(unreal.ToolMenuEntryScript):
    @unreal.ufunction(override=True)
    def execute(self, context) -> None:  # noqa: N802 - UE signature
        path = _pick_bundle_path()
        if not path:
            unreal.log("[LucidBridge] import cancelled — no bundle selected")
            return
        from .importer import import_bundle
        import_bundle(path)


def register_menus() -> None:
    menus = unreal.ToolMenus.get()
    window_menu = menus.find_menu("LevelEditor.MainMenu.Window")
    if not window_menu:
        unreal.log_warning("[LucidBridge] Window menu not found — menu entry skipped")
        return

    entry = LucidBridgeImportEntry()
    entry.init_entry(
        owner_name=MENU_OWNER,
        menu=window_menu.menu_name,
        section="LucidBridge",
        name="LucidBridgeImport",
        label="Lucid Bridge: Import .lucidbundle…",
        tool_tip="Rebuild a Lucid Engine game export as native Unreal assets",
    )
    window_menu.add_section("LucidBridge", label="Lucid Engine")
    window_menu.add_menu_entry_object(entry)
    menus.refresh_all_widgets()
    unreal.log("[LucidBridge] menu registered (Window -> Lucid Bridge)")
