# -*- coding: utf-8 -*-
"""Bake a shared PBR texture set from the high-detail copy (HP_<name>) to the game mesh
(runs inside Blender, through MCP).

  import bake_textures as bt
  game = bt.game_meshes(["SWORD", "SCABBARD"])
  bt.make_highpoly(game, merge={"Sword_Guard": [pattern_obj_1, pattern_obj_2]}, coll_name="HP_DETAIL")
  bt.make_images("T_Sword_Set", 4096)
  bt.bake("Normal", "T_Sword_Set", game, folder)      # ONE CHANNEL PER MCP CALL (gotcha 13)
  bt.bake("BaseColor", ...); bt.bake("Roughness", ...); bt.bake("Metallic", ...); bt.bake("AO", ...)
  bt.image_stats("T_Sword_Set_BaseColor")

Requirements:
  - the game meshes have modifiers applied and share one UV layout (one shared texture image); HP_<name> sits exactly on its game mesh;
  - both are in the ASSET POSE: the root empty (top parent) at the origin, not rotated — bake checks this;
  - every material has ONE Principled BSDF linked to the Output. Every material slot is handled.
bake() itself:
  - makes the game meshes invisible to rays (not hide_render, gotcha 12),
  - sets the world AO distance (the 10 m default gives dirty results, gotcha 11),
  - temporarily links Emission on EVERY high-detail material for BaseColor/Metallic (gotchas 9, 10),
  - writes the image through the active BAKE_TARGET node on EVERY game-mesh material,
  - saves a PNG into folder,
  - in finally: restores Emission links, ray flags, HP hide state, engine, samples, denoise and AO distance.
"""
import os
import sys

sys.dont_write_bytecode = True
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import bpy

CHANNELS = {
    "BaseColor": ('EMIT', 'sRGB'),
    "Metallic": ('EMIT', 'Non-Color'),
    "Roughness": ('ROUGHNESS', 'Non-Color'),
    "Normal": ('NORMAL', 'Non-Color'),
    "AO": ('AO', 'Non-Color'),
}
EMIT_SOCKET = {"BaseColor": "Base Color", "Metallic": "Metallic"}
RAY_FLAGS = ("visible_camera", "visible_diffuse", "visible_glossy", "visible_shadow",
             "visible_transmission", "visible_volume_scatter")


def game_meshes(collection_names):
    out = []
    for c in collection_names:
        out += [o for o in bpy.data.collections[c].all_objects if o.type == 'MESH']
    return out


def _root(o):
    while o.parent is not None:
        o = o.parent
    return o


def check_asset_pose(objs):
    """Raise if the root empty (top parent) of any object is not in the asset pose: compares the full
    world matrix with identity, so location, Euler rotation and quaternion rotation are all caught.
    Limit: a hanging part (tassel, cord) rotated on its own for a beauty shot is not caught here;
    return it to the asset pose before export."""
    from mathutils import Matrix
    bpy.context.view_layer.update()   # matrix_world is only recomputed after a scene update
    wrong = []
    for o in objs:
        g = _root(o)
        if g is not o and g.type == 'EMPTY':
            m = g.matrix_world
            if any(abs(m[i][j] - Matrix.Identity(4)[i][j]) > 1e-6 for i in range(4) for j in range(4)):
                wrong.append(g.name)
    if wrong:
        raise ValueError("not in the asset pose (move the root empty to the origin, no rotation): "
                         + ", ".join(sorted(set(wrong))))


def _check_hp_match(game):
    """The high-detail copy must sit exactly on its game mesh (same world matrix), otherwise the bake is
    offset. export_fbx also calls this for objects that still have an HP_<name> copy, to catch a hanging
    part still rotated in its beauty-shot pose."""
    bpy.context.view_layer.update()
    off = []
    for o in game:
        h = bpy.data.objects["HP_" + o.name]
        a, b = o.matrix_world, h.matrix_world
        if any(abs(a[i][j] - b[i][j]) > 1e-6 for i in range(4) for j in range(4)):
            off.append(o.name)
    if off:
        raise ValueError("high-detail copy does not match the game mesh (recreate it with make_highpoly in the "
                         "asset pose): " + ", ".join(off))


