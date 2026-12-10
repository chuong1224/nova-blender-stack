# Bake and export — details and original measurements

Read when: doing steps 6–7, or hitting gotchas 9–17.

## Sequence run for real (sword set, 14 game meshes, 1 shared 4K image)

1. Apply all modifiers on the game meshes: 0 modifiers left.
2. Select all 14 objects → Smart UV Project (60° angle) → `average_islands_scale` → `pack_islands(rotate=True, margin=0.002)`. Coverage 31.9%, density 5,734 px/m.
3. `make_highpoly`: 14 `HP_*` copies; the guard merges 4 cloud-scroll ridges, the scabbard throat 2, the chape 2.
4. Create 5 images at 4096².
5. Bake on the **CPU**: Normal 62 seconds; BaseColor about 65 seconds; Roughness about 65 seconds; AO at 24 samples 114 seconds. The GPU was not enabled in Preferences; enabling it is the user's job.
6. Pack ORM, write `Normal_DX`, create the final material, split faces with many vertices, export 2 FBX files: 160,380 bytes and 88,716 bytes, no warnings.

## Check after each channel

`image_stats(name)` prints the mean RGB and the percent of pixels that differ from the background colour:

| Channel | Correct mean (sword set) | Sign of a broken bake |
|---|---|---|
| BaseColor | about 0.22 / 0.19 / 0.16, coverage 40.7% | mean 0 and coverage 0% → Emission linked on the wrong materials (gotcha 10) |
| AO (area with data) | mean 0.957 | mean 0.33 → AO ray distance 10 m (gotcha 11) |
| Normal | about 0.5 / 0.5 / 0.99 | blotches on flat faces → high-detail mesh not in the same pose |

## Incidents, in the order they happened

1. **AO at 10 m**: dark blotchy streaks on the blade. Set `world.light_settings.distance = 0.003` and bake again.
2. **`hide_render=True` on the game mesh** → `Object "Sword_Blade" is not enabled for rendering`. Replaced by turning off the 6 `visible_*` flags.
3. **An AO node inside the silver material** probed the overlapping game mesh → speckled silver. Same fix: turn off the ray flags for every channel.
4. **The Emission linking ran on the game-mesh materials** (after the game mesh had switched to the final material) → a black colour image that overwrote the PNG. The first fix used `hp_mats − lp_mats`, but the eval run on a new item (first bake, both meshes sharing materials) again gave black BaseColor and Metallic at 0%, because that set was empty. **Correct rule: link on all of `hp_mats`.** The script in this skill uses that rule.
5. **One bake call for 3 channels went past 180 seconds** → MCP reported a timeout but Blender finished; the PNG files had a new write time. Since then, one channel per call.
6. **FBX reported "cannot compute/export tangent space"** on 9 meshes (end caps). `triangulate_ngons` and export again: no more warnings, the triangle total stayed at 2,976.

## Background bake (`bake_headless.py`, 01/12/2026)

`bake_headless.py` run on a copy of the sword-set file, saved in the asset pose, Blender 5.3, `-b --factory-startup`, CPU (no GPU selected), 14 game meshes, one shared 4K image. Exit 0.

| Channel | Seconds | Coverage % | Mean |
|---|---|---|---|
| Normal | 65.2 | 26.8 | 0.500, 0.501, 0.991 |
| BaseColor | 63.9 | 40.7 | 0.224, 0.189, 0.163 |
| Roughness | 63.1 | 40.7 | 0.216 |
| Metallic | 63.9 | 18.3 | 0.183 |
| AO (24 samples) | 112.6 | 40.5 | 0.387 |
| **Total** | **375.0** | | |

An earlier run of the same `bake` calls from a test script gave 377.3 s and the same means. Against the PNGs baked through MCP on 30/11/2026 (same 4K size): mean absolute difference 0.0007 (Normal), 0.0001 (BaseColor, Roughness, AO), 0.0 (Metallic); pixels differing by more than 2/255: 1.53 % (Normal), 0.13 % (BaseColor), 0.09 % (Roughness), 0.0 % (Metallic), 0.10 % (AO). At 1K the runner took 42.2 s; `load_baked` then `pack_textures` in another session gave the ORM and `Normal_DX` images.

