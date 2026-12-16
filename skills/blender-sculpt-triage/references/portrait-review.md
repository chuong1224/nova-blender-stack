# Fifth trial | Compare form before styling

This is a recipe for an original head study, not a finished character or a licence for the reference. Every preset creates a skin mesh and a hidden base. They do not create eyeballs, lashes, materials, hair, accessories, lighting, animation or a game mesh. Keep client images and finished assets out of the plugin.

## Choose one calibration

Use Blender 5.3 in a fresh empty file with OpenVDB, NumPy and the scripts directory on the Python path. Units below are local millimetres. Face toward negative Y. Each ideal globe has a radius of 14 and a centre at X ±31.5, Z 0.

| Profile | Centre Y | Half width | Tilt term | Upper / lower amplitudes | Probes per side | Observed vertices |
|---|---:|---:|---:|---:|---:|---:|
| lin (default) | -64.8 | 12.8 | 1.65 | 5.35 / 4.15 | 1476 | 624190 |

The fifth study also used a second, private head with its own calibration. It is not bundled. To work the same way on your own design, write a module that calls `head_trial.register_profile(name, eyes, field, finish)` and keep it outside the plugin. The same eye constants drive the opening and the exclusion mask. Counts are observations for one example, never targets for a different head. The final trial used four light Smooth strokes after the base build. The base alone does not reproduce the finished render.

~~~python
import head_trial as ht
# import my_head  # optional private module that calls ht.register_profile("my_head", ...)
base, work = ht.build()  # or ht.build("my_head")
before = ht.sample(work)
# Save a snapshot and follow the main trial rules for a single interactive stroke.
# Switch back to Object mode to read the updated surface.
after = ht.sample(work)
print(ht.lip_delta(before, after))
for sign in (-1, 1):
    print(sign, after[sign]["samples"], after[sign]["failures"])
~~~

- New objects carry the profile. A conflicting explicit profile raises an error. Older untagged files default to Lin for compatibility. On an older untagged mesh of a private profile pass its name, for example ht.sample(work, "my_head"), on both sides of the stroke. Do not infer calibration from an object name. For a different head, recalibrate the field, lid mask, eye positions and lip sections together.
- If actual globe meshes exist, update the view layer and call ht.check_eyes(work, {-1: left_x, 1: right_x}, "lin") (or the private profile name) with objects keyed by local X sign, not anatomical side. Use static, unmodified complete spheres in Object mode. The default radial tolerance is 0.05 mm, and the extent must reach 27.8 mm on every axis. The test checks vertex radii and extents, not watertightness, gaze, corneas or lid closure. Recheck after moving an eye. Rotating a perfect sphere cannot diagnose gaze.
- Keep the fourth trial grid limits and 80 depths in head-trial.md. Reject missing values or mixed profiles. The fifth study had a 0.018686 mm maximum sampled depth change at X +8, Z -68. The lip stroke moved an individual vertex by up to 0.032225 mm. These are different quantities. Do not treat either as a universal brush limit.
- Regression in a disposable file: run the defect exercise in head-trial.md. Observed positive-X failures were 119 for Lin, zero on the untouched side. Shifting one eye by 1 mm in Y must fail calibration. Compare the regenerated base coordinates against the saved hidden base in the same Blender build. A previous transfer lost ear folds while the eye checks still passed.

## Art review

1. Render neutral front, oblique, side and rear views before styling. Inspect lid thickness, lower lid to cheek transition, ear relief, chin silhouette and neck. Keep identical framing, lighting and exposure for a controlled comparison.
2. Separate face, eyes and lashes, hair, jewellery, studio and hidden base. On a copy, add pigmentation and skin roughness before hair. In the study, a skin roughness of 0.48 with a lip reduction of 0.128, subsurface weight 0.18 and scale 0.0016 m were starting points. Judge under more than one light. Check both iris highlights and the direction of the gaze.
3. Inspect hairline roots, strand tips, temple intersections, bun seams and nape silhouette from the side and rear. Fit each stud to the actual earlobe with a ray from the front. Inspect the resulting contact in profile. Never rely on the frontal silhouette alone.
4. Reopen the saved file and check dependencies. Keep a private record of source and rights for each external asset. A successful render does not establish commercial clearance or production readiness. Check topology, UVs, deformation and export separately for a game deliverable.

The fifth trial showed a softer lower lid and a more distinct character. Camera, form, lighting and colour were Close. Surface and material were Miss. **4/6, fail**, the same as trial four. Remaining issues include a stiff gaze, sharp chin, hard hairline and synthetic skin. Styling and lighting changed between trials, so visual gains cannot all be attributed to the geometry.
