# Local shape trials in Blender

Work on a duplicate in Object mode. Use one static outer skin with no modifiers or shape keys. Use a calibrated local head frame in metres, +X to screen right, -Z down, -Y forward. Bake an evaluated copy at each expression when needed. Supply the same topology and vertex order throughout. Reject a changed order. Keep the original and the rig untouched.

The script reads the surface or returns arrays. It never commits a mesh change. Example with arbitrary dimensions for a suitably aligned test surface, in millimetres:

```python
import face_patch as fp
import numpy as np
p, tri = fp.geometry(skin)
x, h, depth = p.T
box = (abs(x) < 12) & (abs(h-30) < 10)
# Pick an actual visible vertex on the intended sheet.
mask = fp.front_patch(skin, p, tri, box, seed)
rows = fp.sections(skin, [28, 30, 32], np.arange(-8, 8.1, .5), 2)
travel = fp.band(p, mask, (3, 10), (22, 29, 31, 38), .2)
# Alternatively, assign independent vertex IDs including zero travel pins.
# travel = fp.handles(p, mask, {moving: .2, fixed: 0}, radius=7)
q = p.copy()
q[:, 2] += travel
report = fp.inspect(p, q, tri, mask)  # pass pins=[fixed] for the handle example
```

1. Compare left and right peaks, fixed markers, centre depth and the sampled envelope at identical heights. Relief is the mean depth at the two side markers minus the centre depth. Negative relief means the centre leads that mean. The sampled envelope spans only the requested offsets. Check the true silhouette and undercuts in renders. Missing rays are errors.
2. Use the connected front patch only for a visible sheet. Limit the candidate mask manually at creases or where lip surfaces touch. A ray can miss a hidden fold. Inspect the mask and reject travel at its cut boundary. For point controls the compact Wendland C2 kernel uses Euclidean distance. Verify nearby skin even when each pin is exact. Nearly coincident controls can make the solve unstable. Watch for negative travel or overshoot.
3. For a band, supply inner and outer half widths plus four heights for the upper fade, plateau and lower fade. Travel tapers to zero at the outer limits. Compare the motion field to the planned displacement and check for unwanted steps at the edges. Never treat an unchanged relief metric as artistic approval.
4. Reject a no-op when expecting motion. Inspect before writing. If safe, write only affected vertices on a separate copy, in local metres, then update, reopen and measure again. Check contacts after float conversion. Reject new intersections, lost pins, unexpected movement and shrunken or reversed faces. Reduce travel from the original and repeat within the skill's stop rules.
5. For an existing rig compare matched expressions separately before and after the edit. Capture neutral, smile, open jaw, purse, blink and asymmetric gestures as applicable. Check lip seal and eye or tooth contacts separately and verify the return to neutral. Use object-local snapshots from the same transform. Compare topology arrays first. Never compare a rigged smile directly to neutral to assign edit defects.

The inspection compares oriented area against a fraction of the starting area. Large legitimate rotations can trigger review. It checks new non-adjacent triangle contacts on a single surface at the final pose. It cannot rule out tangencies, adjacent overlaps, existing intersections, swept motion or contact with separate objects. Check those visually. Use a smaller region for dense meshes. No artist-quality guarantee.
