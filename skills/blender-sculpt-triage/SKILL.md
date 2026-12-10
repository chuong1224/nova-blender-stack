---
name: blender-sculpt-triage
description: "Use when the user wants the agent to sculpt or build a face, head, human body, character or creature (organic forms) in Blender through MCP, or to sculpt from a reference image. Trigger phrases: sculpt a character face, sculpt a human body, sculpt from this image, can the agent sculpt, organic sculpt, brush strokes through MCP, clean a generated character mesh; also Vietnamese requests such as sculpt mat nhan vat, dung dau nguoi bang Blender MCP, agent co sculpt duoc khong. Examples - can you sculpt my character's face through Blender MCP; build a proportioned head blockout for hand sculpting. It states the agent's real ability first, recommends a route (hand sculpting, an open base body, a measured blockout, or a generated mesh cleaned for rigging) and, for a trial, builds SDF blockouts and draws measured brush strokes. Do not use for a hard-surface item such as a weapon, armor or prop (use blender-game-prop), for shortcut questions from someone sculpting by hand, or for general anatomy questions."
---

# blender-sculpt-triage

> **Version 2.4.0** · Pattern: Domain-Specific Intelligence · Type: Runbooks · Plugin: Nova Blender Stack

## Purpose

Handle a request for "the agent sculpts an organic form" (face, head, human body, character, creature) in Blender through MCP **honestly**:

1. State from the start what the agent can and cannot do.
2. Recommend the right route.
3. If the user still wants a trial, run a bounded trial, with measurements and a score table.

This skill comes from a real project: through MCP the agent tried to sculpt a stylized female character head in **3 attempts, about 10 builds**, and none reached the level of an artist-made reference image. The evidence is in `references/evidence-three-attempts.md`.

## Core conclusion (tell the user before working)

| What an agent can do through MCP | What an agent cannot do at artist level |
|---|---|
| A blockout with **measured proportions** (eye, nose, mouth, chin distances in units) | **Surface quality**: soft transitions between cheeks, nose and mouth; thick eyelids; lip borders |
| Real sculpt brush strokes (`brush_stroke`) placed precisely by coordinates | The feel of the hand, pen pressure, watching the surface continuously while dragging |
| Fixes one spot at a time **by measurement** (for example the upper lid covering the eyeball by 1 mm) | Many strokes in a row without breaking the area next to them |
| Rebuilds instantly from a formula, saves and rolls back versions | Reaching commercial portrait level |

Say it in plain words: *"I can control Blender, but controlling it does not mean sculpting well. I can make the blockout; artist-level surface quality needs a person sculpting by hand."*

## Decision gate (step 0, required)

Ask or infer 3 things:
- The level needed: is there a reference image; is it artist-made, or is only the form needed.
- The purpose: selling, a game, or just a test.
- Whether the user sculpts by hand.

Then recommend:

| Situation | Recommended route | Cost to state |
|---|---|---|
| Must reach an artist reference level to sell | **A person sculpting by hand** (the user or a hire). The agent makes a correctly proportioned blockout as the base, plus all the work around it: retopology, rig, shape keys, file export | the user spends time learning, or money hiring |
| Wants the agent to do most of it, accepts lower than the reference | **An openly licensed base body** (for example MakeHuman/MPFB CC0), then adjust it to the proportions | anyone can get the same base body; the value must be in the clothes, hair, rig; credit the open source if the marketplace asks |
| Only needs proportioned forms, to prepare for a sculptor | **Agent blockout** (`sdf_vdb.py`) | not for use as a final product |
| The user still wants the agent to try sculpting | **Trial on the single hardest part** (head and face), 4 images, the user scores | one agent session; the result may still fail |
| Wants a whole character fast and accepts a generated look | **Mesh from a 3D generator** (Hunyuan3D, Tripo, Meshy, or the `generate_3d` tool of MCP for Blender), then clean, split, rig and weight it in Blender: **generator route** below | credits or GPU time; one fused, heavy shell that needs cleaning and splitting; the right to sell depends on the generator's licence terms, and Superhive has no rule written for AI content (checked 01/12/2026), only that the seller must be allowed to sell every file |

Respect the user's decision. If there is a trial, follow the **trial workflow** below exactly. For a generated mesh, follow the **generator route**.

## Stop rules (every route)

