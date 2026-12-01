# Nova Blender Stack

Three skills that let Claude build game-ready 3D assets in Blender. Claude works in your own Blender through an MCP server: it builds the model, checks the mesh, bakes the textures, exports FBX for a game engine and prepares the images and text for a marketplace listing.

| Skill | Use it when |
|---|---|
| `blender-game-prop` | You want a hard-surface item such as a weapon, a scabbard, rigid armor or a metal accessory: a brief file with target sizes, blockout, details, mesh checks including gaps between parts, a baked PBR texture set (ORM and DirectX normal, optionally baked in a background Blender), FBX export. |
| `blender-sculpt-triage` | You want Claude to sculpt a face, a head, a body or a creature. The skill first says honestly what an agent can and cannot reach, recommends a route (including cleaning a mesh from a 3D generator, rigging it with Mixamo bone names and checking the rig by numbers), and runs a measured trial if you still want one. |
| `superhive-asset-listing` | You want to sell a finished asset on Superhive (formerly Blender Market): rules check, 2:1 showcase and wireframe images, English product page, license and price options. It never logs in or publishes for you. |

## Requirements

- Blender running on your computer. The skills were tested on Blender 5.3.
- An MCP server that runs Python inside Blender and takes viewport screenshots, connected to Claude. The skills were written and tested with MCP for Blender (`mcp-for-blender`, add-on 2.0).
- Claude Code, or Cowork running on your computer. On claude.ai chat the skills load, but Claude cannot reach your Blender there.
- Optional: Python with Pillow outside Blender, to check listing images. The OpenVDB module that ships with Blender, for the sculpt blockout.

## Install

In Claude Code:

```
/plugin marketplace add chuong1224/nova-blender-stack
/plugin install nova-blender-stack@nova-blender-stack
```

Then open Blender, connect the MCP add-on, and ask for example "make a game-ready sword and scabbard in Blender".

## What the plugin runs, sends and fetches

- The skills tell Claude to run the Python scripts in each skill's `scripts/` folder inside your Blender, through your MCP server. The scripts create and edit objects, bake textures, render images and write `.blend`, PNG and FBX files into the folder you choose.
- For a large bake, `blender-game-prop` can ask Claude to start a second Blender in background mode from a shell (`blender -b ... --python bake_headless.py`). It reads your saved `.blend`, writes PNG files and never saves the `.blend`.
- The scripts send nothing over the network. The generator route of `blender-sculpt-triage` may use a paid 3D generator; Claude states the cost and waits for your yes first.
- `superhive-asset-listing` asks Claude to read Superhive's public rule pages again before each listing, with the web tool of your host.
- No skill logs in to any account, enters payment details or presses publish. Those steps stay with you.

## Where it comes from

The skills come from one real project. A sword and scabbard set reached 2,976 triangles, 0 mesh errors, a shared 4K texture set and 2 FBX files without warnings. Three attempts at sculpting a stylized character head did not reach the level of an artist-made reference, and `blender-sculpt-triage` keeps that evidence so Claude does not overpromise.

## License

MIT, see `LICENSE`.
