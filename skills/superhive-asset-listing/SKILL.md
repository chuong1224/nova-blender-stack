---
name: superhive-asset-listing
description: "Use when the user wants to prepare a 3D asset for sale on Superhive (formerly Blender Market): check the selling rules, prepare a compliant .blend, render 2:1 showcase and wireframe images, draft the English product page, choose a license, review pricing and revenue split. Trigger phrases: sell on Superhive, Blender Market listing, asset product page, 2:1 showcase images, listing wireframe render, sell 3D asset, Superhive selling rules; Vietnamese: dang ban tren Superhive, chuan bi trang ban asset, anh trung bay 2:1. Examples - prepare the product page for this sword set; render 5 images that follow the Superhive rules; write the English description for this asset. If asked to log in, enter payment details or press publish, still load the skill, prepare the kit and stop at the handover without doing those actions. Do not use when the user only builds or bakes an asset (use blender-game-prop), or when selling on another marketplace such as Fab, ArtStation or CGTrader without mentioning Superhive."
---

# superhive-asset-listing

> **Version 2.0.0** · Pattern: Sequential Workflow · Type: Business Process Automation · Plugin: Nova Blender Stack

## Purpose

Turn a finished Blender asset into a **listing kit for Superhive** (formerly Blender Market) that follows the marketplace rules: `.blend` file, object names, textures, 2:1 showcase images, wireframe images, English product page, license, price. **The agent never publishes for the user**: it does not log in, does not enter payment details, does not press submit.

Use it after `blender-game-prop`, or with any `.blend` asset the user wants to sell.

## Step 0 — Check the rules are still current