1. **Never change the route or method silently.** When the chosen route or one of its steps fails or cannot be done (the generator is off or out of credits, the mesh cannot be cleaned, a brush stroke does not move the surface), stop and tell the user: what failed, what you would do instead, and what that changes (cost, look, time). Continue only after the user agrees. Never switch to another route (for example from a generated mesh to a blockout) and report the result as if the plan had been followed.
2. **Two failed fixes, then roll back.** A problem is one measured target that fails: one lip edge, one joint position, one weight area. One attempt is one complete fix: in the trial, one whole feedback loop of step 6, however many stroke rounds it takes; on the generator route, one change plus its measurement.
   - Before the first attempt, keep a restore point that later steps do not overwrite. In the trial: `ss.snapshot(obj, bpy.path.abspath("//<name>_before_fix.npy"))`, a file apart from the per-stroke snapshots; it only fits while the vertex count is unchanged, so take a new one after a remesh. On the generator route: `bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath("//<name>_before_fix.blend"), copy=True)`. On the blockout route: keep the last formula that passed; a fix is a rebuild with a new VDB name.
   - If two attempts do not pass, stop fixing. Go back to the restore point (a reopened restore copy must be saved back under the working file name) and split the problem into a smaller piece.
   - Report both attempts with their numbers. Do not start a third attempt on top of two failed ones.
   - This limit is per problem. The limit of 3 comparison rounds in the trial is for the whole result.

## Generator route (when the user chooses a generated mesh)

Before spending a credit, tell the user the cost and get a yes. Steps 3–7 were run on a stand-in mesh built to look like generator output (fused, dense, wrong scale and facing, crumbs, detached hands); steps 1 and 2, the generation itself, are **not yet verified** in this project. Details and every measurement: `references/generator-route.md`. When the target is a game engine, also read its section "Engine target" before step 2: settings to pick in the generator (from a published walkthrough, not yet verified here), and the export and engine checks for Unreal (measured on a test character).

1. **Turnaround input:** orthographic front, side and back views, A-pose, **empty hands** (a held object melts into the mesh), each view in its own image slot. A side view put in the back slot gives the character a second face on the back of the head.
2. **Generate, import, look:** one character per generation. Check the scale with the bounding box and take `look` from front, side and back; read which way the face looks from the front image. If the generator also textures the model, unwrap the UVs before texturing and remove baked lighting from the textures. Do not use the generator's own rig on this route: steps 3–7 rebuild the mesh and the rig in Blender. Texturing in the generator may cost extra credits; state that cost with the generation cost. For Unreal, the walkthrough rigs in the generator on the UE5 Mannequin preset and skips Blender; that is another route ("Engine target" in the reference), so ask before taking it.
3. **Clean before any bone** with `scripts/generated_mesh.py`: `inspect` first (pieces and their face counts), then `clean` on a copy: transform and modifiers applied, vertices merged, loose vertices and edges removed, faces outward, `turn_deg` to face −Y, `height_m` to the real height, feet on Z = 0, centred. Set `min_island_faces` **below the smallest real part**: on the stand-in, crumbs had 20 faces and the detached hands 1,352. Crumbs left in skew the floor, the centre and the height. Then `decimate_copy` to the triangle budget and bake the colour from the full mesh onto it.
4. **Keep one skin in one mesh.** Cutting the fused body into head, torso, arms and legs opened 568 edges at the cuts: holes at the neck, shoulders and hips once it moves. Mark the regions with vertex groups instead; split only what is really separate (a coat, a hat).
5. **Rig:** joints into a `joints.json`, bones with Mixamo names (`mixamorig:Hips`…) so Unity maps them. The `rig_checks` functions take bone names as arguments, so they also work with other bone names. Measure joints on the mesh, not only from a proportion table: the table put the wrist 71 mm past the end of the forearm, in the gap before the detached hand. Check with `scripts/rig_checks.py` `joints_inside` in the rest pose: every joint must be inside the mesh. Give the knees a slight forward bend in the rest pose.
6. **Weights:** automatic weights, then the rules: torso and coat get 0 on the arm, forearm and hand bones (the shoulder bone may keep its weight); hands get 1.0 on the hand bones. Measure: raise the arm 80° and read how far the chest moves.
7. **Animate on one rest pose with IK on the legs.** Do not key rotations on bones of the IK chain: hand-set keys bent the knees backwards and the solver kept that bend. Pick the pole angle with `rig_checks.pick_pole_angle` on both thighs (no thigh twist, knee forward; the angles are put back if none qualifies). Turn off "inherit rotation" on the foot bones, or the toes slide and sink. Check with `foot_slide`, `loop_seam` and `lowest_point`. Before export, play one animation with real movement and look for collapsed shoulders, knees bending backwards and clothes passing through the body. Export FBX with the skeleton included and the animations in place (no horizontal root motion), then re-import to check bones, groups, size and frames. For Unreal, export with `engine_export.export_character_fbx` (data in centimetres, armature object named `Armature`) and run "Check in Unreal" in the reference when Unreal is available (gotchas 14–15).

