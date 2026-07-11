"""lucid_mapping.json — the stable-ID ↔ Unreal-asset-path map that makes
re-imports update in place instead of duplicating (BUNDLE_SPEC §9.5).

Shape:
{
  "mappingVersion": "1.0",
  "projectId": "<lucid game/project id>",
  "lastImportedAt": "<iso8601>",
  "bundleSchemaVersion": "1.2.0",
  "entities": {
    "<lucid_id>": { "kind": "character", "unrealPath": "/Game/Lucid/...", "readiness": "READY_3D" }
  }
}
"""

from __future__ import annotations

import json
import os
from typing import Optional

MAPPING_VERSION = "1.0"


class IdMap:
    def __init__(self, project_id: str = "", entities: Optional[dict] = None,
                 last_imported_at: str = "", bundle_schema_version: str = "") -> None:
        self.project_id = project_id
        self.entities: dict = entities or {}
        self.last_imported_at = last_imported_at
        self.bundle_schema_version = bundle_schema_version

    # ── persistence ──
    @classmethod
    def load(cls, path: str) -> "IdMap":
        """Load a mapping file; a missing/corrupt file yields an empty map."""
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            return cls()
        if not isinstance(data, dict):
            return cls()
        entities = data.get("entities")
        return cls(
            project_id=str(data.get("projectId", "")),
            entities=dict(entities) if isinstance(entities, dict) else {},
            last_imported_at=str(data.get("lastImportedAt", "")),
            bundle_schema_version=str(data.get("bundleSchemaVersion", "")),
        )

    def save(self, path: str) -> None:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        data = {
            "mappingVersion": MAPPING_VERSION,
            "projectId": self.project_id,
            "lastImportedAt": self.last_imported_at,
            "bundleSchemaVersion": self.bundle_schema_version,
            "entities": {k: self.entities[k] for k in sorted(self.entities)},
        }
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
            fh.write("\n")

    # ── queries ──
    def get(self, lucid_id: str) -> Optional[dict]:
        entry = self.entities.get(lucid_id)
        return dict(entry) if isinstance(entry, dict) else None

    def record(self, lucid_id: str, kind: str, unreal_path: str, readiness: str = "") -> None:
        self.entities[lucid_id] = {
            "kind": kind,
            "unrealPath": unreal_path,
            "readiness": readiness,
        }

    def diff(self, incoming_ids: set) -> dict:
        """Classify an incoming bundle's ids against this mapping."""
        existing = set(self.entities)
        return {
            "new": sorted(incoming_ids - existing),
            "existing": sorted(incoming_ids & existing),
            "orphaned": sorted(existing - incoming_ids),
        }
