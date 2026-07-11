# LucidBridge manual smoke test (UE 5.8)

Mirrors the bridge brief's §13 verification scenario. Run on a real Unreal
install for every release — the pytest suite covers planning, not the editor.

## Setup

1. Create a **clean** UE 5.8 project (Blank, Blueprint, no starter content).
2. Copy `LucidBridge/` into `<Project>/Plugins/`, enable **Python Editor
   Script Plugin**, restart.
3. Confirm the Output Log shows `[LucidBridge] menu registered`.
4. Get a CLASH bundle: either export a real game from Lucid Play, or use
   `fixtures/clash_sample.lucidbundle`.

## Import pass

5. **Window → Lucid Bridge: Import .lucidbundle…** → select the bundle.
6. Confirm the import report dialog appears with no errors.

Assert in the Content Browser (`/Game/Lucid/<Game>/`):

- [ ] Folder tree: `Characters/ Environments/ Gameplay/ Maps/ Data/ Input/`
- [ ] `SK_<Fighter>` skeletal mesh + `Animations/A_*` per bundled clip
- [ ] `SM_<World>_Collider` + `T_<World>_Pano` (READY_3D environment)
- [ ] `DA_Character_*` / `DA_Environment_*` data assets (or JSON sidecars, per report)
- [ ] `BP_<Game>GameMode`, `BP_<Game>Fighter`, per-fighter `BP_<Name>`
- [ ] `IA_Move / IA_Jump / IA_Attack / IA_Block` + `IMC_<Game>`
- [ ] Right-click any created asset → Asset Metadata shows `lucid.id`

Assert in the level `Maps/L_<Game>`:

- [ ] PlayerStarts at the map.json spawn coordinates (or the default ring)
- [ ] TargetPoint markers for loot/objectives/zone with `lucid.*` actor tags
- [ ] Blockout cubes / reference cards for degraded entities, labeled

Assert on disk (`Content/Lucid/<Game>/`):

- [ ] `lucid_mapping.json` lists every lucid id → asset path
- [ ] `ImportReport.md` matches the dialog
- [ ] `game_rules.json` + `abilities_*.json` copied

## Behavior pass

- [ ] Set `BP_<Game>GameMode` as the level's GameMode override → **PIE
      launches** and possesses the scaffold pawn at a Lucid spawn point.
- [ ] CLASH: GameMode metadata shows `lucid.rules.roundsToWin` /
      `lucid.rules.roundTimer` matching the forge settings.

## Re-import pass (idempotence)

7. Run the same import again on the same project.

- [ ] Report says N steps "update existing assets in place"
- [ ] No duplicate assets (no `SK_Lyra1`, no second `L_<Game>` level)
- [ ] `lucid_mapping.json` timestamps updated, ids unchanged

## Degradation pass

8. Re-zip the bundle with a character's `model.glb` deleted → import.

- [ ] Import completes (no crash); report notes the degradation
- [ ] That character lands as reference card / blockout instead
