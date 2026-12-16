# Ninth study | Isolate pigment and material changes

Use Blender 5.3 with the static open-eye layout described in skin-and-eyes.md. Start with the saved original and separate duplicates. Render the baseline, pigment alone, material alone and the combination. Then render the selected treatment against the baseline at final resolution. Keep geometry, pose, lighting, camera, sampling, compositing and display settings fixed within each series. Check the profile for grey shadows.

~~~python
import bpy
import paired_review as pr

def capture(head, base, eyes, profile):
    bpy.context.view_layer.update()
    return pr.skin_checkpoint(bpy.context.scene, head, base, eyes, profile)

# Capture a and b separately. Reacquire objects when reopening each file.
# print(pr.compare_skin(a, b))
# For the matched frontal renders only, pass absolute PNG paths.
# print(pr.patch_rgb([old_path, new_path], 536, 626, 11))
~~~

Capture at render time if a script changes cameras after saving. compare_skin checks static head and eye coordinates, edge and face connectivity, transforms and the selected scene controls in paired-review.md. It retains the portrait checks. changed_skin reports digests for the Pigment point float colour and optional Pore contrast point float layer, plus unlinked Subsurface Radius and Specular IOR Level. Attribute changes alone do not establish shader use. Inspect the wiring, other objects, normals, world nodes, compositor, sampling and render provenance separately. Reordering vertices can trigger the geometry guard.

patch_rgb loads temporary image data in Non-Color mode and removes it on exit. Supply two or more matched 8-bit RGB or RGBA PNGs without rescaling. Use zero-based integer pixel centres from the top left. The disk must be opaque and fully inside each frame. The function checks dimensions, not registration or lighting. Read mean RGB and red_minus_green on the encoded 0 to 255 scale. A shadow, exposure change or grey cast can also reduce this difference. Do not minimize it as a realism score.

## Observations

The 570 square drafts at (282,352), radius 11, gave 76.5 baseline, 59.5 pigment alone, 69.5 material alone and 53.7 combined. The stronger correction gave 43.6 but looked grey obliquely. Retaining warmth on the downward-facing surface gave 53.6. Preserve nostril depth, freckles and warm transitions. Vary pore contrast by zone with a lighter touch near eyes and lips.

In the separate 1080 square frontal pair at (536,626), radius 11, the 377-pixel mean red minus green fell from 76.38 to 55.66, about 27 percent in this patch. The selected settings differ from the early drafts. The skin remained somewhat uniform and the alar transition still needed work. No commercial acceptance or new six-part score. Keep source assets private.
