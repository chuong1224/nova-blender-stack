# Hard-surface blockout and detail — details and original measurements

Read when: fixing the budget (step 0), building stages A–D (steps 2–4), or hitting gotchas 1–8 or 18.

## Sample budget (straight sword + scabbard, run for real)

| Part | Triangles | Notes |
|---|---|---|
| Blade (6-vertex diamond cross-section, 8 rings, pointed tip) | 94 | blade 0.70 m, 3.2 cm wide at the base, tapering to 2.7 cm, tip drawn in over the last 3 rings |
| Guard (curved wing profile, extruded along y, beveled) | 348 | 7.5 cm wide, 2.6 cm thick in the middle → 1.6 cm at the wing tips |
| Bronze collar (16-segment lathe, 1 : 0.8 oval cross-section) | 252 | |
| Grip (12 rings, slight waist) | 380 | 17 cm long, 2.8 × 2.24 cm cross-section |
| Mushroom pommel (capped bottom) | 284 | |
| Tassel ring (torus 10×5) | 100 | Skin + Subsurf once cost 768 |
| Tassel (knot + 20 round 4-sided strands) | 638 | 3 flat cards cost only 70 but looked fake |
| Scabbard body (12 segments, flat oval cross-section, semi-axes 2.1 × 0.85 cm, i.e. 4.2 × 1.7 cm across) | 226 | |
| Scabbard throat (with an inward recess) | 178 | |
| 2 middle bands + 2 hanging lugs | 344 | 72 per band, 100 per lug |
| Scabbard chape | 132 | |
| **Total** | **2,976** | budget 4,000 |

A script counted these numbers after applying modifiers.

> Measured on the finished file (01/12/2026, `mesh_check.compare_brief`): the size numbers above are the **design** numbers. The model ended with a 0.713 m blade mesh (6.6 mm inside the guard, 706.4 mm visible), a 7.97 cm guard and a 2.92 × 2.34 cm grip; the scabbard body matches (4.2 × 1.7 cm). The triangle counts are measured. Write sizes into a brief file from now on: `references/brief-and-gaps.md`.

## Stage order (from a mecha modeling guide, hard-surface part)

1. **A — blockout**: boxes and cylinders at real size. Only to fix proportions and the relations between parts.
2. **B — secondary forms**: real cross-sections (diamond, oval), lathe profiles, angle-limited bevels.
3. **C/D — details**: bands, rings, lugs, tassel; patterns go into the high-detail mesh.
4. After each stage: `look` (front + 3/4 views, or a close-up of the part just made) and count triangles.

## Lathe profiles (`lathe`)

- A profile is a list of `(radius, z)` from bottom to top. `sx`, `sy` squash the cross-section into an oval, for example the grip `sx=1.0, sy=0.80`; the scabbard `sx=0.021, sy=0.0085` when the profile is given as ratios.
- A throat with a recess: the profile goes **outwards, then turns back inwards**, for example `(0.86, 0.010) → (0.86, 0.002) → (0.95, 0.000) → (1.07, 0.000) → …`, with no cap at the top.
- A pointed or round end: do not finish on a radius of 0 (it creates 11 duplicate vertices at 12 segments); stop at a small radius and cap it.

## Guard from a flat profile

1. Draw half of the profile (x, z) and mirror it into the full profile.
2. Make one face and extrude it along y.
3. Set the thickness from abs(x) (thick in the middle, thin at the wing tips).
4. **Split the concave polygon** (`split_ngons`); about 40 faces remain at this point.
5. `add_bevel(width=0.0012, segments=2, angle=35)`.

## Patterns projected onto the surface

For cloud scrolls, engraved letters, raised borders:

1. Draw 2D strokes in the view plane (for example x, z for the front face).
2. A traditional cloud scroll: **two spirals turning in opposite directions, joined by a curved tail**. A single spiral looks like an "@" sign.
3. `project_to_surface(o, points2d, axis="y", side=-1)` for the front face, `side=+1` for the back.
4. `tube_along(name, [stroke1, stroke2], radius=0.00045)`, i.e. a raised ridge of about 0.45 mm.
5. Put the tubes in the `HP_DETAIL` collection. Tubes are only merged into the high-detail mesh, never into the game mesh.

## Material masks from coordinates

| Detail | Mask (object coordinates) |
|---|---|
| Stitch line down the middle of the scabbard back | `y > 0` and `abs(x) < 0.0005` × dashes `fract(z × 180) < 0.6` (stitch about 3.3 mm) |
| Worn leather edge | `(abs(x) − 0.0168) × 400`, clamped 0–1 |
| Bright blade edge | `abs(x) / w(z) > 0.80`, with `w(z) = 0.016 − 0.0038·z` |
| Cord wrap on the grip | `max(abs(sin(6·θ + 628·z)), abs(sin(6·θ − 628·z)))` with `θ = atan2(y, x)` |

## Beauty-shot pose and asset pose

- Asset pose: root empty at the origin, not rotated; hanging parts straight along the axis.
- Beauty-shot pose: store the root empty's `(location, rotation)` in the custom property `beauty_pose`; rotate hanging parts with a quaternion so their local −z axis points down in world space.
- **Always bake and export in the asset pose**, because the high-detail mesh is created in that pose.
