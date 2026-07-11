"""Pure-python core of LucidBridge.

Importing ``unreal`` anywhere in this package is a bug (enforced by CI grep
and by the pytest suite running without an editor).
"""

from .extract import ExtractError, safe_extract
from .idmap import IdMap
from .manifest import BundleManifest, ManifestError, SchemaVersionError, parse_manifest
from .plan import ImportPlan, ImportStep, build_import_plan
from .readiness import (
    BLOCKOUT,
    READY_3D,
    REFERENCE_ONLY,
    derive_character_readiness,
    derive_environment_readiness,
    verify_declared_readiness,
)
from .schema import ValidationError, validate_manifest
from .templates import TEMPLATES, get_template

__all__ = [
    "BundleManifest", "parse_manifest", "SchemaVersionError", "ManifestError",
    "validate_manifest", "ValidationError",
    "safe_extract", "ExtractError",
    "READY_3D", "BLOCKOUT", "REFERENCE_ONLY",
    "derive_character_readiness", "derive_environment_readiness", "verify_declared_readiness",
    "ImportPlan", "ImportStep", "build_import_plan",
    "IdMap",
    "TEMPLATES", "get_template",
]
