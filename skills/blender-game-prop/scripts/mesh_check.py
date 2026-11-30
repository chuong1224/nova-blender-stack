# -*- coding: utf-8 -*-
"""Mesh error checks and UV measurements for game assets (runs inside Blender, through MCP).

  import mesh_check as mc
  mc.check(["SWORD", "SCABBARD"])        # collection names or objects; prints JSON, returns a dict
  mc.uv_stats(["SWORD", "SCABBARD"], 4096)

Measures the mesh WITH modifiers applied (evaluated), in world space (matrix_world) for areas.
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


def _objs(source):
    out = []
    for x in source:
        if isinstance(x, str) and x in bpy.data.collections:
            out += [o for o in bpy.data.collections[x].all_objects if o.type == 'MESH']
        elif isinstance(x, str):
            out.append(bpy.data.objects[x])
        else:
            out.append(x)
    seen, uniq = set(), []
    for o in out:
        if o.name not in seen:
            seen.add(o.name)
            uniq.append(o)
    return uniq


def _bm_eval(o):
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(o.matrix_world)
    e.to_mesh_clear()
    return bm


def check(source, print_json=True, merge_dist=1e-6):
    """Per object and total: triangles, open (boundary) edges, non-manifold edges, zero-area faces,
    loose vertices, duplicate vertices, faces with more than 4 vertices, missing UV; plus materials."""
    rows, total = {}, dict(triangles=0, open_edges=0, non_manifold_edges=0, zero_area_faces=0,
                           loose_verts=0, duplicate_verts=0, ngons=0, missing_uv=0)
    materials = set()
    for o in _objs(source):
        bm = _bm_eval(o)
        r = dict(
            triangles=sum(len(f.verts) - 2 for f in bm.faces),
            open_edges=sum(1 for e in bm.edges if e.is_boundary),
            non_manifold_edges=sum(1 for e in bm.edges if (not e.is_manifold) and (not e.is_boundary)),
            zero_area_faces=sum(1 for f in bm.faces if f.calc_area() < 1e-12),
            loose_verts=sum(1 for v in bm.verts if not v.link_edges),
            ngons=sum(1 for f in bm.faces if len(f.verts) > 4),
            missing_uv=0 if o.data.uv_layers else 1,
        )
        n0 = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge_dist)
        r["duplicate_verts"] = n0 - len(bm.verts)
        bm.free()
        rows[o.name] = r
        for k in total:
            total[k] += r[k]
        materials |= {m.name for m in o.data.materials if m}
    res = dict(objects=rows, total=total, object_count=len(rows), materials=sorted(materials))
    if print_json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    return res


def uv_stats(source, image_size=4096, print_json=True):
    """UV coverage (percent of the image) and texel density (px/m) on the active UV layer."""
    uv_area = 0.0
    world_area = 0.0
    for o in _objs(source):
        bm = _bm_eval(o)
        uv = bm.loops.layers.uv.active
        if uv is None:
            bm.free()
            continue
        for f in bm.faces:
            world_area += f.calc_area()
            p = [l[uv].uv for l in f.loops]
            uv_area += abs(sum(p[i].x * p[(i + 1) % len(p)].y - p[(i + 1) % len(p)].x * p[i].y
                               for i in range(len(p)))) / 2
        bm.free()
    density = math.sqrt(uv_area * image_size * image_size / world_area) if world_area > 0 else 0.0
    res = dict(coverage_percent=round(uv_area * 100, 1), px_per_m=round(density), px_per_cm=round(density / 100, 1))
    if print_json:
        print(json.dumps(res, ensure_ascii=False))
    return res
