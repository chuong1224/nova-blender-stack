# Generator route — sources, rights check and measurements

Read when: the user picks a generated mesh for a character or creature (decision gate, last row).

## Where the route comes from

A community guide on driving Blender with Claude (a summary of a social-media thread, read 01/12/2026). It reports that characters built in pure code come out as "toy robots", and that a good pipeline takes a mesh from a generator, then cleans, rigs and animates it in Blender. Its steps 1 and 2 (turnaround, generation) are **not verified** in this project. Steps 3–7 were run on 01/12/2026 on a stand-in mesh: see "Stand-in run" below.

## Right to sell (checked 01/12/2026)

Superhive pages read: selling guidelines, terms, FAQ, the sell page, the Help Center, "General product guidelines for uploading products", "Understanding product license types". **None mentions AI-generated content.** The only rule that applies is general: the seller must be permitted to sell every asset uploaded, as an original creation or as an adequately licensed asset, and must credit open-source material.

So the answer depends on the generator, not on Superhive:
- Read the licence terms of the generator and of the plan the user is on (free plans often restrict commercial use) **before** generating something meant for sale.
- Keep the generator name, plan, date and prompt or input image with the file.
- Re-check Superhive's pages before listing; a rule may appear later.

## Cost to state before generating

- Hosted generators (Tripo, Meshy, the `generate_3d` tool of MCP for Blender): credits or money per model, 1–3 minutes each.
- Hunyuan3D on the user's own GPU: no credit, but setup and GPU time.
- One generation gives one fused, dense shell: plan for cleaning, splitting into parts and retopology or decimation.

## Cleaning script, measured (01/12/2026, Blender 5.3, background mode)

**Test 1**, a mesh built to fail every check: subdivided, triangulated Suzanne, 400 edges split (duplicate vertices), every face flipped, 5 loose vertices, rotated, scaled 0.3, floating at z = 1.2.

| Number | Before (`inspect`) | After `clean` (copy) |
|---|---|---|
| Triangles | 8,712 | 8,712 |
| Duplicate vertices (0.1 mm) | 185 | 0 |
| Loose vertices | 5 | 0 |
| Connected pieces | 8 | 1 |
| Signed volume (faces outward when positive) | −0.052 m³ | +0.058 m³ |
| Lowest point | z = 0.9445 m | z = 0 |
| Centre of bounding box in X, Y | 0.505, −0.304 m | 0, 0 |

Read the pieces row with care: plain Suzanne already has 3 pieces (head and two eyes). 8 = those 3 + the 5 loose vertices. `clean` removed the 5 loose vertices, and the 0.1 mm merge welded the eyes to the head. **No face island was deleted.** `decimate_copy(clean, 3000)` → 2,998 triangles. The original kept its 4,609 vertices and its location. The signed volume is only reliable for its sign on an open mesh (Suzanne has open eyes; 126 open edges remain).

**Test 2**, crumbs: a closed sphere of radius 0.5 m plus 3 tiny islands of 20 faces each, 0.2 m outside it.

| Call | Pieces after | Size X (m) | Deleted islands (faces) |
|---|---|---|---|
| `clean(o)` | 4 (smallest: 20, 20, 20, 320 faces) | 1.243 (crumbs widen the box) | none |
| `clean(o, min_island_faces=50)` | 1 | 1.0, lowest point z = 0, centre 0, 0 | 20, 20, 20 |

**Test 3**, modifiers: a cube with Subsurf level 2 reads as 192 triangles in `inspect` (the modifier is counted). `decimate_copy` under budget gives 192 triangles and over budget (100) gives 100; both copies carry no modifier, and the source keeps its Subsurf.

## Stand-in run of steps 3–7 (01/12/2026, Blender 5.3 through MCP)

No generator was switched on (Tripo, Meshy, Hunyuan3D and Hyper3D all off), so the input was built to look like generator output: a human body (1.735 m, A-pose) from `sdf_vdb.py`, triangulated, 3,000 edges split, 4 crumbs of 20 faces, turned 90° (face towards +X), scaled ×100 (centimetre/metre mix-up), lifted to z = 15. Treat these numbers as tests of the scripts and the steps, not of a real generator's output. Rows marked *(live)* were measured once in the live MCP session and not re-run; the other rows were re-measured in background mode on a copy of the file (by the scripts and by an independent reviewer).

