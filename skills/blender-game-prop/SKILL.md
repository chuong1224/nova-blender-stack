---
name: blender-game-prop
description: "Use when the user wants to build a game-ready hard-surface prop in Blender through MCP for Blender (weapon, sword, scabbard, rigid armor, metal accessory, prop): blockout to details, mesh error checks, bake a shared PBR texture set from a high-detail copy to the game mesh, pack ORM and a DirectX normal map, export FBX for Unreal or Unity. Trigger phrases: game-ready prop, hard surface prop, build a sword in Blender, bake normal map, bake 4K textures, export FBX for Unreal, count triangles, game ready weapon, low poly prop; also Vietnamese requests such as lam mon do game-ready, dung kiem trong Blender, xuat FBX cho Unreal, dem so tam giac. Examples - make a game-ready sword and scabbard; bake a texture set for this prop; export FBX for Unreal. Do not use for sculpting or building faces, heads, human bodies, characters or creatures, including low poly characters (use blender-sculpt-triage), for preparing a Superhive listing only (use superhive-asset-listing), or for general Blender questions."
---

# blender-game-prop

> **Version 2.3.1** · Pattern: Sequential Workflow · Type: Code Scaffolding & Templates · Plugin: Nova Blender Stack

## Purpose

Build a **hard-surface item** (weapon, metal accessory, rigid armor, object) into a game-ready asset in Blender, driven through MCP for Blender: blockout → forms with cross-sections and bevels → details → mesh checks → UV → bake a PBR texture set → ORM + DirectX normal → FBX export.

This is work an agent does **well**: the shape can be described with sizes, cross-sections, revolved profiles and cuts. Proven on a sword + scabbard set: 2,976 triangles, 0 mesh errors, a 4K texture set, 2 FBX files with no warnings.

**Do not use this skill for organic forms** (faces, heads, human bodies, creatures): use `blender-sculpt-triage`. **Not for the product page**: use `superhive-asset-listing` once the asset is finished.

## Before you start

| Condition | How to check | If missing |
|---|---|---|
| Blender is open and the MCP for Blender add-on is connected | call `get_addon_status`: it must report `blender_version` and `execute_code` | ask the user to open Blender and press Connect in the N side panel → MCP for Blender |
| Blender is the version the asset will be delivered in | `blender_version` | record the version; a marketplace may require the latest official release |
| The current scene is not unfinished work of the user | `get_scene_info` | an unsaved default scene (only Cube, Light, Camera) may be used; anything else, ask first |
| The working folder is **outside** any git repository | ask, or follow the project convention | `.blend` files and 4K textures are heavy; keep them out of git |

## Workflow: step 0 and 8 build steps

Every step ends with **one look-back image** (`look`) and **one measurement made by a script**. Do not merge several stages into one invisible call.

### Stop rules (every step)

1. **Never change the method silently.** When the method the user asked for, or the one this workflow names (a `lathe` profile, a pattern baked from the high-detail mesh instead of modelled), fails or cannot be done, stop and tell the user: what failed, what you would do instead, and what that changes (triangles, look, time). Continue only after the user agrees. Never swap in another method and report the result as if the plan had been followed.
2. **Two failed fixes, then roll back.** A problem is one measured target that fails: a part off its brief size, a floating part, a black bake channel. One attempt is one change plus its measurement.
   - Before the first attempt, save a restore copy: `bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath("//<item>_before_fix.blend"), copy=True)`. The working file can still be saved when a step needs it (step 6.5).
   - If two attempts do not pass, stop fixing. Reopen the restore copy, save it back under the working file name, and split the problem into a smaller piece.
   - Report both attempts with their numbers. Do not start a third attempt on top of two failed ones.

### Step 0 — Brief and budget

Before building, settle with the user (or take from the design document):

