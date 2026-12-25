---
name: blender-sculpt-triage
description: "Use when the user wants the agent to sculpt, build or revise a face, head, human body, character or creature (organic forms) in Blender through MCP, to sculpt from a reference image, to make a head or body match a design, to soften a bony face, to fit tight clothes on a body, or to show a head from every side. Trigger phrases: sculpt a character face, can the agent sculpt, clean a generated character mesh, the anatomy looks wrong, clothes look painted on, the mouth sticks out in profile; also Vietnamese requests such as sculpt mat nhan vat, dung than nhan vat, may do bo sat, xoay 360 xem dau nhan vat. Example - can you sculpt my character's face through Blender MCP. It states the agent's real ability first, recommends a route (hand sculpting, an open base body, a measured blockout, or a cleaned generated mesh) and, for a trial, builds and measures the form. Do not use for a hard-surface item such as a weapon or prop (use blender-game-prop), for sculpt shortcut questions, or for general anatomy."
---

# blender-sculpt-triage

> **Version 3.6.0** · Pattern: Domain-Specific Intelligence · Type: Runbooks · Plugin: Nova Blender Stack

## Purpose

Handle a request for "the agent sculpts an organic form" (face, head, human body, character, creature) in Blender through MCP **honestly**:

1. State from the start what the agent can and cannot do.
2. Recommend the right route.
3. If the user still wants a trial, run a bounded trial, with measurements and a score table.

In the first phase of a real project, through MCP the agent tried to sculpt a stylized female character head in **3 attempts, about 10 builds**, and none reached the level of an artist-made reference image. The evidence is in `references/evidence-three-attempts.md`. A fourth head trial improved the mouth and eyelids but still failed the surface and material criteria (4/6). See `references/head-trial.md`. The fifth trial changed the lid and cheek geometry and added separate styling. It also scored 4/6. Use `references/portrait-review.md` to distinguish better presentation from better sculpting. The sixth trial paired two revisions of the same head. It still scored 4/6. The comparison procedure is in `references/paired-review.md`. The seventh trial measured the nose, lip projection and both lid openings (4/6, still below threshold).

Later studies in the same project stopped using brush strokes for the head. A script made for that one head solved the surface; only its last step, the skin between lips and cheek, is part of this skill (`skin_sheet.py`). Each round compared it with one chosen design on a millimetre grid. This came closer, but it is not proof of artist level. The scores came from blind AI reviewers, not from people, and not from the six-item table: 7 out of 10 for softness and 6.5 out of 10 for likeness in profile on the last scored version. It took about fifty revisions with the user judging along the way. The user has now approved the shape of the face, the eyes and the hair, by eye, on renders. No reviewer scored that version, and the colour of the skin and lips is still open. That head is for rendering only (no retopology or expressions). Do not promise this result or a number of rounds.

A body came later. Its outline matched the design at the waist, hips and legs while the shoulders and the back under the jacket were wrong. One AI reviewer scored its anatomy 4 out of 10 on the bare form, and 6 after a rebuild, judged from sections, measurements and pictures in underwear; 7 is a sold indie base mesh. The user has not approved it.

## Core conclusion (tell the user before working)

| What an agent can do through MCP | What an agent cannot do at artist level |
|---|---|
| A blockout with **measured proportions** (eye, nose, mouth, chin distances in units) | **Surface quality**: soft transitions between cheeks, nose and mouth; thick eyelids; lip borders |
| Real sculpt brush strokes (`brush_stroke`) placed precisely by coordinates | The feel of the hand, pen pressure, watching the surface continuously while dragging |
| Fixes one spot at a time **by measurement** (for example the upper lid covering the eyeball by 1 mm) | Many strokes in a row without breaking the area next to them |
| Rebuilds instantly from a formula, saves and rolls back versions | Reaching commercial portrait level |

Say it in plain words: *"I can control Blender, but controlling it does not mean sculpting well. I can make the blockout; artist-level surface quality needs a person sculpting by hand."*

## Decision gate (step 0, required)

Settle 4 things. Infer only what the user already said, and ask for the rest:
- The level needed: is there a reference image; is it artist-made, or is only the form needed.
- The purpose: selling, a game, or just a test.
- Whether the user sculpts by hand.
- Who owns the reference image or design. If it is not the user's own, or they have no right to use it, it is a bar for quality only: never copy the face.

For follow-up work on a head or body already in progress (softening, corrected sections, clothes, a full turn), do not repeat the gate. State the limits in one sentence and start.

Then recommend:

