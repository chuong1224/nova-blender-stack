# Changelog

All notable changes to this plugin are recorded here. The format follows Keep a Changelog, and versions follow Semantic Versioning.

## [1.5.0] - 2026-12-10

### Fixed

- `blender-game-prop` 2.3.0: `export_fbx` now uses the FBX scale option `FBX_SCALE_NONE`. With `FBX_SCALE_UNITS`, a mesh imported with the Unreal MCP import tool came in 100 times too small (a 2 m box was 2 cm tall) and the import log gave no warning. Measured in Unreal Engine 5.8: the new option gives the right size through both the MCP import tool and the default editor importer.

### Added

- `blender-game-prop` 2.3.0: a "Check in Unreal" checklist (size in cm against the brief, material slots, triangles, import log) with the measurements behind it.
- `blender-sculpt-triage` 2.5.0: `engine_export.export_character_fbx` exports a rigged, animated character for Unreal with the data in centimetres, then puts the scene back. With the usual FBX scale options the skeleton came in 100 times too small through the MCP import tool, or with a scale of 100 on the root bone through the default editor importer. The new export gave a right-sized mesh and skeleton, root scale 1, and animation keys on the right frames through both. The "Engine target" section now separates the measured Unreal part from the generator part, which is still unverified, and adds a 9-step check in Unreal.

## [1.4.0] - 2026-12-10

### Added

- `blender-sculpt-triage` 2.4.0: an "Engine target" checklist for the generator route. In the generator: UVs before textures and baked lighting removed. A second route for Unreal, where the generator also rigs the character on the UE5 Mannequin skeleton and Blender is skipped, needs the user's yes. In Unreal: import as a Skeletal Mesh, later animations onto the existing skeleton, check scale, facing, materials, joints, sliding feet and the first and last frame. Taken from a published walkthrough and marked as not yet verified.

## [1.3.0] - 2026-12-10

### Added

- `blender-game-prop` 2.2.0 and `blender-sculpt-triage` 2.3.0: stop rules. When a method or route fails, the agent stops and asks before switching to another one. After two failed fixes of the same problem, it goes back to a restore point saved before the first attempt, splits the problem into a smaller piece and reports both attempts. Each skill names its restore point: a copy of the `.blend` file, a vertex snapshot file in a sculpt trial, or the last passing formula of a blockout.

## [1.2.0] - 2026-12-01

### Added

- `blender-sculpt-triage` 2.2.0: `rig_checks.py` checks a rigged character by numbers (joints inside the mesh, IK pole angle, foot sliding, loop seam, mesh under the floor); `generated_mesh.clean` can turn the copy to face the front and scale it to a real height. The generator route's cleaning, rigging, weighting and animation steps were run on a stand-in mesh and rewritten from the measurements.

## [1.1.0] - 2026-12-01

### Added

- `blender-game-prop` 2.1.1: `mesh_check.gaps` measures the gap in millimetres between the parts of an assembly and lists floating parts; `mesh_check.compare_brief` compares the scene with a brief file of target sizes and triangle budgets, both ways (missing and unlisted parts); `bake_headless.py` bakes the texture set in a background Blender with no MCP wait limit, and `bake_textures.load_baked` loads the result back.
- `blender-sculpt-triage` 2.1.0: a fifth route for a mesh from a 3D generator, with `generated_mesh.py` to inspect it, clean it on a copy (merge close vertices, remove loose vertices and edges and, on request, small islands, turn faces outward, put the feet on the ground) and decimate a copy to a triangle budget.

## [1.0.0] - 2026-11-30

### Added

- `blender-game-prop` 2.0.0: build a game-ready hard-surface prop in Blender through MCP, check the mesh, bake a shared PBR texture set, pack ORM and a DirectX normal map, export FBX.
- `blender-sculpt-triage` 2.0.0: state an agent's real limits with organic sculpting, recommend a route, run a measured trial with real brush strokes.
- `superhive-asset-listing` 2.0.0: prepare a Superhive listing kit with 2:1 showcase and wireframe images, an English product page, license and price options.

[1.5.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v1.5.0
[1.4.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v1.4.0
[1.3.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v1.3.0
[1.2.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v1.2.0
[1.1.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v1.1.0
[1.0.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v1.0.0