def _materials(o):
    return [s.material for s in o.material_slots if s.material is not None]


def make_highpoly(game, merge=None, coll_name="HP_DETAIL"):
    """Copy each game mesh to HP_<name> (keeping its procedural materials) and merge in COPIES of the
    pattern objects. `merge`: {game_mesh_name: [Curve or Mesh objects placed on it]}. The user's original
    objects are never deleted: a Curve is converted into a new mesh, a Mesh is copied before the join;
    the originals are hidden from render."""
    merge = merge or {}
    hp = bpy.data.collections.get(coll_name) or bpy.data.collections.new(coll_name)
    if hp.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(hp)
    made = []
    for o in game:
        old = bpy.data.objects.get("HP_" + o.name)
        if old:
            bpy.data.objects.remove(old)
        h = o.copy()
        h.data = o.data.copy()
        h.name = "HP_" + o.name
        hp.objects.link(h)
        h.parent = None
        h.matrix_world = o.matrix_world.copy()
        mat0 = _materials(o)[0] if _materials(o) else None
        for g in merge.get(o.name, []):
            dg = bpy.context.evaluated_depsgraph_get()   # fetch again after every delete/join
            me = bpy.data.meshes.new_from_object(g.evaluated_get(dg))   # keeps the pattern's modifiers
            gm = bpy.data.objects.new(g.name + "_M", me)
            hp.objects.link(gm)
            gm.matrix_world = g.matrix_world.copy()
            gm.data.materials.clear()
            if mat0 is not None:
                gm.data.materials.append(mat0)
            g.hide_render = True
            for x in bpy.context.selected_objects:
                x.select_set(False)
            h.select_set(True)
            gm.select_set(True)
            bpy.context.view_layer.objects.active = h
            bpy.ops.object.join()
        h.hide_set(True)
        h.hide_render = True
        made.append(h.name)
    return made


def make_images(prefix, size=4096):
    out = {}
    for k, (_, cs) in CHANNELS.items():
        name = f"{prefix}_{k}"
        old = bpy.data.images.get(name)
        if old:
            bpy.data.images.remove(old)
        im = bpy.data.images.new(name, size, size, alpha=False, float_buffer=False)
        im.colorspace_settings.name = cs
        im.generated_color = (0.5, 0.5, 1.0, 1.0) if k == "Normal" else (0.0, 0.0, 0.0, 1.0)
        out[k] = im
    return out


def _bsdf(m):
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None:
        raise ValueError(f"material {m.name} has no Principled BSDF; every material needs exactly one BSDF "
                         "linked to the Output")
    return b


def _output(nt):
    return nt.get_output_node('CYCLES') or next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')


def _link_emit(mats, socket_name, undo):
    """Temporarily link Emission; every step is recorded in `undo` at once, so finally can restore it
    even after a failure halfway through."""
    for m in mats:
        nt = m.node_tree
        b = _bsdf(m)
        out = _output(nt)
        old = out.inputs["Surface"].links[0].from_socket
        em = nt.nodes.new("ShaderNodeEmission")
        undo.append((nt, em, out, old))
        em.inputs["Strength"].default_value = 1.0
        src = b.inputs[socket_name]
        if src.is_linked:
            nt.links.new(src.links[0].from_socket, em.inputs["Color"])
        else:
            v = src.default_value
            em.inputs["Color"].default_value = (v, v, v, 1.0) if isinstance(v, float) else tuple(v)
        nt.links.new(em.outputs[0], out.inputs["Surface"])