| Situation | Recommended route | Cost to state |
|---|---|---|
| Must reach an artist reference level to sell | **A person sculpting by hand** (the user or a hire). The agent makes a correctly proportioned blockout as the base, plus all the work around it: retopology, rig, shape keys, file export | the user spends time learning, or money hiring |
| Wants the agent to do most of it, accepts lower than the reference | **An openly licensed base body** (for example MakeHuman/MPFB CC0), then adjust it to the proportions | anyone can get the same base body; the value must be in the clothes, hair, rig; credit the open source if the marketplace asks |
| Only needs proportioned forms, to prepare for a sculptor | **Agent blockout** (`sdf_vdb.py`): steps 1 to 4 of the trial workflow, then hand over the file | not for use as a final product |
| The user still wants the agent to try sculpting | **Trial on the single hardest part** (head and face), 4 images, the user scores | one agent session; the result may still fail |
| Wants a whole character fast and accepts a generated look | **Mesh from a 3D generator** (Hunyuan3D, Tripo, Meshy, or the `generate_3d` tool of MCP for Blender), then clean, split, rig and weight it in Blender: **generator route** below | credits or GPU time; one fused, heavy shell that needs cleaning and splitting; the right to sell depends on the generator's licence terms, and Superhive has no rule written for AI content (checked 01/12/2026), only that the seller must be allowed to sell every file |

Respect the user's decision. If there is a trial, follow the **trial workflow** below exactly. For a generated mesh, follow the **generator route**.

## Whole-form review on every route

Before detail work, read references/form-review.md. Review the full silhouette, proportions and primary volumes at intended viewing size. For a character, inspect the neutral head and body in plain material before styling or expression. Correct major shape issues first. Keep a neutral revision separate from expression studies.

### Evidence for facial proportions

Before revising an adult face, read references/facial-evidence.md. Mark the actual profile, check anatomical support, compare compatible sources and test sensitivity before proposing an edit. Retain neutral gaze and expression until overall proportions are approved. For measurement-only requests leave the scene unchanged.

### Profile and eye review

For a calibrated head revision, read references/profile-eyes.md. Compare midline_depth at matched heights and check the actual outline in profile. Keep the outside probes and run lid_columns after modifying a lid. Inspect lash attachment, the wet rim and the gaze from both sides. Pair a full view with matched close-ups and label the endpoints.

### Reversible local shape studies

For different topology, read references/surface-review.md. Use scripts/surface_review.py to align paired landmarks and compare signed depth, coverage and outlines across views. Verify registration on separate anchors and exclude openings. Do not transfer vertices between unrelated meshes.

Before moving a local patch, read references/face-patches.md. Use scripts/face_patch.py to record both sides, preview a connected selection with pins or a smooth band, and inspect new contacts and oriented area. Compare matched expressions on separate copies if a rig exists. Keep measurements read-only unless a trial was requested.

### One chosen design, soft tissue, a full turn

- The user has a design and says the head does not look like it: read references/one-reference.md. Ask who owns the design first; someone else's character or portrait stays a quality bar and is never copied. Follow one design, read both on one millimetre grid, check the mouth corners before pulling the lips back, and use a new blind reviewer each round. After every 3 rounds, show the user and ask whether to go on.
- The user says the face looks bony, hard or old: read references/soft-tissue.md. Use scripts/soft_tissue.py on a duplicate to relax plane edges and fill hollows, and give back the jaw and chin width that relaxing removes.
- The user says that the lips stick out in profile, that the mouth looks pointed in a three-quarter view, or that one line on the cheek looks old, often while the front view is accepted: read references/mouth-and-cheek.md. Use scripts/skin_sheet.py to measure the lips against the line from nose to chin and to solve the skin between lips and cheek as one sheet.
- The user wants a whole body, or says the body does not match the design or its anatomy is wrong: read references/body-from-design.md. Use scripts/mesh_sections.py to judge sections, not only the outline. Rebuild a stance such as standing on heels; do not bend it from another one.
- The user wants tight clothes on the body, or says it looks wrong under the clothes: read references/tight-clothes.md. Use scripts/tight_cloth.py. Cloth spans hollows; the body stays as the design shows it.
- The user wants to see it from all sides, or approval is near: read references/turntable.md. Render a rough turn first, fix what only the back shows, then use scripts/turntable.py and scripts/turntable_video.py.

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
2. **Analyse the reference image first** (if there is one, and after stating the limits). For someone else's image, use the ratios only to learn believable proportions and keep the new face clearly different. Measure proportions in units of **pupil distance**: nose wing width, mouth width, pupil → base of nose, pupil → mouth line, thickness of both lips, eye width, pupil → chin. How to measure: `references/reference-proportions.md`.
3. **Blockout with distance functions** (`scripts/sdf_vdb.py`): combine ellipsoid/sphere/capsule shapes with smooth union and smooth subtraction, compute on a 0.7–1 mm grid, write OpenVDB, extract the surface with the Volume to Mesh modifier. Use a **new** VDB file name for every build (gotcha 2).
   For a stylized human head, read `references/head-trial.md` first. Prefer a continuous face field over separate lip solids. Read `references/portrait-review.md` before choosing a profile. The optional `head_trial.build()` (Lin, built in) performs steps 3 and 4 together in a new empty scene. A private head of your own can be added with `head_trial.register_profile(name, eyes, field, finish)` and built with `head_trial.build(name)`; keep that module outside the plugin. Keep the returned base hidden and work on the copy.
