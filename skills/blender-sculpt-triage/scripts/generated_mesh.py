# -*- coding: utf-8 -*-
"""Clean a mesh that came from a 3D generator (Hunyuan3D, Tripo, Meshy, generate_3d...) before
rigging (runs inside Blender, through MCP or `blender -b`). bmesh only: no operator context needed.

  import generated_mesh as gm
  gm.inspect("Gen_Character")                      # numbers before cleaning (prints JSON)
  clean, report = gm.clean("Gen_Character")        # works on a COPY "<name>_Clean"
  clean, report = gm.clean("Gen_Character", min_island_faces=50)   # also drop crumbs under 50 faces
  clean, report = gm.clean("Gen_Character", min_island_faces=50, turn_deg=-90, height_m=1.75)
  lod, tris = gm.decimate_copy(clean, 20000)       # another COPY "<name>_Clean_LOD", about 20k triangles

What it does NOT do: turn the model to face the front (check with an image, then rotate), split the
fused shell into head / torso / arms / coat, rig or weight. Those stay manual or agent steps.
Meshes are read WITH their modifiers (evaluated). Running clean twice gives "<name>_Clean.001"
(Blender renames); pass `name` to choose.
"""
import json
import math
import sys

sys.dont_write_bytecode = True
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import bpy
import bmesh


def _obj(o):
    return bpy.data.objects[o] if isinstance(o, str) else o


def _bm_world(o):
    """World-space bmesh of the evaluated object (modifiers applied)."""
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    e.to_mesh_clear()
    bm.transform(o.matrix_world)
    return bm


def _island_sets(bm):
    """Connected pieces as lists of vertices (a generator often leaves floating crumbs)."""
    seen, out = set(), []
    for v in bm.verts:
        if v in seen:
            continue
        piece, stack = [], [v]
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            piece.append(x)
            stack.extend(e.other_vert(x) for e in x.link_edges)
        out.append(piece)
    return out


def _island_faces(piece):
    return len({f for v in piece for f in v.link_faces})


def _signed_volume(bm):
    """Positive when the faces point outward on a closed surface (divergence theorem)."""
    vol = 0.0
    for f in bm.faces:
        p = [l.vert.co for l in f.loops]
        for i in range(1, len(p) - 1):
            vol += p[0].dot(p[i].cross(p[i + 1])) / 6.0
    return vol


def _report(bm, merge_dist):
    xs = [v.co for v in bm.verts]
    lo = [min(c[i] for c in xs) for i in range(3)] if xs else [0.0, 0.0, 0.0]
    hi = [max(c[i] for c in xs) for i in range(3)] if xs else [0.0, 0.0, 0.0]
    copy = bm.copy()
    n0 = len(copy.verts)
    bmesh.ops.remove_doubles(copy, verts=copy.verts, dist=merge_dist)
    dup = n0 - len(copy.verts)
    copy.free()
    sizes = sorted(_island_faces(p) for p in _island_sets(bm))
    return dict(
        triangles=sum(len(f.verts) - 2 for f in bm.faces),
        verts=len(bm.verts),
        islands=len(sizes),
        smallest_island_faces=sizes[:10],
        duplicate_verts=dup,
        loose_verts=sum(1 for v in bm.verts if not v.link_edges),
        open_edges=sum(1 for e in bm.edges if e.is_boundary),
        non_manifold_edges=sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary),
        signed_volume_m3=round(_signed_volume(bm), 6),
        size_m=[round(hi[i] - lo[i], 4) for i in range(3)],
        min_z_m=round(lo[2], 4),
        center_xy_m=[round((lo[0] + hi[0]) / 2, 4), round((lo[1] + hi[1]) / 2, 4)],
    )


def inspect(o, merge_mm=0.1, print_json=True):
    """Numbers of the mesh in world space (transforms included)."""
    o = _obj(o)
    bm = _bm_world(o)
    r = _report(bm, merge_mm / 1000.0)
    bm.free()
    r["has_uv"] = bool(o.data.uv_layers)
    r["materials"] = [m.name for m in o.data.materials if m]
    if print_json:
        print(json.dumps(r, ensure_ascii=False))
    return r


