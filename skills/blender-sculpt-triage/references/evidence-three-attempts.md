# Evidence: 3 attempts at sculpting a character head through MCP

Read when: the decision gate needs evidence, or you rebuild the reference head blockout.

Context: a stylized female head for a game character (correct anatomy, lightly stylized face and proportions), Blender 5.3, MCP for Blender, a machine with an RTX 3070 8 GB and 64 GB RAM.

## Attempt 1 — built from formulas (about 6 builds)

- Metaballs: dropped at once, the shapes did not blend into each other.
- Distance function with 24 shapes, 1 mm grid, 217,000–228,000 vertices depending on the build (first 227,928, last 217,110), about 45 seconds per build.
- One build was wasted because Blender cached the VDB file with the same name (vertex count 227,928, identical to the previous build).
- The agent's own score: fail. Eyes looked stuck on, lips were two separate blobs, a tube neck, disc ears with no rim, a flat face in profile.

## Attempt 2 — built from proportions measured on the reference image (4 builds)

The user scored attempt 1 as a fail and sent a commercial portrait as the quality reference. Measurements on the reference image (unit = distance between the two pupils, about 63 mm):

| Landmark | Reference | Attempt 1 |
|---|---|---|
| Nose wing width | 0.48 | 0.56 |
| Mouth width | 0.69 | about 0.66 |
| Pupil → base of nose | 0.71 | — |
| Pupil → mouth line | 1.06 | 0.97 |
| Thickness of both lips | 0.36 | about 0.2 |
| Eye width | 0.38 | 0.48 |
| Pupil → chin | 1.64 | — |

Version 2: 30 shapes (lip bow, philtrum, double eyelid, under-eye bags, ear rim, neck muscles), 0.7 mm grid, about 458,000 vertices, about 28 seconds per build. Result: **proportions close to the reference, surface quality still very far** (lips like pads, eyes stuck on, neck muscles as two columns).

## Attempt 3 — redone with the workflow of an outside modeling skill repository (real sculpt brushes)

- Base mesh voxel-remeshed at 0.6 mm: 617,856 quads.
- The first Smooth stroke moved 2,190 vertices, proving that real brushes run through MCP.
- **Eyelid fix by measurement (succeeded):** before the fix, the upper eyelid at height +5 mm sat at −89.7 mm while the eyeball surface was at −90.5 mm, i.e. the eyeball poked 0.8 mm through the lid. After 4 rounds of Inflate: the lid at −91.5 mm, covering about 1 mm outside. The lower lid went from sticking out 4.5 mm to about 2.8 mm relative to the cheek.
- **Lips (broken, the agent's mistake):**
  - Draw at strength 0.7 pushed the lips out 9 mm in one round.
  - Undoing at strength 0.08 removed only 0.07 mm per round.
  - A feedback loop of 11 rounds brought the midline error from 8.91 mm to 0.49 mm, but both sides of the lips turned wavy.
  - Restoring with Shrinkwrap made the lips rough.
- **Six-item score: 3 Close (camera, lighting, colour), 3 Miss (form, surface, material) → fail.**

## Conclusion

Building from formulas or with blind brushes both bring the **proportions** close to the measurements. Neither brings the **surface quality** to artist level: each correcting stroke risks breaking the area next to it, and the agent only sees the surface through snapshots. The right route: a human sculpting by hand, or an openly licensed base body; the agent makes a correctly proportioned blockout and all the work around it.

## Shapes and measurements used (version 2, face towards −Y, pupils at z = 0, units in metres)

| Shape | Type | Center | Semi-axes / radius | smooth-union k |
|---|---|---|---|---|
| Skull | ellipsoid | (0, 0.014, 0.026) | (0.073, 0.093, 0.078) | — |
| Forehead | ellipsoid | (0, −0.042, 0.042) | (0.06, 0.05, 0.056) | 0.022 |
| Face mass | ellipsoid | (0, −0.048, −0.024) | (0.054, 0.048, 0.05) | 0.02 |
| Jaw | ellipsoid | (0, −0.042, −0.068) | (0.045, 0.05, 0.036) | 0.022 |
| Full cheeks (symmetric) | ellipsoid | (0.034, −0.062, −0.028) | (0.026, 0.024, 0.03) | 0.02 |
| Chin | ellipsoid | (0, −0.083, −0.091) | (0.017, 0.015, 0.014) | 0.018 |
| Eyeball | sphere | (±0.0315, −0.079, 0) | 0.0125 | separate object |
| Eyelid | sphere R + 1.5 mm minus an almond opening tilted 7° | | opening (0.0122, 0.012, 0.0054) | 0.0035 |
| Nose bridge | capsule | (0, −0.083, 0.004) → (0, −0.099, −0.031) | 0.0055 | 0.008 |
| Nose tip | sphere | (0, −0.1015, −0.0345) | 0.0078 | 0.004 |
| Nose wing (symmetric) | ellipsoid | (0.0095, −0.0915, −0.039) | (0.0058, 0.0062, 0.0052) | 0.003 |
| Upper lip (2 lobes + middle tubercle) | ellipsoid | lobes (±0.0078, −0.0966, −0.0603) | (0.0138, 0.0056, 0.0048) | 0.0055 |
| Lower lip (2 lobes) | ellipsoid | (±0.0062, −0.0955, −0.0712) | (0.0142, 0.0062, 0.0068) | 0.0065 |
| Neck | capsule | (0, 0.015, −0.07) → (0, 0.03, −0.2) | 0.048 | 0.02 |
