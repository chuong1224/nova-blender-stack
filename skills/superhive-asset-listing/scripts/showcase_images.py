# -*- coding: utf-8 -*-
"""Showcase images that follow the Superhive rules: 2:1 ratio, width >= 1200 px, wireframe images
(runs inside Blender, through MCP).

  import showcase_images as si
  si.frame_2_1(1200)
  si.camera("CAM_Hero", target=(0.24, 0, 0), direction=(0.12, -1, 0.32), distance=2.25, lens=70)
  si.shoot("CAM_Hero", r"...\\1-overview.png")
  si.shoot_wireframe(["Sword_Blade", ...], "CAM_Hero", r"...\\3-wire.png")
  si.check_images(r"...\\image-folder")      # also runs outside Blender (needs Pillow)
"""
import os
import sys

sys.dont_write_bytecode = True
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")


def frame_2_1(width=1200, samples=64, exposure=-0.6):
    import bpy
    s = bpy.context.scene
    s.render.resolution_x = width
    s.render.resolution_y = width // 2
    s.render.resolution_percentage = 100
    for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            s.render.engine = e
            break
        except TypeError:
            continue
    try:
        s.eevee.taa_render_samples = samples
    except AttributeError:
        pass
    try:
        s.view_settings.view_transform = 'AgX'
    except TypeError:
        pass
    s.view_settings.exposure = exposure
    s.render.image_settings.file_format = 'PNG'
    return (s.render.resolution_x, s.render.resolution_y, s.render.engine)


def camera(name, target, direction, distance, lens=70, coll=None):
    import bpy
    from mathutils import Vector
    cam = bpy.data.objects.get(name)
    if cam is None:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        (coll or bpy.context.scene.collection).objects.link(cam)
    cam.data.lens = lens
    t = Vector(target)
    d = Vector(direction).normalized()
    cam.location = t + d * distance
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler()
    return cam


def shoot(camera_name, path):
    import bpy
    s = bpy.context.scene
    s.camera = bpy.data.objects[camera_name]
    if os.path.dirname(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def shoot_wireframe(object_names, camera_name, path, thickness=0.0005, wire_color=(0.75, 0.85, 1.0, 1.0), strength=2.0):
    """Add a temporary Wireframe modifier (keeping the original mesh) with an emissive material, render,
    then remove everything it added."""
    import bpy
    mat = bpy.data.materials.get("MAT_WireOverlay_Tmp") or bpy.data.materials.new("MAT_WireOverlay_Tmp")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = wire_color
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    objs = [bpy.data.objects[t] for t in object_names]
    added_slot, added_mod = [], []
    try:
        for o in objs:
            o.data.materials.append(mat)
            added_slot.append(o)          # record right after adding the slot, so finally can remove it even on failure
            slot = len(o.data.materials) - 1
            m = o.modifiers.new("WireTmp", "WIREFRAME")
            added_mod.append(o)
            m.thickness = thickness
            m.use_replace = False
            m.use_even_offset = True
            m.material_offset = slot
        shoot(camera_name, path)
    finally:
        for o in added_mod:
            md = o.modifiers.get("WireTmp")
            if md:
                o.modifiers.remove(md)
        for o in added_slot:
            for i in range(len(o.data.materials) - 1, -1, -1):
                if o.data.materials[i] == mat:
                    o.data.materials.pop(index=i)
                    break
        if mat.users == 0:
            bpy.data.materials.remove(mat)
    return path


def check_images(folder, min_width=1200, print_result=True, min_images=5, min_wireframes=2):
    """Image table: size, 2:1 ratio, format; plus a count summary.
    One image passes = PNG/JPG, width >= 1200, height * 2 == width. GIF is listed but NOT counted toward
    the minimum (the rules ask for PNG/JPG images; a GIF can only be an extra image, never the featured one).
    The set passes = passing PNG/JPG images >= 5 and passing PNG/JPG wireframe images (file name contains
    'wire'; the legacy 1.x token 'luoi' also counts) >= 2. Run with a Python outside Blender that has Pillow."""
    from PIL import Image
    rows = []
    for f in sorted(os.listdir(folder)):
        if not f.lower().endswith((".png", ".jpg", ".jpeg", ".gif")):
            continue
        with Image.open(os.path.join(folder, f)) as im:
            w, h = im.size
            fmt = im.format
        ok = fmt in ("PNG", "JPEG") and w >= min_width and h * 2 == w
        wire = ("luoi" in f.lower()) or ("wire" in f.lower())
        rows.append(dict(file=f, width=w, height=h, format=fmt, ok=ok, wireframe=wire,
                         note="GIF: extra image only, not counted toward the minimum" if fmt == "GIF" else ""))
    passing = sum(r["ok"] for r in rows)
    wires = sum(r["ok"] and r["wireframe"] for r in rows)
    total = dict(images=len(rows), passing=passing, wireframes=wires,
                 ok=passing >= min_images and wires >= min_wireframes)
    if print_result:
        for r in rows:
            print(f"{r['file']}: {r['width']}x{r['height']} {r['format']} -> {'pass' if r['ok'] else 'FAIL'} {r['note']}".rstrip())
        print(f"total {total['images']} images, {passing} passing, {wires} passing wireframes -> image set {'PASS' if total['ok'] else 'FAIL'}")
    return rows, total
