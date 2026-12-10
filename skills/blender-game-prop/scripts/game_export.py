# -*- coding: utf-8 -*-
"""Pack textures and export FBX for a game engine (runs inside Blender, through MCP).

  import game_export as ge
  ge.pack_textures("T_Sword_Set", folder)            # -> T_..._ORM.png, T_..._Normal_DX.png
  ge.final_material("T_Sword_Set", game)             # default name MAT_<prefix>
  ge.triangulate_ngons(game)                         # faces with more than 4 vertices -> triangles (FBX tangents)
  ge.export_fbx(["Sword_Blade", ...], r"...\\SM_Sword.fbx")   # a list of OBJECT NAMES, in the asset pose

ORM: R = AO, G = roughness, B = metallic (Unreal convention). Normal_DX = OpenGL normal with the green
channel flipped.
"""
import os
import sys

sys.dont_write_bytecode = True
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import bpy
import bmesh


def _px(name):
    import numpy as np
    im = bpy.data.images[name]
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(h, w, 4), w, h


def _save(name, arr, w, h, cs, folder):
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    im = bpy.data.images.new(name, w, h, alpha=False)
    im.colorspace_settings.name = cs
    im.pixels.foreach_set(arr.ravel())
    im.filepath_raw = os.path.join(folder, name + ".png")
    im.file_format = 'PNG'
    im.save()
    return im


def pack_textures(prefix, folder):
    import numpy as np
    ao, w, h = _px(f"{prefix}_AO")
    ro, _, _ = _px(f"{prefix}_Roughness")
    me, _, _ = _px(f"{prefix}_Metallic")
    nm, _, _ = _px(f"{prefix}_Normal")
    orm = np.ones((h, w, 4), dtype=np.float32)
    orm[..., 0], orm[..., 1], orm[..., 2] = ao[..., 0], ro[..., 0], me[..., 0]
    a = _save(f"{prefix}_ORM", orm, w, h, 'Non-Color', folder)
    dx = nm.copy()
    dx[..., 1] = 1.0 - dx[..., 1]
    b = _save(f"{prefix}_Normal_DX", dx, w, h, 'Non-Color', folder)
    return a.filepath_raw, b.filepath_raw


def final_material(prefix, game, name=None, ao_mix=0.6):
    """Image-only material: BaseColor x AO (factor ao_mix), ORM split into channels, OpenGL normal for
    Blender. Assigned to every game mesh (replaces all old slots with this one material).
    Default name MAT_<prefix>."""
    name = name or f"MAT_{prefix}"
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs[0])
    tb = nt.nodes.new("ShaderNodeTexImage"); tb.image = bpy.data.images[f"{prefix}_BaseColor"]
    to = nt.nodes.new("ShaderNodeTexImage"); to.image = bpy.data.images[f"{prefix}_ORM"]
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images[f"{prefix}_Normal"]
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'

    def s(node, ident, out_=False):
        return next(x for x in (node.outputs if out_ else node.inputs) if x.identifier == ident)
    s(mix, "Factor_Float").default_value = ao_mix
    nt.links.new(to.outputs["Color"], sep.inputs[0])
    nt.links.new(tb.outputs["Color"], s(mix, "A_Color"))
    nt.links.new(sep.outputs["Red"], s(mix, "B_Color"))
    nt.links.new(s(mix, "Result_Color", True), b.inputs["Base Color"])
    nt.links.new(sep.outputs["Green"], b.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], b.inputs["Metallic"])
    nt.links.new(tn.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], b.inputs["Normal"])
    for o in game:
        o.data.materials.clear()
        o.data.materials.append(m)
    return m


def remove_bake_nodes(game, node_name="BAKE_TARGET"):
    """Remove bake-target image nodes left in the game-mesh materials (after re-baking on the final
    material). Call before handing over the .blend. Returns the number of nodes removed."""
    count = 0
    for m in {s.material for o in game for s in o.material_slots if s.material}:
        n = m.node_tree.nodes.get(node_name)
        if n:
            m.node_tree.nodes.remove(n)
            count += 1
    return count


def triangulate_ngons(game):
    """Faces with more than 4 vertices -> triangles. Returns {object name: faces split}. The triangle
    total does not change."""
    res = {}
    for o in game:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        ng = [f for f in bm.faces if len(f.verts) > 4]
        if ng:
            bmesh.ops.triangulate(bm, faces=ng, quad_method='BEAUTY', ngon_method='BEAUTY')
            bm.to_mesh(o.data)
            o.data.update()
            res[o.name] = len(ng)
        bm.free()
    return res


def export_fbx(object_names, path, forward='-Y', up='Z'):
    """Export exactly these objects (a list of OBJECT names, not a collection) to FBX.
    Raises if a root empty is not in the asset pose (origin, no rotation), or if an object that still has
    an HP_<name> copy does not match it (a hanging part still rotated). Returns the file size (bytes).
    Scale option FBX_SCALE_NONE: the unit x100 goes into the object transforms, which Unreal bakes into a
    static mesh. Measured in Unreal 5.8 on a 1 x 0.5 x 2 m box: 100 x 50 x 200 cm through both the
    Unreal MCP import tool and the default editor importer. FBX_SCALE_UNITS (used before) gave 1 x 0.5 x 2
    cm through the MCP import tool, with no warning in the log. Static meshes only: for a rigged
    character the bones need the data itself in centimetres."""
    from bake_textures import check_asset_pose, _check_hp_match   # share the pose checks
    objs = [bpy.data.objects[t] for t in object_names]
    check_asset_pose(objs)
    # An object that still has an HP_<name> copy (made in the asset pose) must match it: this catches a
    # hanging part still rotated for a beauty shot
    _check_hp_match([o for o in objs if ("HP_" + o.name) in bpy.data.objects])
    for x in bpy.context.selected_objects:
        x.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if os.path.dirname(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'},
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE',
                             mesh_smooth_type='FACE', use_tspace=True, axis_forward=forward,
                             axis_up=up, path_mode='STRIP', add_leaf_bones=False)
    return os.path.getsize(path)
