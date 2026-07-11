"""LucidBridge — import Lucid Engine .lucidbundle exports into Unreal Engine.

Layout:
    core/  — pure Python (NO ``unreal`` imports): parsing, validation, safe
             extraction, readiness, import planning, id mapping, templates.
             Fully covered by pytest outside the editor.
    ue/    — thin executors that drive the Unreal editor from a core plan.

UE support: 5.3+ (Interchange glTF path), primary target 5.8.
"""

__version__ = "0.1.0"

# Manifest schema majors this plugin can read (see core/manifest.py).
SUPPORTED_SCHEMA_MAJOR = 1
