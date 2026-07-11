"""Manifest parsing for .lucidbundle archives (schema major 1, incl. v1.2.0
game bundles). Contract: docs/export/BUNDLE_SPEC.md in the Lucid Engine repo.

Readers are version-tolerant: any 1.x.x manifest loads; unknown fields are
ignored (spec §3 forward-compatibility rule). Major >= 2 is refused.
"""

from __future__ import annotations

from typing import Any, Optional

SUPPORTED_MAJOR = 1

GAME_TEMPLATES = ("clash", "last_light", "protocol", "among_the_stars", "wander", "mythos")
READINESS_STATES = ("READY_3D", "BLOCKOUT", "REFERENCE_ONLY")


class ManifestError(Exception):
    """The manifest is structurally unusable."""


class SchemaVersionError(ManifestError):
    """The bundle requires a newer plugin (major version mismatch)."""

    def __init__(self, version: str) -> None:
        super().__init__(
            f"This bundle requires schema v{version} but this plugin supports "
            f"up to v{SUPPORTED_MAJOR}.x.x. Update LucidBridge to load it."
        )
        self.version = version


def _major(version: str) -> int:
    try:
        return int(str(version).split(".")[0])
    except (ValueError, IndexError):
        return -1


class BundleManifest:
    """Typed read-only view over a parsed manifest dict."""

    def __init__(self, data: dict) -> None:
        self._data = data

    @property
    def raw(self) -> dict:
        return self._data

    @property
    def schema_version(self) -> str:
        return str(self._data.get("schema_version", ""))

    @property
    def lucid_version(self) -> str:
        return str(self._data.get("lucid_version", ""))

    @property
    def project_type(self) -> str:
        # Absent ⇒ film (pre-1.2.0 bundles).
        return str(self._data.get("project_type", "film"))

    @property
    def project(self) -> dict:
        return dict(self._data.get("project") or {})

    @property
    def title(self) -> str:
        return str(self.project.get("title", "Lucid Project"))

    @property
    def game(self) -> Optional[dict]:
        game = self._data.get("game")
        return dict(game) if isinstance(game, dict) else None

    @property
    def template(self) -> Optional[str]:
        game = self.game
        return str(game["template"]) if game and "template" in game else None

    @property
    def characters(self) -> list:
        return list(self._data.get("characters") or [])

    @property
    def environments(self) -> list:
        return list(self._data.get("environments") or [])

    @property
    def shots(self) -> list:
        return list(self._data.get("shots") or [])

    @property
    def gameplay(self) -> Optional[dict]:
        section = self._data.get("gameplay")
        return dict(section) if isinstance(section, dict) else None

    @property
    def unreal(self) -> Optional[dict]:
        section = self._data.get("unreal")
        return dict(section) if isinstance(section, dict) else None

    @property
    def remote_refs(self) -> list:
        return list(self._data.get("remote_refs") or [])

    def referenced_paths(self) -> list:
        """Every relative archive path the manifest points at (integrity set)."""
        paths: list = []

        def add(value: Any) -> None:
            if isinstance(value, str) and value:
                paths.append(value)

        for char in self.characters:
            for ref in char.get("reference_images") or []:
                add(ref)
            add(char.get("rigged_model"))
            add(char.get("static_model"))
            add(char.get("abilities"))
            for clip in char.get("animation_clips") or []:
                if isinstance(clip, dict):
                    add(clip.get("path"))
        for env in self.environments:
            for ref in env.get("reference_images") or []:
                add(ref)
            add(env.get("collider_mesh"))
            add(env.get("pano"))
            for splat in env.get("splats") or []:
                if isinstance(splat, dict):
                    add(splat.get("path"))
        gameplay = self.gameplay
        if gameplay:
            add(gameplay.get("lucid_project"))
            add(gameplay.get("game_rules"))
            add(gameplay.get("map"))
        unreal_section = self.unreal
        if unreal_section:
            add(unreal_section.get("import_settings"))
            add(unreal_section.get("claude_md"))
        return paths


def parse_manifest(data: Any) -> BundleManifest:
    """Parse + version-gate a manifest dict. Raises ManifestError family."""
    if not isinstance(data, dict):
        raise ManifestError("manifest.json is not a JSON object")

    version = data.get("schema_version")
    if not isinstance(version, str) or _major(version) == -1:
        raise ManifestError("manifest.json has no valid schema_version")
    if _major(version) != SUPPORTED_MAJOR:
        raise SchemaVersionError(version)

    return BundleManifest(data)