4. **Convert to a clean mesh** with voxel remesh (for example 0.6 mm for a head, about 600,000 quads).
   Review the large forms now. Use form_bounds for static mesh extents and face_balance for calibrated heads of a registered profile. Inspect the profile, front and both three-quarter views. Record what is still wrong before detailing.
5. **Sculpt with real brushes** (interactive 3D View only, never background mode) (`scripts/sculpt_strokes.py`), from large to small: large-radius Smooth → lips, nose, eyes → small folds.
6. **Before every strong stroke, snapshot the mesh** (`snapshot` / `restore`), and measure after (`section`). Correct with a **feedback loop that has a numeric target**, measured along **several lines** (middle and both sides), not only the midline.
   On either supplied head, compare `head_trial.sample(copy)` before and after each stroke with `lip_delta`. For untagged older files pass the correct profile explicitly. Check actual spherical eyes with `check_eyes` when present. Inspect the full grid around both eyes and all five lip sections. Check a neutral render before adding lashes or pigment.
   When comparing two revisions on the same hidden base, read `references/paired-review.md`. Capture `paired_review.checkpoint` with an explicit profile and both spherical eyes at each endpoint. Report chin rise, lip depth and failed probes separately. If no globes exist, use the original skin checks and state which comparisons are unavailable.
   For open eyes and targeted nose, lip or lid work on two calibrated revisions, read `references/facial-sections.md` and use `feature_checkpoint` at both endpoints with `compare_features`. These include the paired checks. Inspect all three nose levels, report the direction of the peak lip change and inspect both eye spans plus lash and rim attachment.
   For the eighth study with full skin and eye materials, use portrait_checkpoint and compare_portraits instead of the feature-only pair. Read references/skin-and-eyes.md before comparing real globe openings and selected shader inputs. Capture the original materials before clay.
   For skin-only trials read references/skin-controls.md. Use skin_checkpoint and compare_skin on the same open-eye material layout before interpreting matched render patches with patch_rgb.
7. **Temporary materials and a camera matching the reference**, render, put side by side with the reference.
   For revisions, review neutral shape and matched portraits before changing the lighting. Check `paired_review.changed_controls` on the two setups and disclose any differences. Keep a relit presentation separate.
8. **Score with the six-item table** (below). Report the real result, including "fail". At most 3 comparison rounds, then the user decides whether to go on.

### Six-item score table

**Pass threshold: at least 5/6 items Match or Close, and no Miss on "Form and proportions" or "Surface detail and transitions".** For someone else's image, score believable form and quality, not likeness; a copied face is a fail. (The original checklist of an outside modeling skill repository uses a threshold of 8/10 over 10 categories; this skill scores only 6 items, so it sets its own threshold.)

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

16. **A correct center section can hide exposed sclera under the outer lid.** Check both sides of the opening. A smooth lower bound on skin depth must fade outside the orbit. A hard cutoff left vertical ridges on the forehead and cheeks.
17. **Cap the neck and smooth profile samples before blending.** The uncapped neck emerged through the crown. Piecewise linear jaw sections left horizontal bands.
18. **Background brush execution crashed Blender 5.3 in a trial.** Keep build and measurement separate from strokes. Save first, use a dedicated interactive window, and follow the stop rules if unavailable.

19. **Eye positions and lid openings belong together.** Reusing one profile's lid mask on a head whose eyes sit deeper invalidates the test. A clean ideal sphere grid is not evidence that the scene eyes fit.
20. **Styling can hide shape errors.** Check the bare profile, then the same camera with skin, eyes, hair and accessories. A brighter eye reflection cannot fix a stiff gaze. Preserve a clean original and keep the quality reference out of the asset.
21. **A ray sample and a moving vertex are different measurements.** Report units and locations separately. Check an upgraded preset against the saved base coordinates, including the ear relief.

