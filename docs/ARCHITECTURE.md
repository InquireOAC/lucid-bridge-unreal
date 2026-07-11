# LucidBridge architecture

## core / ue split

```
lucid_bridge/
├── core/   pure Python — decisions      (pytest-covered, no editor needed)
└── ue/     editor executors — actions   (verified via docs/SMOKE_TEST.md)
```

`core` owns everything decidable without an editor: manifest parsing +
version gating (`manifest.py`), hand-rolled schema validation (`schema.py`),
zip-slip-safe extraction (`extract.py`), readiness re-derivation
(`readiness.py`), the ordered ImportPlan (`plan.py`), the stable-ID mapping
(`idmap.py`), and the template registry (`templates.py`). CI fails if
`import unreal` appears anywhere in `core/`.

`ue` executes plans: `importer.py` orchestrates
(validate → extract → plan → execute → mapping → report), `assets.py` imports
files + tags `lucid.*` metadata, `level.py` builds the level + markup,
`scaffold/` configures the game-mode template, `menu.py`/`report.py` are the UI.

## Why content-only (no C++)

No `Modules` in the .uplugin ⇒ users install by copying a folder — no
compiler, no engine-version-matched binaries. The cost: Python cannot author
Blueprint graphs or compiled GAS classes, so scaffolding is **assets + CDO
defaults + Enhanced Input + placed actors + data** — exactly the bridge
brief's "template-based scaffolding, not generated graphs" rule. A C++ module
(custom `ULucidCharacterData` classes, compiled GameplayAbilities, Slate
panel) is the planned commercial follow-up.

## UE version matrix (guarded call sites)

| API | 5.3 | 5.8 | Fallback |
|---|---|---|---|
| `AssetImportTask` + Interchange glTF | ✓ | ✓ | — |
| `EditorAssetLibrary.set_metadata_tag` | ✓ | ✓ | skip tag (best-effort) |
| `DesktopPlatformLibrary.open_file_dialog` | varies | ✓ | `EditorDialogLibrary` |
| `InputActionFactory` / `InputMappingContextFactory` | ✓ (5.1+) | ✓ | report line: create manually |
| `DataAssetFactory` (+ class property) | varies | ✓ | JSON sidecar in Content/ |
| `LevelEditorSubsystem.new_level` | ✓ | ✓ | — |
| `SubobjectDataSubsystem` (component wiring) | not used in v0.1 | | mesh path tagged on pawn BP |

## Coordinates

Lucid markup: meters, right-handed, Y-up, +Z forward. Unreal: centimeters,
left-handed, Z-up, +X forward. Conversion (in `core/plan.py::lucid_to_ue`,
covered by tests): `UE.X = z·100, UE.Y = x·100, UE.Z = y·100`.

## Re-import / sync

`Content/Lucid/<Game>/lucid_mapping.json` maps every lucid id to its Unreal
asset path. On import, ids present in the mapping produce `update`-mode steps
(replace_existing import, no duplicates). Orphan detection (`IdMap.diff`) is
in place for the future selective-sync UI; v0.1 never deletes user content —
the ownership rule is: `/Game/Lucid/**` is regenerable, everything else is
user-owned and untouched.
