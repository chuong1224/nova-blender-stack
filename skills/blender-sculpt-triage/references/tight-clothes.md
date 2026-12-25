# Clothes that are tight

Use this when a garment should look stretched, or when the user says the body under the clothes looks wrong. Make every garment its own object, so an outfit can be changed.

## Do not offset the skin

Cloth copied from the skin and moved out a few millimetres follows every hollow. In the project a top made this way sank 72 mm where the skin itself sank 83 mm, and showed two separate balls. Stretched cloth rests on the high points and runs almost straight across the hollows. On a later body, where the skin sank 64 mm, a top from an earlier version of `tight_cloth.taut` sank 24 mm.

```python
import numpy as np
import tight_cloth as tc                    # numpy and scipy, outside Blender
trunk = skin[(abs(skin[:, 0]) < 160)]       # no arms, no hands
r = tc.taut(trunk, center_y=60, bottom=-450, top=-175, cell=1.5, bands=[(-450, -430)])
top = tc.pull_out(top, 60, r, gap=2.4)      # top: garment points in the same units as the skin
top = tc.lift(top, skin, skin_tri, gap=1.5)  # pull_out alone does not guarantee the gap
c = tc.clearance(top, skin, skin_tri, reach=25)
print(np.nanmin(c), (c < 0).sum(), np.isnan(c).sum())   # smallest, inside the body, not judged
```

- **Skin triangles must face outward, in every separate piece.** `lift` and `clearance` stop when a piece is reversed, also a thin shell with an inner and an outer wall, and loose triangles whose corners lie at exactly the same positions. Pieces made of loose triangles that touch are judged together, so a reversed piece among them can pass: merge the corners within each piece first and keep the pieces separate. The functions cannot judge a nearly flat piece, such as a flat cap, and a patch cut from a hollow looks reversed, so pass the whole trunk.
- **Support:** give only the trunk. With an arm or a hand in it the hem flares out toward them.
- **`bands`** are elastic edges that sit on the skin. Without one, a waistband stood about 30 mm off the back.
- **`hoop`** pulls around the body, **`give`** lets the cloth sink a little. More hoop is flatter.
- **`cell`** also sets the softness: the result is smoothed over about 8 cells, so a coarse cell rounds the peaks and deepens the valley.
- It suits a trunk, a skirt or a top. It cannot follow two separate legs, straps over a shoulder or folds.

## Tension belongs to the cloth

Do not flatten the body to make the cloth look tight. In the project that joined two round masses into one block, and the anatomy review rejected it. Keep the body as the design shows it and let the cloth carry the tension.

## Openings, borders and layers

- Cut belts and openings on the tension surface, along the lines of the design. Then move the strips toward the skin in depth only. Moving them along the normal bends the cut lines.
- Smooth each border by arc length with `smooth_border`. Smoothing point by point leaves teeth wherever triangles are tiny.
- Smoothing shrinks a sleeve into the arm. Run `lift` after every smoothing and measure with `clearance` in every stance.
- Build a jacket again for each stance. A sleeve bent down from arms held out puffed at the shoulder; built in place, it matched the square shoulder of the design.
- In the dressed copy, leave out the skin that lies inside shoes and sleeves and close under a jacket, with a margin, so it cannot come through. Keep the full body in its own file, and bring that skin back before the next outfit.
- A folded hem that touches the skin, and cloth against the arm in the armpit, show up as contact. Decide which contacts are meant and say so.

## Check against the design

Render both in the same stance and at the same scale, side by side, then lay the outline over the design and list widths at fixed heights. A relaxed stance needs its own copy; keep the arms-out copy for rigging.

Replace real brand marks on a pin, a buckle or a print with a mark of your own, and tell the user. If you close or change part of a design on your own judgement, say so at once: it is the user's design, and they may want it back.

If a script takes the skin colour from a height range, it breaks when the seam between head and body moves. In the project the body turned black. Make the script stop when it finds no sample.
