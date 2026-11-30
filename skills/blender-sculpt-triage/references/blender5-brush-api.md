# Blender 5.x sculpt brush API through MCP — measured on Blender 5.3

Read when: `sculpt_strokes.py` reports an attribute error, or you need to write a new brush stroke.

| Task | Blender 5.3 | Error seen when written for older versions |
|---|---|---|
| Stroke element (`OperatorStrokeElement`) | `name, location, mouse, mouse_event, pressure, size, x_tilt, y_tilt, time, is_start` | `keyword "pen_flip" unrecognized` |
| Brush radius in metres | `brush.use_locked_size = 'SCENE'` then `brush.unprojected_size = 2 * r` (**diameter**) | `'Brush' object has no attribute 'unprojected_radius'` |
| Brush direction | each brush has its own values: Smooth has `SMOOTH` / `ENHANCE_DETAILS`; Draw has `ADD` / `SUBTRACT`; Inflate has `INFLATE` / `DEFLATE` | assigning `'ADD'` to Smooth → `enum "ADD" not found`; the static enum list in `bl_rna` does not match the real list, so try the assignment inside `try/except TypeError` |
| X symmetry | `mesh.use_mirror_x = True` | the property on `tool_settings.sculpt` no longer works as before |
| Picking a brush | `bpy.ops.brush.asset_activate(asset_library_type='ESSENTIALS', asset_library_identifier="", relative_asset_identifier="brushes/essentials_brushes-mesh_sculpt.blend/Brush/<Name>")` | assigning `tool_settings.sculpt.brush` directly does not change the active brush |
| List of brush names | `bpy.data.libraries.load(<Blender>/<ver>/datafiles/assets/brushes/essentials_brushes-mesh_sculpt.blend, assets_only=True)` → `src.brushes` | — |
| Running a stroke | `with bpy.context.temp_override(window, area VIEW_3D, region WINDOW): bpy.ops.sculpt.brush_stroke(stroke=[...], mode='NORMAL')` | calling outside a viewport context → poll error |

## Brush names in the Essentials library (Blender 5.3, 64 brushes)

Brushes used: `Smooth`, `Draw`, `Inflate/Deflate`, `Pinch/Magnify`, `Crease Sharp`, `Crease Polish`. Also available: `Clay Strips`, `Clay`, `Clay Thumb`, `Layer`, `Blob`, `Grab`, `Elastic Grab`, `Snake Hook`, `Thumb`, `Nudge`, `Flatten/Contrast`, `Fill/Deepen`, `Scrape/Fill`, `Scrape Multiplane`, `Plateau`, `Trim`, `Draw Sharp`, `Mask`, `Pose`, `Boundary`, `Relax Slide`, `Relax Pinch`, `Density`, `Blur`, the Cloth and Paint brushes.

## Measured effect (0.6 mm grid, human head surface)

| Brush, strength, radius | Effect of one stroke |
|---|---|
| Smooth 0.55, r 12 mm, 7 paths × 2 passes | 83,715 vertices moved, mean 0.05 mm, max 1 mm |
| Inflate 0.4, r 4–5.5 mm | lips stick out about 0.5 mm more per pass |
| Draw 0.7, r 3.8–5 mm | **9 mm** per pass (overdone) |
| Draw subtract 0.08 | 0.07 mm per pass |
| Draw subtract 0.15 + 0.05 × error, clamped to 0.5 | brought the middle point of the upper lip from y = −110.8 mm back to −104.7 mm after 7 rounds of strokes (8 measurements; this removal overshot); the full target feedback loop afterwards needed 11 rounds to bring the midline error to 0.49 mm |
