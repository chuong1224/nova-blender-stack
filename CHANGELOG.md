# Changelog

All notable changes to this plugin are recorded here. The format follows Keep a Changelog, and versions follow Semantic Versioning.

## [2.7.2] - 2026-12-25

Version 2.7.1 was never published.

### Fixed

- `blender-sculpt-triage` 3.6.1: `tight_cloth.py` no longer trusts two kinds of reversed skin mesh.
  - A thin shell with an inner and an outer wall, turned inside out as a whole, now stops with a message. Before, `clearance` could report that no point was inside the skin although all of them were.
  - Loose triangles whose corners lie at exactly the same positions are now judged as joined, so a whole mesh of them turned inside out stops with a message. One reversed piece among loose pieces that touch, or a flat cap, can still pass; the guide says so. Results on correct test meshes are unchanged.
  - `skin_sheet.py`: the message about points that almost coincide now also covers a triangle squashed to a line, and says to merge points in Blender before reading the mesh.

## [2.7.0] - 2026-12-25

### Added

- `blender-sculpt-triage` 3.6.0: a guide and a script for a head whose front view is fine but whose side views are not.
  - A mouth that sticks out, a mouth that looks pointed in a three-quarter view, or a line on the cheek that makes the face look old: what to look for in clay, what to measure and the order of work, with depth changes only so the accepted front view stays.
  - `skin_sheet.py` measures both lips against the line from nose tip to chin, finding them by shape instead of at fixed heights; reads how deep the valley beside the mouth is; and solves the skin between lips and cheek again as one smooth sheet (numpy and scipy, in a Python outside Blender).

### Changed

- `blender-sculpt-triage` now reports that the user approved the shape of the face, the eyes and the hair of the project's head, and what is still open.
- The guide for matching one design now warns that a better overlap score can look worse.

## [2.6.0] - 2026-12-25

### Added

- `blender-sculpt-triage` 3.5.0: two guides and two scripts from building a whole dressed character.
  - Building a body against a design: judge sections, not only the outline; separate what the design proves from what it hides; build a stance such as standing on heels from its own sections. `mesh_sections.py` cuts a mesh, compares it with target points and writes line drawings (numpy only).
  - Tight clothes: `tight_cloth.py` computes a tension surface that spans hollows instead of following the skin, measures the clearance between a garment and the skin, and cleans garment borders (numpy and scipy, in a Python outside Blender).

### Changed

- `blender-sculpt-triage` now also reports what the body reached and what is still missing, so Claude does not overpromise.

## [2.5.0] - 2026-12-23

### Added

- `blender-sculpt-triage` 3.4.0: three guides and three scripts from the later head studies.
  - Matching one chosen reference: put the design and the render on one millimetre grid, find the real cause when the mouth seems to stick out in profile, and use a new blind reviewer each round.
  - Making a head look soft, not bony: `soft_tissue.py` relaxes plane edges, fills hollows without pulling skin inward, and measures jaw and chin width before and after. It needs numpy only.
  - Showing a full turn: `turntable.py` renders the stills and restores your scene; `turntable_video.py` makes the images in between and joins them into a looping MP4 (Python with numpy and opencv-python, plus ffmpeg). It never replaces an existing video unless you ask.

### Changed

- `blender-sculpt-triage` now reports what the later studies reached and what is still missing, so Claude does not overpromise.

## [2.4.1] - 2026-12-21

### Fixed

- `blender-game-prop` 2.3.1: the version line at the top of the skill now reads 2.3.1. It still said 2.2.0 after the 2.3.0 release. Behavior is unchanged.

## [2.4.0] - 2026-12-19

### Added

- Plugin icon at `assets/icon.png`.
- README: three example requests with what Claude does for each, a troubleshooting table, and where to get support or report a security problem. The skills are unchanged.

## [2.3.1] - 2026-12-19

### Fixed

- `blender-sculpt-triage` 3.3.1: `face_patch.py` and `surface_review.py` now set console output to UTF-8 when imported, like the other scripts. This prevents encoding errors on Windows consoles. Measurements are unchanged.

## [2.3.0] - 2026-12-18

### Added

- `blender-sculpt-triage` 3.3.0 compares static heads with different connectivity. Fit paired landmarks, measure signed visible depth at multiple angles and generate color maps. Check fit residuals, sample coverage and outline disagreement before interpreting a change.

## [2.2.0] - 2026-12-17

### Added

- `blender-sculpt-triage` 3.2.0 measures horizontal sections and paired relief. Preview a smooth band or solve pinned displacements on the visible connected skin. Inspect orientation, fixed landmarks and new triangle contacts before committing an edit. The guide covers matched expression checks and limits.

