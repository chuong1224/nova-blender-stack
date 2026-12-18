# Comparing two different head meshes

Use this route for static copies with different vertex counts or connectivity. For identical topology use direct vertex displacement as well. A visible-depth map is a measurement along a viewing direction, not a vertex correspondence, nearest-surface distance, diagnosis or target to minimize blindly.

Use a single clean outer skin per head in the same expression. Exclude accessories, hair, teeth and eyeballs. Mask open sockets, nostrils and lip gaps since a first hit can be an inner wall. Apply transforms on duplicates or convert the landmark coordinates into the same local space as the points. Use X right, Y down, Z toward the front in millimetres. In Blender, face_patch.geometry reads the local mesh in this convention.

Pick corresponding left and right landmarks and at least one midline point. Prefer four or more well-spread, noncoplanar stable landmarks. Check labels and head orientation visually. Three points alone cannot resolve mislabeled sides. Use independent holdouts and retest with a second fit. Report the gain, residuals and sensitivity before interpreting differences. For an already calibrated series reuse the same transform across trials. Avoid fitting to the feature being evaluated.

```python
import numpy as np
import face_patch as fp
import surface_review as sr

# ref_obj and trial_obj are static Blender objects. The two landmark arrays
# contain matched points expressed in their own respective local mm frames.
r, rt = fp.geometry(ref_obj)
p, pt = fp.geometry(trial_obj)
r, fit = sr.align(r, ref_marks, trial_marks, max_rms=2.0)
reference = sr.surface(r, rt)
candidate = sr.surface(p, pt)
x, h = np.arange(-80., 81.), np.arange(-90., 111.)
for yaw in (0, -36, 36, 90):
    a = sr.sample(candidate, x, h, yaw)
    b = sr.sample(reference, x, h, yaw)
    stats = sr.compare(a, b, min_coverage=.6)
    rgba = sr.colors(stats['delta'], limit=6.)
    print(yaw, stats['coverage'], stats['median_abs'], stats['p90_abs'],
          stats['outline_pixels'], stats['union_pixels'])
```

Choose a crop and thresholds appropriate to the two heads. Numbers above are examples. Positive yaw views from positive X. Positive differences are closer to the camera. Pass the same range to colors in every view. The array is top row first for ascending downward coordinates. Missing or grazing samples are transparent. A boolean mask in compare selects a region on the shared grid. Coverage is the fraction of the selected hit union with two usable depths. Outline disagreement counts hits on only one mesh, including holes. Do not report a drop in residual without checking coverage and outlines. Inspect frontal, both oblique, profile and full-head renders side by side with the chosen artistic baseline for each. Keep source assets, landmarks, results and fitting choices local.