| Step | Measured |
|---|---|
| 3 `inspect` before | 133,436 triangles, 21 pieces (smallest 2 faces), 2,464 duplicate vertices, 5,878 open edges, height 185.6 "m", lowest point z = 15.0 |
| 3 `clean(min_island_faces=50, turn_deg=-90, height_m=1.7346)` | 3 pieces left: body 130,600 faces and **two detached hands of 1,352 faces each** (kept: real parts); 4 crumbs of 20 faces removed; 0 duplicate vertices, 0 open edges, 0 non-manifold edges, 0 zero-area faces; size 1.289 × 0.285 × 1.735 m; feet on z = 0; centre 0, 0 |
| 3 `decimate_copy(…, 20000)` | 20,000 triangles, 0 open edges, same size |
| 4 split into 6 parts by position | 568 open edges at the cuts (Head 55, Torso 252, arms 45 and 48, legs 84 and 84) |
| 5 joints *(live: angle, 0.505 m)* | arm angle fitted on the mesh: 44.4° (built 45°); a proportion table (Drillis & Contini) put the wrist 0.576 m from the shoulder, the forearm ends at 0.505 m: both wrists OUTSIDE the mesh; placed from the mesh: 0 of 22 joints outside |
| 5 armature | 22 bones, Mixamo names, one root `mixamorig:Hips` |
| 6 automatic weights | 0 of 10,006 vertices without weight; both detached hands already 1.0 on the hand bones (249 and 250 vertices) |
| 6 torso rule *(live)* | arm raised 80°: chest moved 1.76 mm (5 vertices) with automatic weights, 0 after removing arm, forearm and hand weights from 12 chest vertices. No coat on the stand-in, so the "coat stretches" case of the guide is still untested |
| 7 FK only (hips down 50 mm, knee angles keyed by hand) *(live)* | foot slid 0.5 mm in the plane but rose or sank 16.4 mm; the keyed thigh rotation bent the knees **backwards** (knee 136.6 mm behind) |
| 7 IK on the legs, FK keys kept *(live)* | knee still bent backwards whatever the pole angle (no twist only at −90°: knee 138.9 mm behind) |
| 7 IK, FK keys removed | pole −90°: no thigh twist, knee 113.9 mm forward of its rest position; ankle moved 0.0 mm in the plane, 0.03 mm in height |
| 7 foot inherits rotation | toes slid 30.35 mm and sank 44.09 mm; mesh 15.0 mm under the floor at the lowest frame |
| 7 foot inherit rotation off | toes 0.0 mm / 0.03 mm; lowest vertex −0.1 mm; loop seam (frame 1 vs 25) 0.0 mm |
| FBX export + re-import | 726,108 bytes; 22 bones, all `mixamorig:`; 22 vertex groups; 20,000 triangles; size 1.289 × 0.285 × 1.735 m |
| FBX animation | keys came back on frames 2–25 for a 1–24 export: with `bake_anim_simplify_factor=0` the re-import equals the source shifted by exactly one frame (0.0 mm); with the default simplify the lowest hip height was 1 mm off *(live)*. Seen in Blender's importer. In Unreal 5.8 (both importers, test character, 24 frames) the first key held Blender's frame 1 and the lowest pelvis key fell on Blender's frame 12: no shift. Not checked in Unity |

`rig_checks.py` reproduced the hand measurements in background mode on a copy of the file: joints outside 0 (and both table wrists outside), pole −90° chosen, foot slide 0.0 / 0.03 mm, seam 0.0 mm, lowest −0.1 mm; with foot rotation inherited again: 30.35 / 44.09 mm and −15.0 mm.

## Engine target

Two sources. The generator settings come from a published walkthrough of Claude driving Unreal Engine 5.8 through MCP, which turns a Tripo character into the player character of a small game (read 10/12/2026); **they are not verified here**, because no generator was switched on. The Unreal import part was **measured** on 10/12/2026 in Unreal Engine 5.8 with the Unreal MCP plugin, on a 1.80 m test character (8 bones, 2 material slots, a 24-frame action that lowers the pelvis 10 cm), not on a generated character.

The walkthrough textures **and rigs** the character in the generator, then imports it into Unreal; it does not clean or rig in Blender. That is a different route from steps 3–7 of this skill, which rebuild the mesh and the rig. Choosing it is a route change under the Stop rules: tell the user, state the extra credits for texturing and rigging, and get a yes.

In the generator (items 2 and 3 also apply on this skill's route; items 4–6 only on the walkthrough's route):
1. Generate from front, side and back views of the same character (step 1 above).
2. Unwrap the UVs (Smart UV) **before** generating textures: saving a new UV layout can remove the existing textures.
3. Generate the textures with baked lighting removed ("Remove Lighting"), so baked highlights do not fight the engine's lighting.
4. For Unreal, rig as a humanoid with the UE5 Mannequin skeleton preset. The walkthrough calls this the choice that saves retargeting later.
5. Preview at least one animation with real movement. Look for collapsed shoulders, knees bending backwards and clothes passing through the body.
6. Export FBX with the skeleton included and the animations in place.