## [2.1.0] - 2026-12-16

### Added

- `blender-sculpt-triage` 3.1.0 includes an evidence guide for adult facial profiles. It separates midline sections from visible contours, tests uncertain landmarks and compares lip positions against fixed and moving reference lines. Scripts and bundled presets are unchanged.

## [2.0.0] - 2026-12-16

### Changed

- `blender-sculpt-triage` 3.0.0: `head_trial.py` ships one built-in head preset, Lin. A new `register_profile(name, eyes, field, finish)` adds a head of your own from a module you keep outside the plugin, and `profiles()` lists what is available. The paired review helpers accept any registered profile. Lin builds exactly as before (same vertices, byte for byte).

### Removed

- The second head preset of the internal builds is no longer bundled. Calling `build()` with its name now raises an error until a module registers it.

### Note

- Versions 1.6.0 to 1.13.1 were internal builds and were not released on GitHub. Their changes, listed below, reach the public plugin for the first time in 2.0.0.

## [1.13.1] - 2026-12-16

### Fixed

- blender-sculpt-triage 2.13.1: `head_trial.py` and `paired_review.py` now set stdout and stderr to UTF-8 on their own, like the other scripts. Before, they relied on importing `sdf_vdb.py` and could fail on a non-UTF-8 Windows console. No function or measurement changed.

## [1.13.0] - 2026-12-16

### Added

- Central profile samples and a dense eyelid sweep for calibrated heads in blender-sculpt-triage 2.13.0. A matched review guide covers changes in projection, split openings away from the centre, and separate checks for colour and form.

## [1.12.0] - 2026-12-15

### Added

- Whole-form review before detail work. blender-sculpt-triage 2.12.0 measures world bounds of static mesh parts and mirrored depth samples on calibrated heads. Studies 10–12 explain how expression, shadows and styling can obscure shape problems.

## [1.11.0] - 2026-12-15

### Added

- blender-sculpt-triage 2.11.0 compares static head and eye geometry, selected skin attributes and matched PNG regions. The ninth study explains how to isolate pigment changes and spot excessive correction in shadow.

## [1.10.0] - 2026-12-15

### Added

- blender-sculpt-triage 2.10.0 samples the real eye meshes alongside calibrated sphere estimates and compares selected Cycles inputs on the eighth study layout. The eighth study explains how to review gaze and skin with paired clay and shaded renders.

## [1.9.0] - 2026-12-15

### Added

- blender-sculpt-triage 2.9.0 compares nose sections, signed lip changes and lid openings across calibrated revisions. The seventh study documents why fixed probes can reverse direction and why clear eyelids do not guarantee natural gaze.

## [1.8.0] - 2026-12-15

### Added

- `blender-sculpt-triage` 2.8.0 adds read-only checkpoints for two revisions on the same reference mesh. Compare chin height, lip depths and eye failures. Check selected camera, lighting and colour controls before judging the sculpt.
- A sixth study documents the neck measurement trap and separates neutral, matched and relit pictures. The final portraits are not bundled.

## [1.7.0] - 2026-12-14

### Added

- `blender-sculpt-triage` 2.7.0 keeps the original Lin head as the default and adds a second internal head preset (not bundled since 2.0.0). Tagged objects use their own lid opening and globe depth. For older untagged objects pass the profile explicitly.
- Validate actual spherical eye meshes, locate the largest lip depth change across 80 samples and review the neutral shape independently of hair, skin and jewellery. The fifth study still missed surface and material quality.

## [1.6.0] - 2026-12-14

### Added

- `blender-sculpt-triage` 2.6.0 includes an original continuous head preset for an empty scene, a protected base copy, eye coverage probes on both sides and five lip sections. The fourth trial scored 4/6 and still missed surface and material quality.

### Fixed

- Reject background brush calls before entering Sculpt mode. A Blender 5.3 background session crashed during brush preparation.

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

[2.7.2]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v2.7.2
[2.7.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v2.7.0
[2.6.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v2.6.0
[2.5.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v2.5.0
[2.4.1]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v2.4.1
[2.4.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v2.4.0
[2.3.1]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v2.3.1
[2.3.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v2.3.0
[2.2.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v2.2.0
[2.1.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v2.1.0
[2.0.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v2.0.0
[1.5.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v1.5.0
[1.4.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v1.4.0
[1.3.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v1.3.0
[1.2.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v1.2.0
[1.1.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v1.1.0
[1.0.0]: https://github.com/chuong1224/nova-blender-stack/releases/tag/v1.0.0