1. Real sizes in metres (for example blade 0.70 m, whole sword 0.93 m).
2. **Triangle budget** for the whole item and for each part.
3. Number of texture sets and their resolution (for example 1 shared 4K set for sword + scabbard).
4. Target engine (Unreal: DirectX normal, ORM; Unity: OpenGL normal).
5. Colour palette and materials (hex).
6. Meaningful English object names: `Sword_Blade`, `Scabbard_Body`… Never leave default names such as `Cube.001`.
7. **Write these numbers to a brief file** (`<item>_brief.json`, next to the `.blend`, outside git) before the first vertex: one entry per part with its size and triangle budget, grouped by assembly. Format and fields: `references/brief-and-gaps.md`. From then on `mesh_check.compare_brief(path)` compares the scene with the file after every stage. A number fixed only in the chat drifts unnoticed: on the real sword set the guard ended 4.7 mm wider and the visible blade 6.4 mm longer than the design numbers, and no step caught it.
8. If the user gives a reference image, ask for **orthographic** front, side and top views, one view per file, plain background. A perspective photo cannot be measured; ask for any missing size in numbers ("the handle is 4 cm wide").

A sample budget from a real run: `references/blockout-and-detail.md`, section "Sample budget".

### Step 1 — File and scene

1. Save the open file (if it is other unfinished work), then create a **new scene** and `save_as` to a separate file for this item. Delete the old scene from the new file, purge orphans.
2. Create collections: one collection per game mesh group (`SWORD`, `SCABBARD`…), plus `HP_DETAIL`, `LIGHTS`, `CAMERAS`.
3. Each group has a **root empty** (`SWORD_Root`…). Asset pose = root at the origin, not rotated. Store the beauty-shot pose separately in a custom property of the empty, so bake and export always return to the asset pose.

### Step 2 — Stage A: blockout

Build with primitives at real size. Take `look` from 2 angles (front, 3/4). Compare sizes with `mesh_check.compare_brief(brief)`: it lists every part off its size by more than `size_tol_mm`, every part missing from the file and every mesh the brief does not list. Run it again at the end of steps 3 and 4.

### Step 3 — Stage B: cross-sections and bevels

- Build with deliberate `bmesh` code, using the functions in `scripts/hard_surface.py`: `lathe` (revolve a profile around an axis, oval cross-section through `sx`, `sy`), `torus` (parametric torus), `put_mesh`, `add_bevel` (angle-limited Bevel + clamp overlap + harden normals + WeightedNormal).
- A 6-vertex diamond blade cross-section (with very thin edge bevels) reads as a bright edge at a low triangle cost.
- **Before beveling, split faces with many vertices** with `split_ngons`: it splits **every** face with more than `threshold` vertices (default 4) into triangles, then joins them back into quads where possible; it does not test concavity. Reason: a large concave polygon (about 13 vertices on the guard) shades into V-shaped notches.

### Step 4 — Stages C/D: details

| Kind of detail | Made with | Why |
|---|---|---|
| Small parts with volume (hanging ring, band, lug, tassel) | real mesh, few segments | the silhouette reads clearly |
| Raised patterns, engravings | ridges in the **high-detail mesh** (`HP_DETAIL`), baked into normal + AO | 0 game triangles |
| Cord wrap, leather grain, stitches, worn edges, grime in grooves | procedural material, then baked into images | 0 triangles, Unreal reads the images |

- Patterns: draw 2D strokes, project each point onto the real surface with `project_to_surface` (ray cast), build tubes with `tube_along`. See `references/blockout-and-detail.md`, section "Patterns projected onto the surface".
- Material masks (stitch positions, worn edges) are computed from **object coordinates**, not from normals (see gotcha 6).
- Hanging parts (tassel, cord): build them straight along the asset axis; rotate them by gravity **only in the beauty-shot pose**.

### Step 5 — Mesh checks and triangle count

Run `scripts/mesh_check.py` → `check(["SWORD","SCABBARD"])` prints JSON for each object and the total: triangles, open edges, non-manifold edges, zero-area faces, loose vertices, duplicate vertices, faces with more than 4 vertices, missing UV, materials.

Then run `mesh_check.gaps([assembly], tol_mm=...)` **once per assembly** (`SWORD`, then `SCABBARD`; a sword sits inside its scabbard with a gap on purpose). It measures the gap in mm between every pair of parts and groups the parts that touch. `mesh_check.check` cannot see a floating part: an earlier test prop passed it with 0 errors while its plate floated 4.631 mm from the body. Read every pair's `kind` (`overlap`, `embedded`, `gap`), not only the gaps; a pair marked `undecided` is within half a sample step above the tolerance and does not count as contact. Cost: usually under a second per assembly; two parallel 0.5 m plates 0.105 mm apart took 23 s for one pair.

