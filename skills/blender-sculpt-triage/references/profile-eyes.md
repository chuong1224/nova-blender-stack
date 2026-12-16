# Profile, lids and matched reviews

Use the original head-local frame of the registered profile, negative Y toward the viewer and metres as Blender units. Use static meshes in Object mode. Preserve the original file. Reopen each saved endpoint, capture the numbers before changing materials and keep only plain data across file loads. Update the view layer before measuring.

~~~python
import bpy
import paired_review as pr

def capture(head, base, eyes, profile):
    bpy.context.view_layer.update()
    portrait = pr.skin_checkpoint(bpy.context.scene, head, base, eyes, profile)
    depth = pr.midline_depth(head, profile)
    columns = pr.lid_columns(head, eyes, profile)
    splits = [(side, x, runs) for side, grid in columns.items()
              for x, runs in grid.items() if len(runs) > 1]
    return portrait, depth, splits

# Call capture on the old file and again on the new one, with fresh objects.
def compare(old, new):
    a, before, old_splits = old
    b, after, new_splits = new
    if pr.changed_controls(a['controls'], b['controls']):
        raise ValueError('Restore matched camera and lighting')
    report = pr.compare_portraits(a, b)
    return report, {z: after[z] - before[z] for z in before}, old_splits, new_splits
~~~

The example uses the study materials. The two new geometry functions can also run without the shaders. Never infer calibration from a similar-looking mesh.

## Profile

Inspect the whole neutral form. Compare front, both three-quarter angles and full profile, then a tighter profile with the brow, nose, lips and chin in frame. Use the same camera, scale, shifts, lights and colour settings in each pair. Inspect the line from the nose base over the lips to the chin together with the cheek and jaw. Raising a landmark can change a fixed-depth reading without retracting that landmark.

midline_depth samples 61 fixed heights from −90 to −30 mm in 1 mm steps. It returns front depth at X zero, positive toward the viewer. Negative change means less projection at that height. Confirm the same base, local frame and scale before subtracting. Keep signed ray depths separate from vertex displacements. Use corresponding vertices only with trusted unchanged topology and order. A profile cannot establish likeness, normality or commercial readiness.

## Eyelids

Keep the existing off-opening probes and the three accurate aperture measurements. lid_columns adds a sweep on the actual globes. For each side it scans 109 offsets from −13.5 to +13.5 mm, positive outward, with 0.25 mm spacing. At each offset it records consecutive visible samples from −8.5 to +8.5 mm at 0.1 mm spacing. Endpoints are inclusive samples, not exact boundaries. Flag split runs, isolated visible columns, new corner exposure and failed outside probes. Empty extreme offsets are expected. Inspect the corners, lash roots and wet rim in the render. Passing the sweep cannot rule out defects between samples or judge gaze.

## Lessons from studies 13–17

- 13–14. The front view understated lower-face projection. Record a true side view before touching the nose or lips again. Preserve a good centre profile while changing the sides.
- 15–16. Softening a ridge too much flattened the nostril. Compare the alar return in both three-quarter views and use a smooth falloff across the cheek. Avoid sharp mask boundaries below the eyes.
- 17. One corner failed outside the intended opening even though the centre looked acceptable. Refit the rim and lashes with the lids. Review geometry before changing iris colour or reflection. A local pigment edit makes a strict identical-pigment assertion fail. Check the affected region and retain unrelated guards. A mixed edit cannot isolate the effect of material alone.

For subtle changes, render matching pairs first. Show the whole head and a same-scale detail. Offer a swipe or instant toggle with version labels. Check image dimensions, camera alignment and both endpoints. Keep assets and personal paths out of the plugin.