Exit codes measured: wrong collection name 1, every mesh excluded 1, file in the beauty-shot pose 1 (error written to `<prefix>_bake.json` each time), missing argument 2. Neither `.blend` was saved by any run.

What the run taught:
- **The file was saved in the beauty-shot pose**, so the first run stopped at once on `check_asset_pose` (good). Save in the asset pose before a background bake; `bake_headless.py` exits 1 and writes the error into `<prefix>_bake.json`.
- **After moving the roots back to the origin, 8 `HP_` copies no longer matched their game meshes** (`_check_hp_match`: the tassel and the 7 scabbard parts). The check did its job. In a real run, remake the copies with `make_highpoly` in the asset pose; the test copy was aligned by hand only to time the bake.
- The background process does not see unsaved changes of the MCP session: save first, and do not edit the scene while it runs; load the PNGs back with `load_baked`.
- Background mode in Blender 5.3 still has one window, and `uv.smart_project` ran there (measured). The workflow still keeps steps 1–6.2 in the MCP session, so each step can be checked with `look`; only the bake moves out.

## Still unsolved (written down so nobody thinks it is done)

- A few bright specks along the blade edge: bake edge errors on the 0.8 mm bevel.
- Speckled silver surface from bump noise at scale 900 being too strong.
- High-contrast grinding marks on the blade.
- The sword FBX files were not yet imported into Unreal (test files were; see "Check in Unreal").

## FBX settings used

`use_selection=True`, `object_types={'MESH'}`, `apply_unit_scale=True`, `apply_scale_options='FBX_SCALE_NONE'`, `mesh_smooth_type='FACE'`, `use_tspace=True`, `axis_forward='-Y'`, `axis_up='Z'`, `path_mode='STRIP'`, `add_leaf_bones=False`. Textures are delivered as a separate folder, not embedded.

The scale option was `FBX_SCALE_UNITS` until the Unreal check below; it is now `FBX_SCALE_NONE`.

## Check in Unreal

Measured on 10/12/2026 in Unreal Engine 5.8 with the Unreal MCP plugin, on a test box of 1.0 × 0.5 × 2.0 m (2 material slots, 24 triangles) exported with the axes above. The same file was imported two ways: with the Unreal MCP import tool (`StaticMeshTools.import_file`, which uses the older FBX importer) and with the default editor importer (Interchange, run as an automated import task).

| Scale option | MCP import tool | Default editor importer |
|---|---|---|
| `FBX_SCALE_NONE` (now) | 100 × 50 × 200 cm | 100 × 50 × 200 cm |
| `FBX_SCALE_UNITS` (before) | 1 × 0.5 × 2 cm | 100 × 50 × 200 cm |
| `FBX_SCALE_CUSTOM` | 100 × 50 × 200 cm | 100 × 50 × 200 cm |
| `FBX_SCALE_ALL` | 1 × 0.5 × 2 cm | 100 × 50 × 200 cm |

The import log had no warning in any case. With `FBX_SCALE_NONE`, the material slot names and the triangle count came through unchanged (measured on that file only).

Checklist, with the Unreal MCP tool used for each item:
1. Commit the Unreal project, then import into a folder of its own (`/Game/<Check>/<item>`).
2. List that folder after the import (`AssetTools.find_assets` with an empty `name`). The list returned by `import_file` named only the mesh, although materials were created too.
3. Read the size (`StaticMeshTools.get_bounds`, centimetres) and compare it with the brief. Off by more than 1 %: stop. This is the only item that catches a scale error.
4. Compare material slots (`get_material_slots`) and triangles (`get_triangle_count`, LOD 0) with the Blender file.
5. Read the import log (`LogsToolset.GetLogEntries`, pattern `(?i)fbx|interchange`). No warning is required but not enough.
6. Save the imported assets (`AssetTools.save_assets`) and commit again. Assets imported through MCP are not on disk until then.

Not yet checked in Unreal: textures, the DirectX normal map, the ORM channels.

