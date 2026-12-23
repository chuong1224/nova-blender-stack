# Making a head look soft, not bony

Use this when proportions are right but the user says the face looks bony, hard or old. Work on a duplicate, in Object mode, on a dense static mesh. These passes remove hard edges and hollows. They do not reach the surface quality of an artist, and the core conclusion of the skill still applies.

## Find the hard places in plain clay

Hide hair and skin colour and render front, both three-quarter views and profile. Look for:

- a step under the eye, or a sharp edge from the inner eye corner down beside the nose;
- a cheek that is one flat plane from cheekbone to jaw;
- a ridge at the brow and a notch at the root of the nose;
- a jaw that runs ruler-straight, a chin with two corners, a sharp angle where the jaw meets the neck;
- a groove from the nostril wing past the mouth corner.

Then check the highlights with the skin on. A narrow bright streak beside the nose reads as bone even when the shape is fine.

## Order of work

Save a copy after each step, so that one change can be judged and undone on its own.

1. **Add volume** with broad, overlapping offsets: under the eye, the middle cheek, the lower cheek. Fade each one well before the lids and the lips.
2. **Relax** the plane edges with `soft_tissue.relax`. Build the weight from `fade` ramps and keep lids, lips, nostrils and ears at zero.
3. **Give the width back.** Relaxing shrinks rounded forms. Compare `half_widths` of the jaw and chin before and after, against the design, and restore what was lost as one continuous arc. Restoring too much makes the chin heavy.
4. **Fill hollows** with `soft_tissue.fill_hollows`. It moves skin outward where it is concave and never inward, so round forms keep their volume.
5. **Lower the shine in a separate draft**, after the shape is accepted, where a highlight draws a hard line. Read the roughness value at that exact place after the edit: a sign error made one region shinier for a whole revision.

```python
import numpy as np, soft_tissue as st
p, tri = st.read(copy)                      # a duplicate with its own mesh data
side, height = abs(p[:, 0]), p[:, 2]        # adapt axes and units to your head
front = st.fade(-p[:, 1], f0, f1)           # 1 on the face, 0 behind it (face along -Y)
w = front * st.fade(side, a0, a1) * st.fade(height, b0, b1) * keep_out   # 0 to 1
face = front > .5                           # without it the neck hides a narrower chin
before = st.half_widths(p, levels, band, keep=face)   # levels: increasing heights
q, report = st.relax(p, tri, w, steps=150)
for _ in range(3):                          # give the width back, in small corrections
    now = st.half_widths(q, levels, band, keep=face)
    ratio = [before[h] / now[h] for h in levels]           # or your design width / now[h]
    q[:, 0] *= 1 + w * (np.interp(height, levels, ratio) - 1)
q, report = st.fill_hollows(q, tri, w, steps=400)
print(before, st.half_widths(q, levels, band, keep=face))
st.write(copy, q)
```

How far a pass reaches depends on edge length and steps: on a finer mesh the same number of steps softens a smaller area. Start low, look, then raise.

## Limits

- A darker band beside the mouth can remain after the hollow is gone, because the skin there faces forward and the light comes from the side. Check with a second light before adding more volume.
- `fill_hollows` needs triangles whose normals point out of the body. It checks neither contacts nor the lip seal; use `face_patch.inspect` for those.
- If a table of offsets by height drives the shape, smooth the table first. Straight segments between its rows leave horizontal lines on the cheeks.
- If a script generates hair from the head mesh, freeze every input it reads: the head copy, the hairline and the settings. Otherwise each edit of the mouth reshuffles strands and can open gaps.
- Before you call a version a checkpoint, rebuild it in an empty folder from the saved files and compare the arrays. In the project the head, lashes and collar came back identical, but the hair did not, because a settings file it reads had been edited after the hair was made. Save the generated hair, and its settings, with the version.