## Trial workflow (when the user chooses an agent trial)

1. **A separate file, outside any git repository.** Create the base object and keep it unchanged; sculpt on a copy `<Name>_Sculpt`.
2. **Analyse the reference image first** (if there is one). Measure proportions in units of **pupil distance**: nose wing width, mouth width, pupil → base of nose, pupil → mouth line, thickness of both lips, eye width, pupil → chin. How to measure: `references/reference-proportions.md`.
3. **Blockout with distance functions** (`scripts/sdf_vdb.py`): combine ellipsoid/sphere/capsule shapes with smooth union and smooth subtraction, compute on a 0.7–1 mm grid, write OpenVDB, extract the surface with the Volume to Mesh modifier. Use a **new** VDB file name for every build (gotcha 2).
4. **Convert to a clean mesh** with voxel remesh (for example 0.6 mm for a head, about 600,000 quads).
5. **Sculpt with real brushes** (`scripts/sculpt_strokes.py`), from large to small: large-radius Smooth → lips, nose, eyes → small folds.
6. **Before every strong stroke, snapshot the mesh** (`snapshot` / `restore`), and measure after (`section`). Correct with a **feedback loop that has a numeric target**, measured along **several lines** (middle and both sides), not only the midline.
7. **Temporary materials and a camera matching the reference**, render, put side by side with the reference.
8. **Score with the six-item table** (below). Report the real result, including "fail". At most 3 comparison rounds.

### Six-item score table

**Pass threshold: at least 5/6 items Match or Close, and no Miss on "Form and proportions" or "Surface detail and transitions".** (The original checklist of an outside modeling skill repository uses a threshold of 8/10 over 10 categories; this skill scores only 6 items, so it sets its own threshold.)

| Item | Match / Close / Miss |
|---|---|
| Camera and framing | |
| Form and proportions | |
| Surface detail and transitions | |
| Materials (skin, lips, eyes; eyebrows, eyelashes, hair if the reference has them) | |
| Lighting | |
| Colour and brightness | |

Real result of the original project: 3 Close (camera, lighting, colour), 3 Miss (form, surface, materials) → **fail** on both parts of the threshold.

## Gotchas (paid for in real runs)

1. **Metaballs blend far too weakly**: the shapes stay separate lumps. Use distance functions with smooth union.
2. **Blender caches volumes by file path**: overwriting a VDB with the same name leaves the mesh unchanged (exactly the same vertex count as the previous build). Use a new name for every build and delete the old files.
3. **Ellipsoid outlines produce "symbols" instead of anatomy**: eyelids from a spherical shell look like goggles; brow ridges and lid folds stick out sideways like wings; lips become two sausages; the mouth mass swallows the lips. Check each shape with a close-up image after every build.
4. **Brush strength is not proportional to displacement**: Draw at strength 0.7 pushed the lips out **9 mm** in one round; subtractive Draw at strength 0.08 removed only **0.07 mm** per round. Start at low strength, measure, then increase.
5. **Without a snapshot before a strong stroke there is no way back**. Save vertex coordinates with `snapshot()` before every Draw/Inflate stroke at strength 0.3 or more.
6. **A feedback loop that measures only the midline distorts both sides** (wavy lips). Measure at least 3 lines (middle, ±8 mm, ±15 mm for lips), with dense sample points about 1 mm apart across areas with a gap.
7. **Restoring an area with Shrinkwrap to the base makes the surface rough**. Prefer `restore()` from a mesh snapshot.
8. **An eyeball poking through the lid** makes the eye look stuck on: measure a vertical section through the eye center against the eyeball sphere; the upper lid must cover about 1 mm outside it.
9. **Colour masks computed from the old shape drift after sculpting** (the lip colour shrinks to a streak). Recompute the masks from the current mesh.
10. **The reference image is someone else's commercial product**: use it as a quality and taste bar, never copy the face; asset marketplaces forbid other people's IP.
11. **The Blender 5.x brush API differs from older versions**: see `references/blender5-brush-api.md` (strokes no longer take `pen_flip`, the radius is `unprojected_size` as a diameter, directions depend on the brush, symmetry lives on `mesh.use_mirror_x`, brushes are picked with `brush.asset_activate`).
12. **Measuring in Sculpt mode reads old numbers**: switch to Object mode before `ray_cast` so the mesh is updated. `section` does this itself.
13. **A hasty conclusion is also a mistake**: the first time, the agent said "I cannot sculpt" before trying. Speak from evidence: run a bounded trial, score it, then conclude.
14. **The usual FBX scale options give a wrong skeleton in Unreal**: through the Unreal MCP import tool, `FBX_SCALE_UNITS` made the whole character 100 times too small and `FBX_SCALE_NONE` gave a right-sized mesh on a skeleton 100 times too small; the default editor importer left a scale of 100 on the root bone. The import log warned about none of it. `engine_export.export_character_fbx` converts the data to centimetres and came in right through both importers.
15. **An armature object not named `Armature` becomes an extra root bone** in Unreal (`Character_Rig` above `root`). Rename it to `Armature` before export.

