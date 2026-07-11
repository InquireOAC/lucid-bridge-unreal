"""Asset readiness (BUNDLE_SPEC §9.3): re-derive each entity's state from the
files actually present after extraction. The manifest's declared readiness is
trusted-but-verified — mismatches are reported, and the DERIVED state drives
the import plan so a missing file degrades instead of crashing.
"""

from __future__ import annotations

READY_3D = "READY_3D"
BLOCKOUT = "BLOCKOUT"
REFERENCE_ONLY = "REFERENCE_ONLY"


def derive_character_readiness(entry: dict, files_present: set) -> str:
    if entry.get("rigged_model") in files_present:
        return READY_3D
    if entry.get("static_model") in files_present:
        return BLOCKOUT
    return REFERENCE_ONLY


def derive_environment_readiness(entry: dict, files_present: set) -> str:
    if entry.get("collider_mesh") in files_present:
        return READY_3D
    if entry.get("pano") in files_present:
        return BLOCKOUT
    return REFERENCE_ONLY


def verify_declared_readiness(manifest, files_present: set) -> list:
    """Compare declared vs derived readiness. Returns report lines."""
    notes: list = []
    for char in manifest.characters:
        declared = char.get("readiness")
        derived = derive_character_readiness(char, files_present)
        if declared and declared != derived:
            notes.append(
                f"character {char.get('name', char.get('id'))}: declared {declared} "
                f"but files support {derived} — importing as {derived}"
            )
    for env in manifest.environments:
        declared = env.get("readiness")
        derived = derive_environment_readiness(env, files_present)
        if declared and declared != derived:
            notes.append(
                f"environment {env.get('name', env.get('id'))}: declared {declared} "
                f"but files support {derived} — importing as {derived}"
            )
    return notes
