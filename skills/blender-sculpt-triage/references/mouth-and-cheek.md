# A mouth that sticks out, a cheek line that looks old

Use this on a head in progress when the user says, about a side view, that the lips stick out, that the mouth looks pointed, or that a line on the cheek makes the face old. Work on a copy of a dense static mesh. The core conclusion of the skill still applies.

## Look first, in clay

Hide the hair and the skin colour. Render both profiles and both three-quarter views next to the last version. Ask which views the user already accepts; often the front is fine.

| What the user says | What to look for | What to measure |
|---|---|---|
| The lower lip sticks out in profile | Its front is a flat slope. The foremost point sits near the lower border, then the skin drops steeply to the chin | `lips`: both lips against the straight line from nose tip to chin, and `lower_drop`, how far below the mouth line the lower lip peaks |
| The mouth looks pointed in a three-quarter view | The middle of the lips stands far forward and the sides fall back fast, like a block on a flat cheek | Horizontal sections through both lips, old and new |
| A line from the eye to the mouth corner looks old | The front of the cheek is one flat plane that turns sharply at the cheekbone, and the skin beside the mouth corner is sunk | `hollow` on horizontal sections from the middle to the side |

The last two often have one cause. Treat the lips and the cheek as one form, not as two repairs.

```python
# in Blender, on a copy:  p, tri = soft_tissue.read(copy);  np.savez(path, p=p, tri=tri)
# afterwards, in Blender: soft_tissue.write(copy, q)
import numpy as np
import mesh_sections as ms, skin_sheet as sk      # numpy and scipy, outside Blender

def forward(cut, xs):                             # the face looks along -Y; NaN where there is no skin
    return [np.nan if cut[x] is None else -cut[x][0] for x in xs]
heights = np.arange(chin_low, nose_high, 1.0)     # from below the chin to above the nose tip; adapt units
middle = [forward(ms.depth(p, tri, h, [0.01], keep=face), [0.01])[0] for h in heights]
r = sk.lips(heights, middle, nose=(n0, n1), chin=(c0, c1))
print(r["points"])                                # first check that these are the nose, the lips and the chin
print(r["upper"], r["lower"], r["lower_drop"])
xs = np.arange(0, 44, 2.0)
print(sk.hollow(xs, forward(ms.depth(p, tri, mouth_height, xs, keep=face), xs)))
```

`keep` is a mask of the front of the face without the inside of the lips and nostrils. Measuring a large mesh is faster on that part alone, but give `sheet` the full mesh: it reads the slope around the patch. Both measures stop at a gap, for example an open mouth; leave those places out on purpose, not silently. Compare revisions of one head with these numbers. They are not a norm for beauty, and the mouth corner always leaves some hollow.

## Order of work

1. **Protect what is accepted.** If the user likes the front view, change depth only. Check afterwards that widths and heights did not move, and render the front again.
2. **Lower lip.** Roll its lower half back, bring the foremost point up toward the mouth line and join lip and chin in one curve. Measure along the height of the lip at each column, so the change follows the mouth line to the corners and fades out there.
3. **Arch.** Move the middle of both lips slightly back and their sides forward. Move the lips, the inner lips and the corners by the same amount at each place, or the seam opens.
4. **Cheek.** Fill the front, and round the edge at the cheekbone. Then compare the fullness of the cheek in the three-quarter outline, so that rounding does not make it hollow.
5. **Skin between lips and cheek.** Hold the lips, the nose and the outer cheek, and solve the rest again:

```python
free = face & beside_mouth & ~lips & ~nose        # one connected area, one True or False per vertex
q, report = sk.sheet(p, tri, free, reach=16)      # the full mesh; reach in its unit, None bends without pulling tight
print(report)                                     # lowest is the largest move forward (front along -Y)
```

End the patch on the cheek where the skin turns about 50 degrees away from the front. Further round, the sheet leaves its rim at a steep slope and bulges: on the project's head the largest move was under 1 mm with the patch ended there, and more than 7 mm when it went on to 44 mm from the middle of the face. If a move is much larger than the hollow you measured, make the patch smaller. Then measure the hollow again.

Free the whole width and length of a fold. A held part of it goes on into the sheet. Keep the edge of the patch two rows of triangles away from the crease of a nostril, the lip seam and any open border.

6. **Shine last.** A bright streak on the cheekbone can be roughness, not shape.

Do not repair the skin beside the lips with local bumps. In the project that swelled the skin above the mouth corner and drew a new fold from the nostril to the corner, and the face looked older than before. Solving the area as one sheet removed the fold.

## Check before you show it

- **Does the picture show the new mesh?** Two renders that look exactly the same usually mean that an old joined body was loaded, or that an option did nothing.
- **Is it shape or light?** When the lights follow the camera, the front of the cheek stays darker in profile. Render once with the light in front of the face. A shade that turns bright there is not a fold.
- **Is the suspected cause the real one?** Switch that one step off and measure. In the project the first explanation of the lower lip was wrong, and one short run showed it.
- **Does the measurement still find the lips?** A script that looked for them at fixed heights read the mouth line after the mouth had been moved down. It reported the lower lip behind the line while it touched the line. `lips` finds them by shape, and stops when it does not find exactly two or when the nose tip or the chin does not stand out inside its range.

## Limits

- There is no target for the distance between the lips and the line. Follow the design, or stop when the user accepts the look. The warning sign is a mouth that begins to look sunken while the nose looks longer.
- `sheet` changes depth only. The patch and the held rows beside it must be a relief seen from the front; it stops when they fold back or reach an open border, when points almost coincide, and when a triangle is squashed to a line. Merge close points in Blender before you read the mesh: `soft_tissue.write` refuses a changed vertex count. It does not check contacts or the lip seal.
- The result was judged by the user by eye, on renders of one stylized head. No reviewer scored it.
