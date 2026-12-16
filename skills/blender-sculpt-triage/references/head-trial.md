# Fourth head trial — continuous face and regional checks

These numbers describe the default Lin profile. For a private profile see `portrait-review.md`. Use only for an original stylized head blockout. The preset is a worked example, not a portrait fit or an anatomical standard. It creates skin geometry only. Eyes, brows, lashes, pigment, cameras and lights in the trial renders were separate. Never copy a commercial likeness or bundle the comparison image.

## Reproduce the baseline

Use a new empty file in Blender 5.3 with OpenVDB and NumPy. Add the skill scripts directory to the Python path. Save outside any repository under a fresh name. No generator or external body is needed.

~~~python
import head_trial as ht
base, work = ht.build()
before = ht.sample(work)
for side in (-1, 1):
    print(side, before[side]["samples"], len(before[side]["failures"]))
print(before["lips"])
~~~

The field is evaluated one X slice at a time. Smooth the sampled skull widths and front/back profiles. Blend into the lateral ellipse, cap the neck below the skull, and shape both lips around one mouth line. Use a smooth lower bound over the sphere near each lid. Inspect the crown, temples, ears, jaw and mouth corners before rendering detail. Use a private temporary VDB directory per build. The helper remeshes at 0.55 mm after sampling at 0.7 mm and leaves the base hidden. Do not remesh between snapshot and restore.

## Measure before and after

- The head faces negative Y. In local millimetres the optional eye spheres have centres (±31.5, −64.8, 0), radius 14. The sample uses those ideal spheres, not evaluated eyeball geometry. The sign denotes local X. Change the preset, opening, scale or eye placement and you must recalibrate the probes.
- In Object mode sample a 0.5 mm grid inside each projected sphere, skipping the designed opening with a 1.25 mm vertical margin. Inspect every failure coordinate (X,Z). A miss counts as failure. A clean grid cannot rule out defects between rays, inside the skipped band, or an opening sealed by skin. Inspect close front, profile and oblique views.
- Lip depths are positive toward the camera, unlike the signed Y of sculpt_strokes.section. Compare all 16 depths per section (Z −74 through −59 mm) at X −16, −8, 0, 8, 16 mm. A missing depth invalidates the comparison. A small center error alone does not establish a smooth contour.
- Save first. Use sculpt_strokes in an interactive 3D View. Snapshot, make one low-strength stroke, switch back to Object mode, resample and inspect both sides. Restore if a neighbouring region gets worse. Use the main two-failure rollback and three-comparison limits. Never retry a background brush after a crash.
- Regression check on a disposable copy only. Move front vertices with 37 < X < 42, −12 < Z < −6 and Y < −50 mm by +12 mm along Y. Update the mesh. Expect failures only at positive X. Check the hidden base again. Discard the damaged copy.

## Evidence and limits

Blender 5.3 produced 624,190 vertices on the sculpt copy. Both sides had zero failed samples out of 1,476 each. The artificial defect produced 119 positive-X failures and zero on negative X. Counts are observations, not universal pass thresholds. Four light Smooth strokes were measured. Peak lip displacement was 0.032 mm rounded. Most visible improvement came from the field, not brush work.

The operator scored camera, form, lighting and colour Close, surface and materials Miss. **4/6, fail** versus 3/6 in the previous trial. The reviewer saw clear improvement. The lower lids still bulged, ears lacked folds and skin looked synthetic. The comparison used different shading and framing. It does not isolate model capability.
