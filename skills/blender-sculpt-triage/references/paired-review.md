# Sixth trial | Separate a sculpt change from a lighting change

Use paired_review with the Lin calibration or a registered profile when comparing two revisions in Blender. It reads the loaded scene only. It neither opens nor saves files, runs a brush nor renders. Keep the earlier revision untouched. The plugin includes the Lin preset and inspection tools only. It does not distribute finished portraits or rebuild the sixth study.

## Measure the same subject twice

Use the original local frame, metres, face toward negative Y. Open each saved revision in turn in the same scripting session. Reacquire all Blender objects after a file change. Keep the Python values from the first call in memory. The eye dictionary keys denote local X sign.

~~~python
import bpy
import paired_review as pr

def read_revision(head, base, negative_x, positive_x):
    bpy.context.view_layer.update()
    report = pr.checkpoint(head, base, {-1: negative_x, 1: positive_x}, "lin")
    return report, pr.setup(bpy.context.scene)

# Run once per revision with its actual objects. Retain the two returned tuples.
# before, rig_a = read_revision(...)
# after, rig_b = read_revision(...)
# print(pr.compare(before, after))
# print(pr.changed_controls(rig_a, rig_b))
~~~

- Use a separate hidden base. Its local vertex coordinate bytes, including order, must match across revisions. This is not a hash of topology, transforms, materials or the file. Never compare a new base against an old one as if only the sculpt had changed.
- The chin measurement is minimum local Z in the region Y below -50 mm and Z below -78 mm. Positive rise means the bottom moved upward. This is a regional extreme, sensitive to a stray vertex, not anatomical jaw length. Inspect the profile too. Do not reuse this region for an unrelated head or changed local frame.
- For the 80 lip depths and both eye masks use the limits in portrait-review.md. Inspect both counts and the coordinates in each checkpoint. Equal failure counts can hide a defect that moved. A zero count does not validate gaze, lid closure or every triangle. Treat missing lip hits and a globe calibration exception as blockers to the comparison.
- On a disposable copy, test a shared head/base, a changed baseline, an incorrect profile and a shifted eye. Each should fail. A single altered camera or light control must appear in changed_controls. Restore the original settings before comparing.

## Three views of the evidence

1. **Neutral shape.** Hide hair, lashes, jewellery and styling. Assign the same matte material to the face and eyes on temporary copies. Render front and oblique profiles under one fixed rig. Inspect the chin underside, nose wings, lip corners and upper fold.
2. **Matched portrait.** Keep the camera, resolution, view transform and lights fixed. Compare the styled revisions. Run setup immediately before rendering, after updating the view layer. Investigate every listed difference. A clean list only covers the recorded controls. Also inspect node graphs, modifiers, view-layer exclusions, environment maps, render samples, denoising, compositor and subject pose. Object names identify lights. Verify visual alignment manually.
3. **Presentation.** Adjust highlights for the final image separately. Label this render as relit. Never attribute its full improvement to sculpting. Keep reference images out of the asset. Stop at the main trial limit and score all six items.

## Lessons from the sixth study

- Round the underside gradually and blend toward the jaw. Make small local changes to the nose tip, lid fold and asymmetric lip corners. Limit relaxation to the target region. The initial chin probe included part of the neck and incorrectly read approximately -178 mm. Tightening the front region and checking the profile exposed the error.
- Save a vertex snapshot before each stroke. The study used light Smooth passes on the chin, lip, nose and upper lid. The script would restore the snapshot if peak vertex motion exceeded 0.25 mm, lip depth change exceeded 0.09 mm or any eye probe failed. None of the four strokes triggered restoration. These were local brush safeguards, not thresholds for intentional form edits. Remeasure after restoring.
- On the two saved heads the minimum chin Z moved from -106.498 to -102.129 mm. Peak sampled lip change across the entire revision was 0.9143 mm at X 0, Z -62 mm. During the lip smoothing stroke alone it was 0.0667 mm at X -8, Z -65 mm. Peak vertex motion for that stroke was 0.0965 mm. The two heads each had 626132 vertices and no failed probes among 3074 sampled positions.
- A wide fill reflection obscured the iris. The saved presentation changed fill visibility in glossy rays, catchlight power, key size and world colour. Restoring those four controls eliminated the recorded lighting differences. Reduce broad pigment variation before increasing pore noise. Inspect wet rims, repeated lash spacing and hard joins between fringe locks at full resolution.
- Camera, form, lighting and colour were Close. Surface and materials were Miss. **4/6, fail.** The next investigation is the anatomy around the nose, mouth and eyelids. Do not treat improved styling as acceptance of the character.
