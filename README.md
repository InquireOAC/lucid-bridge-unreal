# LucidBridge — Lucid Engine → Unreal Engine

Import a Lucid Engine **`.lucidbundle` game export** and get a native Unreal
project scaffold in one click: rigged cast with animation clips, world collider
+ panorama, map markup (spawns, loot, zone, objectives), the matching game-mode
template scaffolding, Lucid data assets, and a mapping file so re-imports
update in place. Build the world in Lucid — continue production in Unreal
without rebuilding the project from scratch.

> **Download:** grab the latest release from the
> [Releases page](https://github.com/InquireOAC/lucid-bridge-unreal/releases),
> unzip, and copy the `LucidBridge/` folder into your project's `Plugins/`
> directory. (Originally authored as `unreal-plugin/` in the Lucid Engine
> platform repo; this repository is now the home of the plugin.)

## Requirements

- **Unreal Engine 5.3+** (primary target: **5.8**)
- The built-in **Python Editor Script Plugin** enabled
- No compiling — LucidBridge is a content-only plugin (pure Python)

## Install

1. Copy the `LucidBridge/` folder into your project's `Plugins/` directory
   (create `Plugins/` next to your `.uproject` if it doesn't exist).
2. Open the project, enable **Python Editor Script Plugin** (Edit → Plugins),
   restart the editor. LucidBridge itself auto-enables as an installed plugin.
3. Export a game from Lucid Play (game detail page → **Continue in Unreal
   Engine**) and download the `.lucidbundle`.
4. In Unreal: **Window → Lucid Bridge: Import .lucidbundle…** and select the
   file.

## What the import creates

```
/Game/Lucid/<GameName>/
├── Characters/<Name>/      SK_<Name> + Animations/ (per-clip AnimSequences)
├── Environments/<Name>/    SM_<Name>_Collider + T_<Name>_Pano
├── Data/                   DA_Character_* / DA_Environment_* (Lucid meaning)
├── Gameplay/               BP_<Game>GameMode, BP_<Game>Fighter/Pawn, rules JSON
├── Input/                  IA_* actions + IMC_<Game> mapping context
└── Maps/L_<GameName>       level with spawn points + markup markers placed
Content/Lucid/<GameName>/   lucid_mapping.json + ImportReport.md + game_rules.json
```

Every created asset and placed marker carries `lucid.*` metadata tags — the
stable Lucid IDs that make re-imports update in place and future Lucid↔Unreal
sync possible. **Lucid is the source of truth; Unreal is the production
target.**

### Asset readiness (never blocks)

| State | Meaning | Result in Unreal |
|---|---|---|
| `READY_3D` | real geometry in the bundle | imported + placed |
| `BLOCKOUT` | no final mesh yet | labeled proxy with approximate scale |
| `REFERENCE_ONLY` | concept art only | data asset + reference card |

### Game templates

All six Lucid Play templates scaffold a GameMode, pawn base, Enhanced Input
assets, and rules data. **CLASH (fighter)** additionally gets per-fighter pawn
Blueprints wired to their imported meshes and round rules tagged onto the
GameMode. The other five (LAST LIGHT, PROTOCOL, AMONG THE STARS, WANDER,
MYTHOS) list their remaining wiring as TODO lines in the import report.

### Current limits (v0.1)

- GAS: ability definitions are preserved as data (`abilities_*.json` +
  metadata) — compiled GameplayAbility classes are a C++ follow-up.
- Gaussian splats (.spz) are staged/link-listed but not rendered — bring your
  own splat plugin; the collider mesh carries gameplay.
- Film bundles (`project_type: film`) are detected but deferred to the next
  release — use Lucid's pre-viz importer meanwhile.

## Development

```
pip install pytest ruff
pytest            # covers lucid_bridge/core — runs without Unreal
ruff check LucidBridge/Content/Python tests
```

`lucid_bridge/core/` is pure Python (importing `unreal` there fails CI);
`lucid_bridge/ue/` executes core's import plan inside the editor. See
`docs/ARCHITECTURE.md` and `docs/SMOKE_TEST.md`.
