# Whole-form review | Studies 10 to 12

Keep a neutral baseline. Check the complete object or scene at the intended size before working on local features. Compare silhouette, scale, mass distribution, alignment and negative space in front, profile and opposing three-quarter views. For motion, check key poses and timing before secondary movement. State any unresolved proportion problems and fix them on a duplicate before adding small folds, surface noise or expression. Preserve intentional asymmetry.

For heads use a plain material, balanced lighting and an unobstructed outline. Compare again with the original camera and studio lights. Hair and cast shadows can change apparent alignment. Look at the cranium, cheek width, jaw transition, chin and the nose–lip–chin profile as a group.

~~~python
import bpy
import paired_review as pr

bpy.context.view_layer.update()
# Supply the explicit static mesh objects in Object mode.
# print(pr.form_bounds(parts))
# Only for the original calibrated head-local frame:
# print(pr.face_balance(head, 'lin'))
~~~

form_bounds returns the world-axis bounding box centre and full dimensions in Blender units plus min/max per named part. It reads vertices, including loose points. Exclude hidden references, helper meshes and outliers yourself. Use static meshes without shape keys or modifiers. It does not evaluate curves, instances or final rendered coverage. Keep pose and object rotation fixed when comparing.

face_balance is independent of skin materials. Use the original scale and origin of the registered profile, front at negative Y, local X zero on the midline. The preset tag is checked when present. The caller must verify alignment and a neutral pose. At each integer absolute X from 1 to 53 mm, cast two frontal rays. Compare only pairs with both depths above 48 mm. The inclusive Z bands are brow 9 to 23, cheek -51 to -12, mouth -76 to -52, jaw -95 to -77 mm. These broad bands include neighbouring structures. Read pairs and one_sided first. Missing coverage or an edge crossing the cutoff needs visual inspection. Both-invalid samples are excluded. Median and 95th percentile use absolute differences. The signed difference at the largest mismatch is positive when positive X projects farther. Record its absolute X and Z. No automatic quality score or symmetry target applies.

## Evidence from the private study

10. Revising the nasal transition and skin made little visible difference at normal size. Keep the full portrait beside the close-up.

11. A raised cheek and asymmetric smile changed the expression but the user found it unsettling and the face distorted. Keep this as an expression comparison only.

12. Restart from the neutral tenth revision. Adjust the overall skull, jaws, chin projection, mouth plane and eye alignment. One draft flattened the chin. The next made a point under the jaw. Blend the lower outline as a continuous curve, then inspect front, profile and both obliques. The user judged the face more balanced. This feedback covers balance only. No commercial approval. Keep original assets private.