def bake(channel, prefix, game, folder, samples=None, extrusion=0.0012, ray=0.004, margin=8, ao_distance=0.003):
    """Bake one channel for every game mesh from HP_<name>. Returns (objects baked, PNG path)."""
    check_asset_pose(game)
    _check_hp_match(game)
    s = bpy.context.scene
    saved_scene = (s.render.engine, getattr(s.cycles, "samples", None), getattr(s.cycles, "use_denoising", None),
                   s.world.light_settings.distance if s.world else None)
    bake_type = CHANNELS[channel][0]
    img = bpy.data.images[f"{prefix}_{channel}"]
    lp_mats = {m for o in game for m in _materials(o)}
    hp_objs = [bpy.data.objects["HP_" + o.name] for o in game]
    hp_mats = {m for h in hp_objs for m in _materials(h)}
    saved_rays = {o.name: {p: getattr(o, p) for p in RAY_FLAGS} for o in game}
    saved_hp = {h.name: (h.hide_get(), h.hide_render) for h in hp_objs}
    undo = []
    done = 0
    try:
        s.render.engine = 'CYCLES'
        s.cycles.samples = samples or (24 if channel == "AO" else 1)
        s.cycles.use_denoising = False
        if s.world:
            s.world.light_settings.distance = ao_distance
        for m in lp_mats:
            n = m.node_tree.nodes.get("BAKE_TARGET") or m.node_tree.nodes.new("ShaderNodeTexImage")
            n.name = "BAKE_TARGET"
            n.image = img
            m.node_tree.nodes.active = n
        # Link Emission on EVERY material of the high-detail mesh, even when the game mesh shares that
        # material (the first bake of the workflow). Do NOT subtract the game-mesh materials: the set is
        # then empty and the image comes out black (eval run). The final material that reads the baked
        # images only sits on the game mesh.
        if channel in EMIT_SOCKET:
            _link_emit(hp_mats, EMIT_SOCKET[channel], undo)
        for o in game:
            for p in RAY_FLAGS:
                setattr(o, p, False)
        for i, o in enumerate(game):
            h = bpy.data.objects["HP_" + o.name]
            for x in bpy.context.selected_objects:
                x.select_set(False)
            h.hide_set(False)
            h.hide_render = False
            h.select_set(True)
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.bake(type=bake_type, use_selected_to_active=True, cage_extrusion=extrusion,
                                max_ray_distance=ray, margin=margin, use_clear=(i == 0), normal_space='TANGENT')
            h.hide_set(True)
            h.hide_render = True
            done += 1
    finally:
        for nt, em, out, old in undo:
            nt.links.new(old, out.inputs["Surface"])
            nt.nodes.remove(em)
        for o in game:
            for p, v in saved_rays[o.name].items():
                setattr(o, p, v)
        for h in hp_objs:
            hidden, hidden_render = saved_hp[h.name]
            h.hide_set(hidden)
            h.hide_render = hidden_render
        eng, smp, den, dist = saved_scene
        s.render.engine = eng
        if smp is not None:
            s.cycles.samples = smp
        if den is not None:
            s.cycles.use_denoising = den
        if s.world and dist is not None:
            s.world.light_settings.distance = dist
    os.makedirs(folder, exist_ok=True)
    img.filepath_raw = os.path.join(folder, img.name + ".png")
    img.file_format = 'PNG'
    img.save()
    return done, img.filepath_raw



def load_baked(prefix, folder, channels=None):
    """Load <prefix>_<channel>.png from `folder` into the images pack_textures and final_material
    read (after bake_headless.py ran in a background Blender). Keeps each channel's colour space.
    Returns {channel: [width, height]}; raises if a PNG is missing."""
    out = {}
    for k, (_, cs) in CHANNELS.items():
        if channels and k not in channels:
            continue
        path = os.path.join(folder, f"{prefix}_{k}.png")
        if not os.path.isfile(path):
            raise FileNotFoundError(path)
        name = f"{prefix}_{k}"
        old = bpy.data.images.get(name)
        if old:
            bpy.data.images.remove(old)
        im = bpy.data.images.load(path)
        im.name = name
        im.colorspace_settings.name = cs
        out[k] = list(im.size)
    return out


def image_stats(name, print_result=True):
    """Mean RGB and percent of pixels that differ from the background colour (a fully black image means
    a broken bake)."""
    import numpy as np
    im = bpy.data.images[name]
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(-1, 4)[:, :3]
    bg = np.array(im.generated_color[:3], dtype=np.float32)
    cover = float((np.abs(a - bg).sum(1) > 0.01).mean() * 100)
    res = dict(image=name, mean=[round(float(x), 3) for x in a.mean(0)], coverage_percent=round(cover, 1))
    if print_result:
        print(res)
    return res
