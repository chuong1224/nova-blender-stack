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

## Still unsolved (written down so nobody thinks it is done)

- A few bright specks along the blade edge: bake edge errors on the 0.8 mm bevel.
- Speckled silver surface from bump noise at scale 900 being too strong.
- High-contrast grinding marks on the blade.
- The FBX files were not yet imported into Unreal.

## FBX settings used

`use_selection=True`, `object_types={'MESH'}`, `apply_unit_scale=True`, `apply_scale_options='FBX_SCALE_UNITS'`, `mesh_smooth_type='FACE'`, `use_tspace=True`, `axis_forward='-Y'`, `axis_up='Z'`, `path_mode='STRIP'`, `add_leaf_bones=False`. Textures are delivered as a separate folder, not embedded.