22. **A minimum height can accidentally measure the neck.** Restrict the chin region in the calibrated local frame and check the lowest point in profile. A change in minimum Z does not measure anatomical chin length.
23. **Matching camera angles alone can mislead.** A fill reflection hid part of the iris. Record glossy visibility, light sizes and power, and world colour before comparing. The setup check does not inspect shader graphs or guarantee identical renders.

24. **A fixed section is not a moving landmark.** Different nose levels showed opposite depth changes. Inspect the profile before treating a single value as movement of the entire wing.
25. **A covered globe can still look stiff.** Check the opening at three offsets per eye. Keep lash roots and the wet rim aligned after reshaping. Inspect the expression visually.

26. **Verify the sphere against the mesh.** Check each eye at three offsets and inspect gaze in both front and portrait views. The first eighth-study preview looked too far sideways.
27. **A shader change is not proof of better skin.** Compare selected material inputs and use matched neutral and shaded renders. Separate geometry, pigment and material edits when diagnosing a cause.

28. **Change one factor per draft.** Keep the original, pigment-only, material-only and combined renders together. Check geometry and camera before comparing the same patch.
29. **Lower red minus green can mean grey skin.** Inspect the shadow in an oblique view. The ninth trial kept a warmer correction despite a higher patch value.

30. **An expression can hide a proportion problem.** Compare the neutral baseline under balanced lights. A larger smile is not evidence of better anatomy.
31. **Symmetry alone cannot validate a head.** Inspect one-sided samples and the actual outline. A flat chin and a pointed chin can both be perfectly symmetric.

32. **A frontal improvement can hide excess projection.** Check the whole line from nose base through lips to chin before accepting a cheek or jaw edit. A change at fixed Z does not track an anatomical landmark.
33. **Three measured spans can miss a corner defect.** Inspect the dense sweep and outside probes together. Validate the intended pigment region separately when a combined edit changes both shape and colour.

34. **A moving reference line can mislead.** Recheck lip distances against fixed endpoints and compare the actual tissue before changing the mouth.

35. **Pins constrain individual points.** Check surrounding tissue for reverse movement, and keep the back of a thin surface out of the selection.

36. **A landmark detector is not a judge of likeness.** It pulls a stylized face toward an average one and reported a near match that a shared grid disproved.
37. **An average of several designs looks like nobody.** Ask for one.
38. **"The mouth sticks out" can mean the corners sit too far forward.** Measure the visible length of the mouth line in profile before moving the lips.
39. **Relaxing removes jaw and chin width.** Measure it before and after, then restore it as one arc.
40. **Read a material value where the fault is visible.** A term added inside a subtraction made the skin beside the nose shinier instead of duller.
41. **Smoothing with a partial neighbour list prints the outline of the mask on the skin.** Include every neighbour of each moving vertex.
42. **Sixty stills are too few for a smooth turn.** Render 120 and make the images in between.
43. **A matching outline can hide wrong anatomy.** Shoulders half as thick as they should be went unnoticed through three revisions that were checked by outline. Cut sections at the shoulders, the bust and the back.
44. **Underwear hides faults from a reviewer.** Say what the reviewer saw. A verdict on a covered area does not count for that area.
45. **Skin moved outward is not cloth.** It follows every hollow. Use a tension surface.
46. **Do not flatten the body to make cloth look tight.** That moved the fault from the garment into the anatomy.
47. **A bent stance breaks at the joint.** Build feet on heels from their own sections, and a jacket for each stance.
48. **Moving arms can move hips.** Mark the arm along its own line and count the trunk points that moved.
49. **Smoothing a sleeve pulls it into the arm.** Lift it again and measure the clearance in every stance.
50. **Do not change the user's design on your own judgement without saying so at once.** They may want it back.

51. **A bump beside the lips makes a new fold.** Place the lips first, then solve the skin between lips and cheek again as one sheet.
52. **A measurement at fixed heights reads the wrong place once the mouth has moved.** One script reported a lower lip behind the line while it touched it, and the fault stayed for about ten revisions. Find landmarks by their shape.
53. **Two renders that look exactly the same are a warning.** An old joined body was loaded, or an option did nothing. Check which mesh and which light the picture shows.
54. **Test the suspected cause before you name it.** Switch that one step off and measure.
55. **A better overlap with the design can look worse.** Show both versions when the whole shape changed.