## Scripts

```python
import sys; sys.path.append(r"<skill folder>/scripts")
import sdf_vdb as sv, sculpt_strokes as ss, generated_mesh as gm, rig_checks as rc, engine_export as ee
```

| Script | Main functions |
|---|---|
| `sdf_vdb.py` | shapes `ellipsoid`, `sphere`, `capsule`; operations `smooth_union`, `smooth_subtract`, `tilt`; `build_mesh(sdf_fn, bounds, step, name)` → `(object, vertex count, seconds)` |
| `generated_mesh.py` | `inspect`, `clean` (on a copy; `min_island_faces` deletes crumbs, `turn_deg`, `height_m`), `decimate_copy` (on a copy, modifiers applied) — generator route, step 3 |
| `rig_checks.py` | `joints_inside`, `pick_pole_angle`, `foot_slide`, `loop_seam`, `lowest_point` — generator route, steps 5–7 |
| `engine_export.py` | `export_character_fbx` (FBX for Unreal with the data in centimetres; undoes its changes, refuses what it cannot convert) — generator route, step 7 |
| `sculpt_strokes.py` | `prepare`, `view`, `pick_brush`, `stroke` (returns the point count and the brush direction set), `segment`, `line`, `arc`, `on_surface`, `path`, `ray`, `section`, `snapshot`, `restore` |

Example distance function for a stylized female head (24–30 shapes, with proportions measured from the reference image): `references/evidence-three-attempts.md`, section "Shapes and measurements used".

## Output contract

- An answer to the decision gate with an "if … then choose …" recommendation.
- Every stop under the stop rules: a route or method changed with the user's agreement, and each roll-back with the numbers of both failed attempts.
- If the generator route runs: the original generated mesh untouched, the `_Clean` and `_LOD` copies, `inspect` numbers before and after, images from front, side and back, the `joints.json`, the `rig_checks` numbers (joints outside, pole angle, foot slide, loop seam, lowest point), the FBX and its re-import check, the Unreal check when Unreal is available, and which of steps 4–7 were done.
- If a trial runs: a `.blend` file, 4 images (front, profile, 3/4, back), an image side by side with the reference, the six-item score table, a list of errors met (including the agent's own) and the remaining work.

## Activation tests

**Positive:**
1. "We have Blender MCP now, can you sculpt a female character's face?" → activates, answers the decision gate first.
2. "Sculpt the character's head from this reference image." → activates, analyses the image, states the limits, recommends a route.
3. "Build a correctly proportioned human head blockout so I can keep sculpting by hand." → activates, takes the blockout route.
4. "Generate a character with Tripo and clean it up in Blender for rigging." → activates, takes the generator route after stating the cost.

**Negative:**
1. "Build a game-ready sword and bake the textures." → does not activate; use `blender-game-prop`.
2. "What is the shortcut for the Grab brush in sculpt mode?" → does not activate; a shortcut question.
3. "Where is the sternocleidomastoid muscle?" → does not activate; general anatomy knowledge.