### Export for Unreal (measured)

Blender works in metres; Unreal in centimetres. The usual FBX scale options keep metre-sized bones in the file and put the ×100 into a scale. Same test character, two importers: the Unreal MCP import tool (`SkeletalMeshTools.import_file`, which uses the older FBX importer) and the default editor importer (Interchange, run as an automated import task):

| Export | MCP import tool | Default editor importer |
|---|---|---|
| `FBX_SCALE_UNITS` | mesh 1.8 cm tall, pelvis 0.92 cm above the root: all 100 times too small | mesh 180 cm, root bone scale 100, pelvis 0.92 under it |
| `FBX_SCALE_NONE` | mesh 180 cm but pelvis 0.92 cm above the root: mesh and skeleton disagree | mesh 180 cm, root bone scale 100, pelvis 0.92 under it |
| `engine_export.export_character_fbx` (data in cm) | mesh 180 cm, root scale 1, pelvis 92 cm, keys moved 10 cm | the same |

`export_character_fbx(armature_name, path)` converts the data to centimetres for the export (scene unit scale 0.01, armature scale ×100 applied to the armature and its child meshes, pose-bone location keys ×100 on a copy of the action), exports with `FBX_SCALE_NONE`, then undoes each change on its own (scale, unit scale, action and slot, selection) and returns the largest mesh-vertex difference after the restore (measured 6e-8 m; bones and the action are restored but not compared). It refuses, before touching anything: an armature scale other than 1, a scene unit scale other than 1.0, a call outside Object mode, shared armature or mesh data, an object hidden, unselectable or outside the view layer, a child mesh with a modifier other than Armature, Subdivision Surface or Triangulate (their settings may hold lengths that would not be scaled), a mesh whose parent type is not Object, a bone constraint that holds a length (drivers are not checked), NLA tracks, or object-level location keys. Measured: two exports in a row gave the same vertices and bone heads within 6e-8 m; an export that failed after the scene was converted (folder could not be created) left unit scale 1.0, armature scale 1, the 1.80 m height and the original action; shared armature data, a Solidify modifier, a Limit Location constraint, a hidden mesh and an NLA track were each refused with no file written.

**Name the armature object `Armature`.** With any other name Unreal adds one extra root bone named after the object (measured: `Character_Rig` above `root`, 9 bones instead of 8); the function returns that name in `extra_root_bone`. Facing: exported with `-Y` forward, the character's bounding box centre sat 6.5 cm toward +Y in Unreal, on the same side as the UE5 Mannequin's (+6.9 cm). The test character's nose and toes point forward, so this reads as both facing +Y in mesh space; it is an inference from the bounding box, not a direct measurement of the face.

### Check in Unreal

1. Commit the Unreal project, then import into a folder of its own. It must come in as a Skeletal Mesh. For later animation files, pick the existing skeleton and import animations only.
2. List that folder after the import (`AssetTools.find_assets` with an empty `name`): the list returned by `import_file` named only the mesh, although the skeleton, the animation and the materials were created too.
3. Read the height (`SkeletalMeshTools.get_bounds`, centimetres) and compare it with the real height and with the Mannequin (`SKM_Manny_Simple`: 180.5 cm). The mesh size alone does not prove the skeleton is right: with `FBX_SCALE_NONE` the mesh was right and the skeleton 100 times too small. Check a bone too, for example the pelvis height from an animation key.
4. Bones (`get_bone_names`): the right count, names and order; no extra root bone.
5. Material slots (`get_material_slots`) match the Blender file.
6. Animation length (`ObjectTools.get_properties` with `SequenceLength`, `NumberOfSampledKeys`): 24 frames at 30 fps gave 24 keys and 0.767 s. Check the first and last frame, and the frame of the lowest pose.
7. Read the import log (`LogsToolset.GetLogEntries`, pattern `(?i)fbx|interchange`). It showed no warning in any of the cases above, including the broken ones.
8. Play it (walkthrough item, not yet run here): the character idles, walks, runs, jumps and turns without sliding or snapping to a T-pose, and the feet do not slide during walk and run.
9. Save the imported assets (`AssetTools.save_assets`) and commit again.

## Not done by the script

- Deciding which way the model faces: read it from an image, then pass `turn_deg`.
- Splitting the fused shell into head, torso, arms, coat.
- Joints, bones, weights, animation: scripted checks live in `rig_checks.py`; building the rig stays an agent step.