## Scripts

```python
import sys; sys.path.append(r"<skill folder>/scripts")
import sdf_vdb as sv, sculpt_strokes as ss, generated_mesh as gm, rig_checks as rc, engine_export as ee
```

| Script | Main functions |
|---|---|
| `surface_review.py` | `align`, `surface`, `sample`, `compare`, `colors` for registered multi-view depth maps |
| `face_patch.py` | `geometry`, `sections`, `front_patch`, `handles`, `band`, `inspect` for reversible local trials |
| `mesh_sections.py` | `cut`, `depth`, `compare`, `draw`: sections of a mesh as numbers against target points, or as line drawings in an SVG file (numpy only) |
| `tight_cloth.py` | `taut`, `pull_out`, `clearance`, `lift`, `smooth_border`: stretched cloth around a trunk, distance to the skin, clean borders (numpy and scipy, outside Blender) |
| `skin_sheet.py` | `lips`, `hollow`, `sheet`: both lips against the line from nose tip to chin, the depth of a valley in a section, and a patch of skin solved again as one smooth sheet (numpy and scipy, outside Blender) |
| `soft_tissue.py` | `read`, `write`, `fade`, `relax`, `fill_hollows`, `half_widths` for softening a dense head on a copy (numpy only) |
| `turntable.py` | `render_turn` writes the stills of one full turn, lights and backdrop included, and restores the scene |
| `turntable_video.py` | run outside Blender: `build` joins the stills into a smooth looping MP4 with made in-between images and reports its evenness |
| `paired_review.py` | `checkpoint` and `compare` measure a pair of calibrated revisions, `setup` and `changed_controls` check selected camera, light and colour controls, `feature_checkpoint` and `compare_features` add nose sections, signed lip change and exposed eye spans. portrait_checkpoint and compare_portraits add globe mesh checks and skin and eye inputs. skin_checkpoint, compare_skin and patch_rgb support controlled skin trials. form_bounds and face_balance support whole-form review. midline_depth measures the fixed central profile and lid_columns scans exposed globe runs |
| `head_trial.py` | `build()` creates a Lin base (or a registered private profile) and sculpt copy, `register_profile` adds a private preset, `sample(obj)` measures exposure and five lip sections, `check_eyes` validates globe calibration and `lip_delta` locates the largest sampled depth change |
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
- If the head follows a design: the reading table (design, previous, new) with its error, the blind scores of both versions, and whether the final version was scored.
- If a head is softened: the untouched original, the copy, clay images before and after, and the jaw and chin widths before and after.
- If the mouth or the cheek is corrected: the `lips` numbers before and after, the front view next to the accepted one, and both profiles and both three-quarter views in clay.
- If a body is built: the section drawings, the comparison with the target points, which targets are estimates, and what every reviewer was shown.
- If tight clothes are made: the widths next to the design at fixed heights, the smallest clearance per garment and stance, and every part that differs from the design on purpose.
- If a turn is rendered: the folder of stills, the video with its report, and the sentence that it is a turn of finished pictures.
- If a trial runs: a `.blend` file, 4 images (front, profile, 3/4, back), an image side by side with the reference, the six-item score table, a list of errors met (including the agent's own) and the remaining work.

## Activation tests

**Positive:**
1. "We have Blender MCP now, can you sculpt a female character's face?" → activates, answers the decision gate first.
2. "Sculpt the character's head from this reference image." → activates, analyses the image, states the limits, recommends a route.
3. "Build a correctly proportioned human head blockout so I can keep sculpting by hand." → activates, takes the blockout route.
4. "Generate a character with Tripo and clean it up in Blender for rigging." → activates, takes the generator route after stating the cost.
5. "The proportions are fine now but her face looks bony. Make it softer." → activates, works on a duplicate and measures the jaw and chin width.
6. "I want to look at the head from every side before I approve it." → activates, renders a rough turn first.
7. "Her outline matches my design but the shoulders look wrong. Fix the body." → activates, cuts sections before editing.
8. "The top looks painted on. It should be stretched tight." → activates, builds a tension surface and leaves the body alone.
9. "The front is fine, but in profile her lower lip sticks out and a line on the cheek makes her look old." → activates, looks at clay from the side, changes depth only.

**Negative:**
1. "Build a game-ready sword and bake the textures." → does not activate; use `blender-game-prop`.
2. "What is the shortcut for the Grab brush in sculpt mode?" → does not activate; a shortcut question.
3. "Where is the sternocleidomastoid muscle?" → does not activate; general anatomy knowledge.