Pass thresholds:
- Total triangles ≤ budget.
- 0 non-manifold edges · 0 zero-area faces · 0 loose vertices · 0 duplicate vertices.
- Open edges only in hidden places, **on purpose** (inside the scabbard, inner face of a band, strand cards). List them in the report.
- `gaps`: one group per assembly (`pass: true`), measured in the **asset pose** (`roots_off_pose` empty). Tolerance: one texel, `1000 / px_per_m` mm from `uv_stats` (0.17 mm for the sword set at 5,734 px/m); a smaller gap cannot show in the texture. Before UVs exist, use 0.1 mm.

### Step 6 — UV, high-detail mesh, bake

1. **Apply all modifiers** on the game meshes (`modifier_apply`), then unwrap. The exported file is the applied mesh.
2. Select several objects together → Smart UV Project → `average_islands_scale` → `pack_islands(rotate=True)` into **one** shared image. Measure UV coverage and px/m density with `mesh_check.uv_stats`.
3. `scripts/bake_textures.py`:
   - `make_highpoly(game, merge={game_mesh_name: [pattern_object,...]})` (`game` is the list of game-mesh objects) copies each game mesh into `HP_<name>` and merges a **copy** of each pattern ridge into it (the original ridge object stays, hidden from render).
   - `make_images(prefix, size)` creates 5 images: BaseColor (sRGB), Roughness, Metallic, Normal, AO (Non-Color).
   - `bake(channel, ...)` does **one channel** per call: checks the asset pose, makes the game meshes invisible to rays, sets the AO distance, temporarily links emission on **every** high-detail material for BaseColor/Metallic, writes the image through a target node on **every** game-mesh material (every slot), saves a PNG; when it finishes or fails, it always restores the scene.
   - Every material needs exactly one Principled BSDF linked to the Output.
4. Call `bake` for each channel in a **separate MCP call** (gotcha 13). After each call, measure the mean and coverage of the image with `bake_textures.image_stats`.
5. **At 4K, prefer the background bake.** Save the file in the asset pose (with the `HP_` copies), then run `scripts/bake_headless.py` from a shell: `blender -b <item>.blend --python bake_headless.py -- --prefix T_Sword --size 4096 --folder <textures> --collections SWORD SCABBARD`. It has no MCP wait limit, never saves the `.blend`, writes the PNGs and a `<prefix>_bake.json` with seconds and image stats per channel, and exits 1 on any error (missing collection, no mesh left after `--exclude`, a failed pose or high-detail check), with the error in the JSON; a missing argument exits 2. Then, in the MCP session, `bake_textures.load_baked(prefix, folder)` loads the PNGs for step 7. On the sword set: 5 channels at 4K in one run, 375 s on the CPU, images matching the MCP bake (mean difference ≤ 0.0007). Details: `references/bake-and-export.md`, section "Background bake".

### Step 7 — Pack textures and export

`scripts/game_export.py`:
1. `pack_textures(prefix, folder)` → an ORM image (R = AO, G = roughness, B = metallic) + `Normal_DX` (green channel flipped for Unreal).
2. `final_material(prefix, game, name=None)` → one image-only material (default name `MAT_<prefix>`), replacing every old slot of the game meshes.
3. `triangulate_ngons(game)` → faces with more than 4 vertices become triangles (only then can FBX export tangents).
4. `remove_bake_nodes(game)` removes `BAKE_TARGET` nodes left in the final material. The `HP_` materials keep their node; to clean them too, also call `remove_bake_nodes([bpy.data.objects["HP_" + o.name] for o in game])` after step 7.2.
5. **Before exporting**: return the root empty and hanging parts (tassel, cord) to the asset pose if they were rotated for a shot.
6. `export_fbx(object_names, path)` — `object_names` is a **list of object names**, not a collection. It raises if a root empty is not in the asset pose, or if an object still has an `HP_<name>` copy and its matrix differs from that copy (this catches a tassel still rotated); `-Y` forward, `Z` up, `path_mode='STRIP'`, scale option `FBX_SCALE_NONE` (gotcha 23). Read the log: no line "cannot compute/export tangent space" may remain.
7. Run `mesh_check.check` one last time, then `mesh_check.compare_brief(brief)` and `gaps` per assembly in the asset pose.
8. **When Unreal is available, check the FBX in the engine** before handing over: run the checklist in `references/bake-and-export.md`, section "Check in Unreal" (size in cm against the brief, material slots, triangle count, the import log). The size check is the one that catches a scale error; the log does not.

