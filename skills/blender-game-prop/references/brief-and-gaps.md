# Brief file and gaps between parts — format and original measurements

Read when: writing the brief in step 0, running `compare_brief` after a stage, or reading a `gaps` result in step 5.

## Brief file (`<item>_brief.json`)

```json
{
 "unit": "m",
 "size_tol_mm": 1.0,
 "gap_tol_mm": 0.1,
 "triangle_budget": 4000,
 "assemblies": {
  "SWORD": {
   "Sword_Blade": {"size": [0.032, null, 0.713], "triangles": 120},
   "Sword_Grip":  {"size": [0.028, 0.0224, 0.17], "triangles": 380},
   "Sword_Pommel": {"triangles": 284}
  },
  "SCABBARD": {
   "Scabbard_Body": {"size": [0.042, 0.017, null], "triangles": 226}
  }
 }
}
```

| Field | Meaning |
|---|---|
| `unit` | `m`, `cm` or `mm`, for every `size` |
| `assemblies` | one key per collection; every mesh in that collection must be listed |
| `size` | `[x, y, z]` along the part's **own axes** in the asset pose, measured on the mesh with modifiers; `null` skips an axis |
| `triangles` | budget for that part; the total goes in `triangle_budget` |
| `size_tol_mm` | allowed size difference per axis (default 1.0) |
| `gap_tol_mm` | contact tolerance passed to `gaps` (default 0.1; one texel once UVs exist) |

**`size` is the whole mesh, hidden parts included.** The real sword blade mesh is 0.713 m: 6.6 mm of it sits inside the guard and 706.4 mm shows above it, against a 0.70 m design number. Write the mesh number (hidden part included), and keep the visible length in a note field if it matters; otherwise the check cannot tell a correct model from a drifted one.

`compare_brief` checks both ways: every part of the brief exists in the file (`missing`), and every mesh of an assembly collection is in the brief (`unlisted`). It returns `failures` as plain sentences and `pass`.

## Original measurements (01/12/2026, Blender 5.3, background mode)

| Case | Expected | `compare_brief` / `gaps` reported |
|---|---|---|
| Synthetic kit: wrong lid height, triangles over part budget, part missing, extra mesh, floating handle, unknown collection, total over budget | 7 failures | 7 failures, one sentence each |
| Real sword set against the design numbers of "Sample budget" | — | blade z +13.0 mm (6.6 mm inside the guard, 706.4 mm visible), guard x +4.7 mm, grip x +1.2 mm; 2,976 triangles ≤ 4,000 |
| Box 2 mm above another | 2.0 mm | 2.0 mm |
| Two crossed ridges (edge to edge), 3.0 mm apart | 3.0 mm | step 5 mm: 3.067 · step 1 mm: 3.003 · step 0.25 mm: 3.001 |
| Part shrunk 1 mm by a Displace modifier, 0.5 mm gap before | 0.5 + 1/√3 = 1.077 mm | 1.077 mm (the evaluated mesh is measured) |
| Small box fully inside a closed box | contact | `embedded` |
| Tang (1 × 0.4 × 12 cm) fully inside a closed grip | contact | `embedded` |
| 2 mm cube floating 3.16 mm past a 5.7° knife edge, both sides | 3.162 mm | 3.162 mm both sides (round 1 said `embedded`: review P1) |
| One object with a piece inside a closed box and a piece 90 mm above it | 90 mm | 90.0 mm (round 1 said `embedded`) |
| Two parallel 0.5 m plates (50 × 50 grid, solidified), 0.105 mm apart, tol 0.1 | 0.105 mm | 0.105 mm, `undecided` at step 0.025 mm, 23.2 s (round 1 with a 0.01 mm floor: 132.8 s, measured by the reviewer) |
| Two spheres, 81,412 vertices in total, 1.5 mm apart | 1.5 mm | 1.5 mm in 4.7–5.6 s (step 1 mm), 17.6–18.9 s (step 0.25 mm), over 3 runs |
| Earlier test prop (body, ring, plate) | — | plate floats 4.631 mm from the body; `mesh_check.check` had passed it with 0 errors |
| Real sword (7 parts), every pair's `kind` read | one group, no `embedded` | one group, 0 `embedded` pairs (round 1 called Guard–Pommel `embedded`) |
| Real scabbard (7 parts) | — | chape 0.127 mm from the body (settled at step 0.025 mm): above 0.1 mm, below one texel (0.17 mm); one group at tol 0.17 mm |
| Same parts, file left in the beauty-shot pose | warning | `roots_off_pose`: `SWORD_Root`, `SCABBARD_Root`; empty in the asset pose |

## How `gaps` decides

1. Surfaces cross (BVH overlap) → `overlap`, gap 0. Faces lying on each other count here.
2. Every connected piece of one part inside another **closed** part → `embedded`, gap 0 (a tang inside a grip). Inside = ray parity: rays along 3 fixed directions, count the surface crossings, odd = inside, majority vote. Two closed shells that overlap inside ONE object (parts joined without a boolean) can make a point inside both read as outside: the result is then a false "floating" alarm, never a hidden gap.
3. Otherwise the gap is the smallest distance from sample points of each part to the other surface. Samples are the vertices plus points along every edge at most `step_mm` apart, so the true gap lies between `gap_mm − step_mm/2` and `gap_mm`.
4. If that range straddles `tol_mm`, the pair is re-sampled at `step_mm/4`, again and again, down to `max(0.01, tol_mm/4)` mm, and only on the edges that can hold a closer point (an edge whose nearer end is more than half its length plus the current gap away is skipped). Each pair reports the `step_mm` it ended on, and `undecided: true` if the finest step still did not settle it.
5. Parts closer than `tol_mm` are linked; `components` lists the linked groups, `floating` the parts whose nearest neighbour is farther than `tol_mm`.

## Mistakes made while building it (do not repeat)

1. **A cap on samples per edge broke the error promise.** A 200-point cap made a 600 mm edge sampled every 3 mm; a 3.0 mm gap read as 3.081 mm even at step 0.25 mm. Removing the cap fixed it. Any speed cap must widen the reported bound too.
2. **"Inside" is only defined for a closed mesh.** The scabbard body is an open tube; the normal test called the throat "embedded" in it. Now the test runs only when the outer mesh has no open edges; the throat then measured 0.088 mm.
3. **A number under half the sample step decides nothing.** The chape first read 0.127 mm at step 1 mm, so the true gap could have been 0. Refinement settled it at step 0.025 mm: still 0.127 mm.
4. **The file was in the beauty-shot pose.** The roots were rotated about 90° for the camera. Rigid root rotation does not change gaps, but a tassel rotated on its own does. Results now carry `roots_off_pose`; measure in the asset pose.
5. `bm.verts[i]` after `bm.from_mesh` needs `bm.verts.ensure_lookup_table()` first (IndexError otherwise).
6. **The sign of the nearest-face normal is not an inside test.** Next to a sharp convex edge (blade edge, guard wing tip) the nearest face can be the other one, and a point outside reads as inside. Round 1 used it on one vertex only: a floating chip next to a knife edge came out `embedded`, and on the real sword the pommel was called embedded in the guard. The independent review found it; the author's eval had listed only pairs of kind `gap`. Fixed with ray parity on one point per connected piece.
7. **Refining whole meshes is slow when two large faces run parallel.** Every edge is then "near"; a fixed 0.01 mm floor cost 70–133 s for one pair. The floor is now `tol/4`, and an unsettled pair says `undecided`.
