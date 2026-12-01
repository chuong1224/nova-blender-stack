# Generator route — sources, rights check and measurements

Read when: the user picks a generated mesh for a character or creature (decision gate, last row).

## Where the route comes from

A community guide on driving Blender with Claude (a summary of a social-media thread, read 01/12/2026). It reports that characters built in pure code come out as "toy robots", and that a good pipeline takes a mesh from a generator, then cleans, rigs and animates it in Blender. Its steps 1, 2 and 4–7 (turnaround, generation, splitting, rig, weights, animation) are **not verified** in this project. Its step 3 (cleaning) is now a script, tested below.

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

## Not done by the script

- Turning the model to face −Y: look at it, then rotate.
- Splitting the fused shell into head, torso, arms, coat.
- Joints, bones, weights, animation: guide steps 5–7, unverified here.
