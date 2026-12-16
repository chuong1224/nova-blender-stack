# Eighth study | Skin and eyes

Use only on open, static calibrated heads with the eighth study material layout (separate skin and eye materials) in Blender 5.3. Follow facial-sections.md for object order and calibration. Capture before assigning clay. Reacquire all objects after opening each file.

~~~python
import bpy
import paired_review as pr

def read_revision(head, base, eyes, profile):
    bpy.context.view_layer.update()
    return pr.portrait_checkpoint(head, base, eyes, profile), pr.setup(bpy.context.scene)

# a, rig_a = read_revision(...) on the older file
# b, rig_b = read_revision(...) on the newer file
# print(pr.changed_controls(rig_a, rig_b), pr.compare_portraits(a, b))
~~~

The function includes the feature checks and samples each real globe in head space every 0.05 mm at three columns. Compare mesh_opening_mm against opening_mm. max_span_error_mm covers both revisions. Inspect discrepancies before trusting a spherical estimate. No universal threshold follows from this pair. A clear grid does not measure expression. If a hit is missing or the opening is split or clipped, inspect the meshes and calibration.

Read changed_inputs as old and new values of selected controls only. Use one material per mesh, direct Cycles Principled surfaces, constant eye roughness and specular level, constant skin subsurface weight and scale, Bump connected to Normal with constant strength and distance, and the Geometry Attribute Factor for the point float Skin roughness. Unsupported layouts should be inspected separately. The digest compares ordered roughness values. A reorder can change it. These probes cannot establish effective pore depth, pigment, the entire node graph, drivers across time, or visual realism.

## Blender 5.3 evidence

On the seventh to eighth revision the centre spans on actual meshes went from 7.85 to 6.80 mm on negative X and 7.80 to 6.45 on positive X. The maximum discrepancy across twelve readings against the sphere estimate was 0.10 mm. Three light Smooth strokes were kept. At Z -40 the lateral nasal samples receded about 2.41 mm each while the centre receded about 0.02 mm. Review the alar turn in neutral front and oblique views.

The skin subsurface weight went from 0.24 to 0.395 and scale from 0.00145 to 0.00173. Bump strength went from 0.42 to 0.51 and distance from 0.000142 to 0.000181. These are stored inputs, not physical tissue measurements or recommended presets. Both eye roughness values changed from 0.129 to 0.141 and specular levels from 0.36 to 0.48.

The first preview shifted the gaze too far sideways. Inspect the front as well as the portrait before accepting the iris position. Adjust lash roots and the wet rim after sculpting. Keep matched clay and shaded pairs. Geometry, pigment and shaders changed together, so isolate one variable in a duplicate before attributing an improvement. Skin still appeared smooth and the area below the nose remained red. No commercial acceptance. Keep the character and reference private.