def clean(o, merge_mm=0.1, name=None, min_island_faces=0, turn_deg=0.0, height_m=None, print_json=True):
    """On a COPY: bake the transform (and modifiers) into the vertices, merge vertices closer than
    merge_mm, delete loose vertices and edges, point every face outward, put the lowest point on
    Z = 0 and the centre of the bounding box over the origin in X and Y. The original stays untouched.
    Face islands are only counted (`smallest_island_faces`) unless min_island_faces > 0: then
    pieces with fewer faces are deleted BEFORE the floor and centre are computed (crumbs would
    skew them). Merging can also weld pieces that touch (eyes to a head): compare `islands`.
    Crumbs also count in the Z extent that height_m scales by (on a test mesh 185.6 against 173.5
    for the body), so remove them first.
    turn_deg turns the copy about Z (read the facing from an image first; the skill wants -Y);
    height_m scales the copy to that height (generators often mix centimetres and metres).
    merge_mm is applied before height_m (in the source units) and again after it (in metres).
    Returns (copy object, {before, after, removed_islands})."""
    o = _obj(o)
    d = merge_mm / 1000.0
    bm = _bm_world(o)
    before = _report(bm, d)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d)
    loose_e = [e for e in bm.edges if not e.link_faces]
    if loose_e:
        bmesh.ops.delete(bm, geom=loose_e, context='EDGES')
    loose_v = [v for v in bm.verts if not v.link_edges]
    if loose_v:
        bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
    removed = []
    if min_island_faces > 0:
        for piece in _island_sets(bm):
            nf = _island_faces(piece)
            if nf < min_island_faces:
                removed.append(nf)
                bmesh.ops.delete(bm, geom=piece, context='VERTS')
    if not bm.verts:
        bm.free()
        raise ValueError(f"nothing left after cleaning: every piece has fewer than "
                         f"{min_island_faces} faces (removed {sorted(removed)}); lower min_island_faces")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if _signed_volume(bm) < 0:            # a shell can still come out inside out
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    if turn_deg:
        from mathutils import Matrix
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(turn_deg), 3, 'Z'))
    if height_m:
        zs = [v.co.z for v in bm.verts]
        k = height_m / (max(zs) - min(zs))
        bmesh.ops.scale(bm, vec=(k, k, k), verts=bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d)   # merge again in the new units
    lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
    hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
    shift = (-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])
    bmesh.ops.translate(bm, vec=shift, verts=bm.verts)
    after = _report(bm, d)
    cname = name or o.name + "_Clean"
    me = bpy.data.meshes.new(cname)
    bm.to_mesh(me)
    bm.free()
    for m in o.data.materials:
        me.materials.append(m)
    c = bpy.data.objects.new(cname, me)
    for coll in o.users_collection:
        coll.objects.link(c)
    res = dict(before=before, after=after, removed_islands=sorted(removed))
    if print_json:
        print(json.dumps(res, ensure_ascii=False))
    return c, res


def decimate_copy(o, tri_budget, name=None, print_json=True):
    """On a COPY: Decimate (collapse) to about tri_budget triangles. The copy always gets the
    evaluated mesh (every modifier applied, none left on it). Returns (copy object, triangles).
    Bake colour from the full mesh onto this copy afterwards."""
    o = _obj(o)
    dg = bpy.context.evaluated_depsgraph_get()
    base = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    tris = sum(len(p.vertices) - 2 for p in base.polygons)
    c = bpy.data.objects.new(name or o.name + "_LOD", base)
    c.matrix_world = o.matrix_world.copy()
    for coll in o.users_collection:
        coll.objects.link(c)
    if tris > tri_budget:
        md = c.modifiers.new("Decimate", 'DECIMATE')
        md.ratio = tri_budget / tris
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(c.evaluated_get(dg))
        c.modifiers.remove(md)
        c.data = me
        bpy.data.meshes.remove(base)
    got = sum(len(p.vertices) - 2 for p in c.data.polygons)
    if print_json:
        print(json.dumps(dict(object=c.name, triangles_before=tris, triangles=got, budget=tri_budget)))
    return c, got
