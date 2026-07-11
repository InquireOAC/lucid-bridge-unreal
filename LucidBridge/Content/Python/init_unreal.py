"""LucidBridge bootstrap — Unreal runs this automatically for enabled plugins
whose Content/Python is on the Python path (Python Editor Script Plugin
required). Registers the Window → Lucid Bridge menu."""

import unreal

try:
    from lucid_bridge.ue.menu import register_menus

    register_menus()
except Exception as exc:  # pragma: no cover - never break editor startup
    unreal.log_error(f"[LucidBridge] failed to initialize: {exc}")
