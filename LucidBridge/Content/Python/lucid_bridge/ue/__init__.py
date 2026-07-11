"""Editor-side executors for LucidBridge. Everything here may ``import unreal``
and must only be imported inside the Unreal editor (init_unreal.py / menu).
The decision logic lives in lucid_bridge.core — these modules execute plans.

Every unreal.* call site that varies across UE 5.3–5.8 is wrapped behind a
hasattr guard with a report-line fallback (ARCHITECTURE.md lists them).
"""
