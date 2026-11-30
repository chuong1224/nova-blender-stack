# Operating MCP for Blender — errors met so far (Blender 5.3)

Read when: an MCP call fails in an odd way, an operator needs a viewport context, or the Blender API says an attribute does not exist.

| Symptom | Cause | What to do |
|---|---|---|
| `Could not connect to Blender at localhost:9876` | Blender is not open, or Connect was not pressed | ask the user: N side panel → MCP for Blender → Connect |
| `Blender didn't answer within 180s` | a long call (bake, rendering many images) | Blender keeps running in the background; split the work into smaller calls; check the result on disk before running again |
| `look` frames 2 m although the item is small | the bounds of a Curve object are computed wrongly | pass a mesh as `target`, and pass `distance` |
| `look` frames the middle of a long body, the area to inspect is not visible | auto-frame uses the whole object | pass a small part as `target`, or set up a dedicated camera |
| An operator that needs a viewport reports a context error | MCP runs outside the 3D View area | `with bpy.context.temp_override(window=w, area=area, region=region): ...` with area `VIEW_3D`, region `WINDOW` |
| Workbench render with `WIREFRAME` shading gives an empty image | — | add a temporary Wireframe modifier (`use_replace=False`, `material_offset` pointing at an emissive material), render with EEVEE, remove the modifier |
| Mix node: `inputs["A"]` will not take a colour link | sockets share the same name | look up by `identifier`: `A_Color`, `B_Color`, `Factor_Float`, `Result_Color` |
| EEVEE engine: assigning the name fails | the engine name changes between versions | try `BLENDER_EEVEE`, then `BLENDER_EEVEE_NEXT`, inside `try/except TypeError` |
| Cycles runs on the CPU although there is a graphics card | no device chosen in Preferences (`compute_device_type: NONE`) | tell the user; changing Preferences is the user's job |

## Working conventions through MCP

- Each `execute_blender_code` call does **one** checkable thing and prints measurements (JSON or a dict), not the whole scene.
- Save the file (`save_mainfile`) after each stage to have a restore point; do not rely on undo.
- If the MCP tool has a `user_prompt` parameter, pass the user's exact words in every call.