### Step 8 — Report and handover

Report in three parts: done · checked (measurements quoted exactly) · remaining/risks. List every stop under the stop rules (method changed with the user's agreement, roll-backs) in the remaining/risks part. Attach images: overview, detail close-up, wireframe. To sell the asset → switch to `superhive-asset-listing`.

## Gotchas (paid for in real runs)

1. **Skin + Subsurf for a small ring wastes triangles**: one hanging ring cost 768 triangles. Use `torus()` 10×5 = 100 triangles.
2. **Large concave polygon + Bevel harden normals → V-shaped notches** at the bottom of the guard. Split with `split_ngons` before beveling.
3. **A profile ring with radius 0** at the end of `lathe` creates 11 duplicate vertices. End on a small radius + cap, or merge vertices by distance.
4. **A profile left open at both ends** leaves open edges; accept them only in hidden places on purpose, and list them in the report.
5. **Patterns repeating around an angle need a multiplier**: `atan2` × 1 gives only 1 period around the circumference, so the cord wrap does not show. Multiply by the strand count (for example 6) and the length by the pitch (for example 628 for 1 cm).
6. **Masks from normals (Geometry Normal → Vector Transform) gave wrong results** on a flat oval cross-section and cost many rounds of probing. Use object coordinates: `|x| < 0.5 mm` for the stitch line, `y > 0` for the back face, `|x|` close to half the width for worn edges.
7. **Details placed on the side edge of a flat item are nearly invisible** from the front. Put them on the wide faces.
8. **The Mix node in Blender 4/5 has several sockets with the same name** (`A` float/vector/color). Look sockets up by `identifier` (`A_Color`, `Factor_Float`, `Result_Color`), not by name.
9. **Baking DIFFUSE colour on a metallic material comes out black.** BaseColor and Metallic must be baked as EMIT by temporarily linking the value into Emission.
10. **The temporary Emission link must be made on EVERY material of the HIGH-DETAIL mesh** (the bake source), even when the game mesh uses the same material; the target image sits in the active node on the GAME-mesh materials. Two failures seen, both giving black images at 0%: (a) linking on the final material of the game mesh (the material that reads the baked images itself) and overwriting the old file; (b) taking "high-detail materials minus game-mesh materials" — on the first bake both meshes share materials, so the set is empty.
11. **The world's default AO ray distance is 10 m**: rays hit neighbouring objects and the overlapping mesh, giving dark blotches. Set `scene.world.light_settings.distance` to about 0.003 m for groove AO.
12. **A game mesh overlapping the high-detail mesh must be invisible to rays**: turn off `visible_camera/diffuse/glossy/shadow/transmission/volume_scatter`. Setting `hide_render=True` makes the bake fail with "not enabled for rendering". AO nodes inside materials are affected too (speckled surface).
13. **An MCP call has a wait limit of about 180 seconds**: baking 3 channels at 4K on the CPU goes past it (one channel takes 62–68 s, AO 113–114 s on the sword set). Blender still finishes in the background. One channel per call, or the background bake of step 6.5; after a timeout, check the files on disk (write time) before running again.
14. **Baked images live in memory** ("Baking map saved to internal image"). Call `image.save()` with an explicit path.
15. **Faces with more than 4 vertices stop FBX from exporting tangents** → the normal map is wrong in the engine. Triangulate before exporting.
16. **Long thin UV islands (blade, scabbard) lower the coverage** (31.9% on the sword set). To raise it, cut long islands or repack; state the number in the report.
17. **Default AgX washes out the materials** in a dark studio scene. Set exposure to about −0.5 to −0.7 for check images.
18. **The `look` tool computes wrong bounds for Curve objects** (a 2 m wide frame). Pass `distance` and a mesh as `target`.
19. **High-contrast grinding marks** read as blotchy streaks on the blade from a distance. The planned fix is to keep a narrow roughness band, but it is **not verified** (see `references/bake-and-export.md`, section "Still unsolved").
20. **A merge function must never swallow the user's objects**: `join` deletes the joined objects. `make_highpoly` always merges a copy. Any new merge function must copy first.
21. **Meshes with several materials**: every material slot of a game mesh needs a target node, otherwise the bake fails with "No active image found". The script loops over every slot.
22. **`matrix_world` is not recomputed right away** after setting `location`/`rotation`: comparing matrices at that moment reads old numbers, so the pose check once let a wrongly posed export through in a test run. Call `bpy.context.view_layer.update()` before reading matrices; `check_asset_pose` does it. A hanging part rotated on its own for a shot (tassel, cord) is not caught by that function; `export_fbx` catches it when the part still has an `HP_<name>` copy. Always return hanging parts to the asset pose in step 7.5, before exporting.
23. **The scale option `FBX_SCALE_UNITS` made the mesh 100 times too small in Unreal** when the agent imported it with the Unreal MCP import tool (it uses the older FBX importer): a 2 m box came in 2 cm tall, with no warning in the log. The default editor importer gave the right size for the same file. `export_fbx` now uses `FBX_SCALE_NONE`, measured right through both importers. Always read the size in Unreal (step 7.8).

Details and original measurements for each gotcha: `references/bake-and-export.md`, `references/blockout-and-detail.md`. MCP operating errors (viewport context, wait limits, Blender 5 API changes): `references/mcp-blender.md`.

## Scripts

Load them in the MCP session (they run inside Blender, not in an outside Python):

```python
import sys; sys.path.append(r"<skill folder>/scripts")
import hard_surface, mesh_check, bake_textures, game_export
```

| Script | Main functions | Used in step |
|---|---|---|
| `hard_surface.py` | `lathe`, `torus`, `put_mesh`, `add_bevel`, `split_ngons`, `project_to_surface`, `tube_along` | 2–4 |
| `mesh_check.py` | `check`, `uv_stats`, `gaps`, `compare_brief`, `load_brief` | 0, 2–7 |
| `bake_textures.py` | `game_meshes`, `check_asset_pose`, `make_highpoly`, `make_images`, `bake`, `load_baked`, `image_stats` | 6 |
| `bake_headless.py` | run with `blender -b <file> --python bake_headless.py -- …` (not imported) | 6 |
| `game_export.py` | `pack_textures`, `final_material`, `triangulate_ngons`, `remove_bake_nodes`, `export_fbx` | 7 |

## Output contract

- A separate `.blend` file for the item, saved outside any git repository.
- Game meshes with modifiers applied, English names, UVs, one image-reading material.
- PNG image set: BaseColor, Roughness, Metallic, Normal, Normal_DX, AO, ORM.
- FBX files per group, exported in the asset pose, with no tangent warnings.
- Final mesh-check JSON and UV measurements, the brief file and the final `compare_brief` and `gaps` results.
- A three-part report with images.

## Activation tests

**Positive:**
1. "Make me a game-ready sword and scabbard in Blender." → activates, runs the 8 steps.
2. "Bake a 4K texture set for this shield, then export FBX for Unreal." → activates, goes straight to steps 6–7.
3. "Count the triangles and check the mesh errors of this shoulder armor." → activates, step 5.
4. "Check that no part of this prop is floating." → activates, step 5 `gaps` per assembly.

**Negative:**
1. "Sculpt a female character's face from this photo." → does not activate; use `blender-sculpt-triage`.
2. "Write the English description for the Superhive product page." → does not activate; use `superhive-asset-listing`.
3. "Build me a game-ready low poly character." → does not activate; a character is an organic form, use `blender-sculpt-triage`.
4. "What is the shortcut to enter sculpt mode in Blender?" → does not activate; a general knowledge question.
