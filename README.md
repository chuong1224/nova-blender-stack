# Nova Blender Stack

Three skills that let Claude build game-ready 3D assets in Blender. Claude works in your own Blender through an MCP server: it builds the model, checks the mesh, bakes the textures, exports FBX for a game engine and prepares the images and text for a marketplace listing.

## Review the whole asset

Inspect the silhouette, proportions and fit of the large parts in context and from multiple views before refining small features. Check key poses for moving assets. The sculpt skill provides a static mesh bounding box tool for general use and a separate local depth check for its calibrated heads. Neither replaces visual review.

| Skill | Use it when |
|---|---|
| `blender-game-prop` | You want a hard-surface item such as a weapon, a scabbard, rigid armor or a metal accessory: a brief file with target sizes, blockout, details, mesh checks including gaps between parts, a baked PBR texture set (ORM and DirectX normal, optionally baked in a background Blender), FBX export. |
| `blender-sculpt-triage` | You want Claude to sculpt a face, a head, a body or a creature. The skill first says honestly what an agent can and cannot reach, recommends a route (including cleaning a mesh from a 3D generator, rigging it with Mixamo bone names and checking the rig by numbers), and runs a measured trial if you still want one. For local edits, compare both sides in cross section, preview pinned or band motion on connected skin and inspect the surface before saving a copy. When the head must follow one design of yours, it compares both on one millimetre grid, softens bony areas on a copy, corrects a mouth that sticks out or a cheek line that looks old without touching the front view, and renders a smooth full turn. For a whole body it compares sections with target points, and it can compute tight clothes that span hollows instead of following the skin. |
| `superhive-asset-listing` | You want to sell a finished asset on Superhive (formerly Blender Market): rules check, 2:1 showcase and wireframe images, English product page, license and price options. It never logs in or publishes for you. |

For two head meshes with different topology, see [Surface review](skills/blender-sculpt-triage/references/surface-review.md). It shows how to align landmarks, map visible depth and check coverage from several angles. You supply the meshes and anchors locally.

## Requirements

- Blender running on your computer. The skills were tested on Blender 5.3.
- An MCP server that runs Python inside Blender and takes viewport screenshots, connected to Claude. The skills were written and tested with MCP for Blender (`mcp-for-blender`, add-on 2.0).
- Claude Code, or Cowork running on your computer. On claude.ai chat the skills load, but Claude cannot reach your Blender there.
- Optional: Python with Pillow outside Blender, to check listing images. Python with numpy and opencv-python, plus ffmpeg, to join a turntable into a video. Python with numpy and scipy, for tight clothes and for the skin between lips and cheek. The OpenVDB module that ships with Blender, for the sculpt blockout.

## Install

In Claude Code:

```
/plugin marketplace add chuong1224/nova-blender-stack
/plugin install nova-blender-stack@nova-blender-stack
```

Then open Blender and connect the MCP add-on.

## Examples

Give sizes in numbers when you have them. Claude asks for the ones it needs.

1. "Make a game-ready sword and scabbard in Blender for Unreal. Whole sword 0.93 m, blade 0.70 m, 3,000 triangles in total, one shared 4K texture set."
   Claude writes the sizes and budgets to a brief file, builds each part, checks the mesh and the gaps between parts against the brief, bakes the textures and exports FBX.
2. "Can you sculpt my character's face through Blender MCP?"
   Claude first says what it can and cannot reach, then offers the routes: sculpting by hand, an open base body, a measured blockout or a generated mesh cleaned for rigging. It sculpts a trial only if you still want one.
3. "Prepare the Superhive product page for this sword set."
   Claude reads the marketplace rules again, checks the `.blend`, renders 2:1 showcase and wireframe images and drafts the page text. You log in, upload and publish.

## Troubleshooting

| What you see | What to do |
|---|---|
| `Could not connect to Blender` | Open Blender, press N in the 3D View, open the MCP for Blender tab and press Connect. |
| Claude reports that Blender did not answer in time | A long bake or render is often still running inside Blender. Wait for it, then ask Claude to check the files on disk before it runs the step again. For 4K textures, ask for the background bake. |
| `Sculpt brushes require an interactive Blender 3D View` | Open the saved file in a normal Blender window with a 3D View, then ask Claude to continue. Brush strokes do not run in background mode. |
| Rendering or baking is slow | Choose your graphics card in Blender under Edit > Preferences > System > Cycles Render Devices. Claude does not change your preferences. |
| The image check for a listing fails to start | Install Pillow in a Python outside Blender. |

## Support

Ask questions and report problems in [GitHub Issues](https://github.com/chuong1224/nova-blender-stack/issues). Include your Blender version, the MCP server you use and the request you typed. For a security problem, open an issue that says only that you found one, without the details, and ask for a private contact.

## What the plugin runs, sends and fetches

- The skills tell Claude to run the Python scripts in each skill's `scripts/` folder inside your Blender, through your MCP server. The scripts create and edit objects, bake textures, render images and write `.blend`, PNG and FBX files into the folder you choose. `turntable_video.py` runs outside Blender: it reads the rendered PNG files and starts ffmpeg to write one MP4.
- For a large bake, `blender-game-prop` can ask Claude to start a second Blender in background mode from a shell (`blender -b ... --python bake_headless.py`). It reads your saved `.blend`, writes PNG files and never saves the `.blend`.
- The scripts send nothing over the network. The generator route of `blender-sculpt-triage` may use a paid 3D generator; Claude states the cost and waits for your yes first.
- `superhive-asset-listing` asks Claude to read Superhive's public rule pages again before each listing, with the web tool of your host.
- No skill logs in to any account, enters payment details or presses publish. Those steps stay with you.

## Where it comes from

The skills come from one real project. A sword and scabbard set reached 2,976 triangles, 0 mesh errors, a shared 4K texture set and 2 FBX files without warnings. Seventeen studies of a stylized character head have yet to establish a match to an artist-made reference, and `blender-sculpt-triage` keeps that evidence so Claude does not overpromise. The fourth trial includes a reproducible head blockout, eye exposure checks and five lip sections. The fifth adds a calibration check for actual spherical eyes and a way to locate the largest sampled lip depth change. The bundled head preset produces a bare head; `head_trial.register_profile` lets you add a head design of your own from a module kept outside the plugin. The portrait checklist covers separate styling and provenance. The sixth adds read-only comparisons of two saved revisions, including chin height, lips, eye probes and selected render controls. The seventh checks three nose levels, signed lip depth and three eyelid spans per eye on calibrated heads. The eighth compares spherical estimates with actual globe meshes and tracks selected skin and eye material inputs. The ninth separates pigment and material trials, checks geometry and measures matched PNG patches. Studies ten through twelve separate expression from neutral proportions. Studies thirteen through seventeen add a central profile and a sweep for split eyelid openings on the real globes. Later studies followed one chosen design on a millimetre grid and solved the surface with a script instead of brush strokes. Blind AI reviewers, not people, gave the last scored version 7 out of 10 for softness and 6.5 out of 10 for likeness in profile. After about fifty revisions the user approved the shape of the face, the eyes and the hair, by eye, on renders; no reviewer scored that version. The head is not finished: the colour of the skin and lips is open, and it has no retopology or expressions. A body came later. One AI reviewer scored its anatomy 4 out of 10 on the bare form, and 6 after a rebuild, judged from sections, measurements and pictures in underwear; 7 is a sold indie base mesh. The revision after that was not scored, and the user has not approved the body. Brush strokes need an interactive Blender 3D View.

## License

MIT, see `LICENSE`.