The rules in `references/superhive-rules.md` were read on **30 November 2026** from the official pages. Before every listing round:
1. Open the source pages in the table again (with the host's web reading tool).
2. Compare line by line. If a line changed, tell the user and update the reference.
3. Any article that could not be read (minimum payout, seller terms, IP rules) is recorded as "not read", never guessed.

## Workflow: 7 steps

1. **Check the `.blend` file** against the rules (table below). Record the Blender version in use; the marketplace requires the file to open and render in the **latest official release** at submission time.
2. **Clean the scene**: meaningful English object and material names; pack textures into the `.blend` or ship a `textures/` folder with it; purge unused data; no default names.
3. **Showcase images** with `scripts/showcase_images.py`:
   - `frame_2_1(1200)` sets a 2:1 resolution.
   - `camera(name, target, direction, distance, lens)` sets up a camera.
   - `shoot(camera_name, path)` renders with EEVEE.
   - `shoot_wireframe(object_names, camera_name, path)` (a list of object names) overlays bright wires on the model (a Workbench wireframe render gives an empty image), then removes them.
   - At least 5 images: 3 beauty images + 2 wireframe images.
4. **Check the images**: exactly 2:1, width ≥ 1200 px, PNG/JPG (GIF only as an extra image, never the featured image and never counted toward the minimum), no logo or "Blender" text as a design element, images of the product itself; ≥ 5 images in total, of which ≥ 2 wireframe images (file name contains `wire`; the legacy token `luoi` from 1.x kits also counts). `check_images(folder)` prints a table and a count summary line; run it with a **Python outside Blender** that has Pillow (the Python inside Blender usually has no Pillow); on a machine without Pillow, check each image's size and format by hand and record them in the checklist. Example: `python -c "import sys; sys.path.insert(0, '<skill folder>/scripts'); import showcase_images as si; si.check_images('<image folder>')"`.
5. **English product page** from `references/listing-template.md`: name, short description, a "What's included" section, specs (triangles, textures, rig, engine), license, open-source credits if any, documentation.
6. **License and price**: give the user a table of options (Standard Royalty-Free · CC-BY 4.0 · Editorial) and the revenue split per seller plan; reference prices from similar products (record the source and the reading date; prices may be discounted).
7. **Hand over for the user to publish**: the kit folder, the file list, the ticked checklist, and the steps the user does on the website.

## Rules to check (summary; details and sources in the reference)

| Item | Rule |
|---|---|
| Required file | `.blend` that opens and renders in the latest official Blender release; other files may be included (FBX for engines) |
| Names | meaningful English names, default names such as `Cube.001`, `Material.004` are forbidden |
| Textures | packed into the `.blend` or a folder shipped with it; loose textures uploaded separately are rejected; clean orphan data |
| Size | each file under 5 GB; goes through an automatic malware scan |
| Images | ≥ 5 rendered images (for example 3 beauty + 2 wireframe), PNG/JPG, width ≥ 1200 px, **2:1 ratio** (1200×600 is fine, 1920×1080 is not); GIF never as the featured image |
| Image content | images of the product itself; no Blender logo or name as a design element |
| Product page | English |
| Third-party sources | must be your own work; using someone else's items needs a license that allows resale and open-source credit; other people's brands, characters and IP are forbidden |
| New shop | no shop application review; every product is reviewed before it goes live; until the first product is approved, only 1 product can be in progress |

## Gotchas

1. **16:9 images are rejected**: the marketplace requires 2:1. Set `frame_2_1` from the start; do not crop 16:9 images later.
2. **A Workbench render with WIREFRAME shading gives an empty image** (Blender 5.3). Use `shoot_wireframe`: a temporary Wireframe modifier, `use_replace=False`, an emissive material, render with EEVEE, then remove the modifier and the material slot.
3. **Default AgX washes out the colours** in a dark studio: exposure −0.5 to −0.7.
4. **Auto-framing cuts off the ends of long items**: compute the camera distance from the frame width, `width = 36 / lens × distance`; for example a 0.95 m item with a 70 mm lens needs about 2.25 m.
5. **Hanging parts (tassel, cord) stick out sideways** when the item lies horizontally: rotate them by gravity **only in the beauty-shot pose**; the delivered file keeps the asset pose.
6. **A new shop has only 1 product in progress** until the first product is approved: choose the first product carefully, do not open many drafts.
7. **A file made with a Blender older than the latest release** may be sent back for fixes; open and test-render it in the latest release before submitting.
8. **Someone else's commercial images are only a quality reference**: never put them on the product page, never imitate a face or a brand.
9. **The agent never presses publish for the user** and never enters account or payment details; stop at that step and hand over.
10. **Other products' prices may be discounted during a sale**: record the list price and the discounted price, with the reading date.

## Scripts

```python
import sys; sys.path.append(r"<skill folder>/scripts")
import showcase_images as si
```

| Function | Task |
|---|---|
| `frame_2_1(width=1200, samples=64)` | sets a 2:1 resolution, EEVEE, AgX, sample count |
| `camera(name, target, direction, distance, lens=70)` | creates or resets a camera looking at the target point |
| `shoot(camera_name, path)` | renders one image |
| `shoot_wireframe(object_names, camera_name, path, thickness=0.0005)` | wireframe image with an overlay of bright wires, removed automatically after the shot |
| `check_images(folder)` | returns `(image table, summary)`: size, ratio, format of each image; the summary passes with ≥ 5 passing PNG/JPG images and ≥ 2 passing PNG/JPG wireframe images (GIF listed but not counted) — runs outside Blender, needs Pillow |

## Output contract

A kit folder with: `.blend` (+ FBX and textures if any), ≥ 5 images at 2:1, an English `listing.md`, a ticked `checklist.md` with measurements, a license and price table for the user to choose from, a list of the things the user does on the website.

## Activation tests

**Positive:**
1. "Prepare the Superhive product page for this sword set." → activates, runs the 7 steps.
2. "Render 5 images that follow the Blender Market rules for this asset." → activates, steps 3–4.
3. "How does Superhive split revenue, and what image ratio is required?" → activates, step 0, then answers from the reference.
4. "Log in to Superhive and press publish for me." → activates to prepare the kit; **refuses** to log in and submit, hands over the checklist for the user to do it.

**Negative:**
1. "Bake 4K textures and export FBX for the sword." → does not activate; use `blender-game-prop`.
2. "Publish this asset on Epic's Fab." → does not activate; another marketplace.
3. "Work out the personal income tax on asset sales." → does not activate; a tax task, not a listing kit.
