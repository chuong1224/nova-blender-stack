# Product page template and checklist

Read when: step 5 (product page), step 7 (handover).

## `listing.md` frame (English, filled with real measurements)

```markdown
# <Product name> — Game-Ready <Type>

<One-sentence summary: what it is, style, engine-ready.>

## What's included
- `<name>.blend` — opens and renders in Blender <version>
- `<name>.fbx` files (<list>) for Unreal / Unity
- Textures (<N> × <size>): BaseColor, ORM (AO/Roughness/Metallic), Normal (OpenGL + DirectX)
- Documentation (PDF or page section)

## Specs
| Item | Value |
|---|---|
| Triangles | <total> (<part breakdown>) |
| Texture sets | <N> × <size> |
| UV | non-overlapping, <coverage>% |
| Rig / bones | <none or skeleton name> |
| Real-world scale | <m> |

## License
<Standard Royalty-Free | CC-BY 4.0 | Editorial> — <what buyers may do>.

## Credits
<open-source assets used and their licenses, or "All assets made from scratch.">
```

Do not write unmeasurable marketing claims ("ultra realistic", "AAA quality") without evidence.

## Handover checklist

- [ ] `.blend` opens and renders in the latest official Blender release (record the version number)
- [ ] No default names left; English names
- [ ] Textures packed into the `.blend` or in a `textures/` folder; orphan data purged
- [ ] Each file < 5 GB
- [ ] ≥ 5 images at 2:1, width ≥ 1200 px, PNG/JPG (GIF never as the featured image); ≥ 2 wireframe images; `check_images` reports the image set as PASS (without Pillow, check by hand and record the size of each image)
- [ ] No logo or "Blender" text as a design element; no other people's images
- [ ] `listing.md` in English, numbers matching `mesh_check.check` from blender-game-prop
- [ ] License and price table given to the user to choose; the date the rules were read is recorded
- [ ] List of things the user does on the website: log in, create the product, upload, choose the license, set the price, press submit
