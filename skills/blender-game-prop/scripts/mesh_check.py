# -*- coding: utf-8 -*-
"""Mesh error checks and UV measurements for game assets (runs inside Blender, through MCP).

  import mesh_check as mc
  mc.check(["SWORD", "SCABBARD"])        # collection names or objects; prints JSON, returns a dict
  mc.uv_stats(["SWORD", "SCABBARD"], 4096)
  mc.gaps(["SWORD"], tol_mm=0.17)        # gap in mm between parts of ONE assembly; floating parts
  mc.compare_brief("sword_brief.json")   # sizes, triangle budgets, missing/unlisted parts, gaps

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


# ---------------------------------------------------------------------------
# Gaps between parts (floating parts)
# ---------------------------------------------------------------------------

# three fixed, non-axis directions for the ray-parity inside test
_RAY_DIRS = ((0.5773, 0.5880, 0.5667), (-0.7071, 0.3124, 0.6345), (0.2127, -0.8571, 0.4693))


def _islands(bm):
    """One representative vertex per connected piece of the mesh."""
    seen, reps = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        reps.append(v.co.copy())
        stack = [v]
        while stack:
            x = stack.pop()
            if x.index in seen:
                continue
            seen.add(x.index)
            stack.extend(e.other_vert(x) for e in x.link_edges)
    return reps


def _samples(bm, step, edges=None):
    """Vertices plus points along the edges, at most `step` apart (metres).
    With `edges`, only points along those edges."""
    pts = [v.co.copy() for v in bm.verts] if edges is None else []
    for e in (bm.edges if edges is None else edges):
        a, b = e.verts[0].co, e.verts[1].co
        # no cap on n: a cap silently widens the spacing on long edges and breaks the
        # "true gap >= gap_mm - step_mm/2" promise (eval: 3.081 mm read for a 3.0 mm gap)
        n = int(math.ceil((b - a).length / step))
        for i in range(1, n):
            pts.append(a.lerp(b, i / n))
    return pts


def _surface(o, step):
    """World-space evaluated bmesh of one object, with its BVH tree, edge samples,
    one point per connected piece, and whether it is closed (no open edges)."""
    from mathutils.bvhtree import BVHTree
    bm = _bm_eval(o)
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    closed = not any(e.is_boundary for e in bm.edges)
    return dict(bm=bm, tree=BVHTree.FromBMesh(bm), samples=_samples(bm, step),
                reps=_islands(bm), closed=closed)


def _crossings(p, d, tree):
    """How many times a ray from p along d crosses the surface of `tree`."""
    from mathutils import Vector
    d = Vector(d)
    n, o = 0, p.copy()
    for _ in range(10000):
        hit = tree.ray_cast(o, d)
        if hit[0] is None:
            break
        n += 1
        o = hit[0] + d * 1e-7
    return n


def _inside(p, tree):
    """Ray-parity test, majority of 3 directions; meaningful only for a closed surface.
    (The sign of the nearest-face normal fails next to sharp edges: found in review.)"""
    return sum(_crossings(p, d, tree) % 2 for d in _RAY_DIRS) >= 2


def _embedded(a, b):
    """True when every connected piece of `a` lies inside the closed surface `b`."""
    return b["closed"] and bool(a["reps"]) and all(_inside(p, b["tree"]) for p in a["reps"])


def _min_dist(points, tree):
    d = float("inf")
    for p in points:
        hit = tree.find_nearest(p)
        if hit[0] is not None and hit[3] < d:
            d = hit[3]
    return d


def _near_edges(src, other_tree, g):
    """Edges of `src` that may hold a point closer than g to the other surface:
    every point of an edge lies within L/2 of one of its ends."""
    vd = [other_tree.find_nearest(v.co)[3] for v in src["bm"].verts]
    out = []
    for e in src["bm"].edges:
        i, j = e.verts[0].index, e.verts[1].index
        if min(vd[i], vd[j]) - e.calc_length() / 2 <= g:
            out.append(e)
    return out


def _pair_gap(a, b, tol_mm, step_mm):
    """Smallest distance between two surfaces. Returns (gap_m, kind, step_mm_used, undecided).
    kind: 'overlap' (surfaces cross), 'embedded' (every piece of one part inside the other,
    closed part), 'gap'."""
    if a["tree"].overlap(b["tree"]):
        return 0.0, "overlap", step_mm, False
    if _embedded(a, b) or _embedded(b, a):
        return 0.0, "embedded", step_mm, False
    g = min(_min_dist(a["samples"], b["tree"]), _min_dist(b["samples"], a["tree"]))
    st = step_mm
    floor = max(0.01, tol_mm / 4)
    # undecided zone: above tol, but the true gap may still be <= tol (bound st/2).
    # Re-sample finer (st/4 per round, down to max(0.01, tol/4) mm), only the edges near the
    # closest region. A fixed 0.01 mm floor cost 70-133 s on two parallel 0.5 m plates (found in review).
    while g * 1000.0 > tol_mm and g * 1000.0 - st / 2 <= tol_mm and st > floor:
        st = max(floor, st / 4)
        for src, dst in ((a, b), (b, a)):
            edges = _near_edges(src, dst["tree"], g)
            g = min(g, _min_dist(_samples(src["bm"], st / 1000.0, edges), dst["tree"]))
    undecided = g * 1000.0 > tol_mm and g * 1000.0 - st / 2 <= tol_mm
    return g, "gap", st, undecided


def _roots_off_pose(objs):
    """Top parents (root empties) that are not at the origin without rotation or scale.
    gaps() and compare_brief() are meant for the asset pose; a part rotated on its own for a
    beauty shot (tassel, cord) moves its gaps."""
    from mathutils import Matrix
    out = set()
    for o in objs:
        r = o
        while r.parent:
            r = r.parent
        if r is not o and r.matrix_world != Matrix.Identity(4):
            out.add(r.name)
    return sorted(out)


def gaps(source, tol_mm=0.1, step_mm=1.0, print_json=True):
    """Gap in millimetres between every pair of parts in ONE assembly (a collection or a list),
    and which parts float. Run it per assembly: a sword and its scabbard are two assemblies,
    the sword sits inside the scabbard with a gap on purpose.

    - Two parts are in contact when their gap is <= tol_mm, when their surfaces cross ('overlap'),
      or when every connected piece of one lies inside the other, closed part ('embedded', for
      example a tang inside a grip). Inside = ray parity over 3 directions, majority vote.
    - The measured gap is an upper bound: edges are sampled every step_mm, so the true gap
      is between gap_mm - step_mm/2 and gap_mm. When that range straddles tol_mm the pair is
      re-sampled finer (step_mm/4 each round, down to max(0.01, tol_mm/4) mm) on the edges near
      the closest region only; each pair reports its step_mm, plus 'undecided': true when even the
      finest step did not settle it (true gap within step_mm/2 above tol_mm; it is NOT a contact).
    Returns {pairs, nearest, components, floating, roots_off_pose, pass}."""
    objs = _objs(source)
    surf = {o.name: _surface(o, step_mm / 1000.0) for o in objs}
    names = [o.name for o in objs]
    pairs, nearest = [], {}
    parent = {n: n for n in names}

    def find(n):
        while parent[n] != n:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    for i, a in enumerate(names):
        for b in names[i + 1:]:
            g, kind, st, undecided = _pair_gap(surf[a], surf[b], tol_mm, step_mm)
            g_mm = round(g * 1000.0, 3)
            contact = kind != "gap" or g_mm <= tol_mm
            row = dict(a=a, b=b, gap_mm=g_mm, kind=kind, contact=contact, step_mm=st)
            if undecided:
                row["undecided"] = True
            pairs.append(row)
            for x, y in ((a, b), (b, a)):
                if x not in nearest or g_mm < nearest[x]["gap_mm"]:
                    nearest[x] = dict(part=y, gap_mm=g_mm, kind=kind)
            if contact:
                parent[find(a)] = find(b)
    for s in surf.values():
        s["bm"].free()
    comps = {}
    for n in names:
        comps.setdefault(find(n), []).append(n)
    components = sorted((sorted(c) for c in comps.values()), key=len, reverse=True)
    floating = sorted(n for n in names if n in nearest and nearest[n]["kind"] == "gap"
                      and nearest[n]["gap_mm"] > tol_mm)
    res = dict(tol_mm=tol_mm, step_mm=step_mm, pairs=pairs, nearest=nearest,
               components=components, floating=floating, roots_off_pose=_roots_off_pose(objs),
               **{"pass": len(components) <= 1})
    if print_json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    return res


# ---------------------------------------------------------------------------
# Brief: target numbers written to a file before modelling, compared by script
# ---------------------------------------------------------------------------

_UNIT = {"m": 1.0, "cm": 0.01, "mm": 0.001}


def _size_local(o):
    """Size of the evaluated mesh along the object's own axes, times its scale (metres).
    Read in the asset pose; equals o.dimensions once modifiers are counted."""
    dg = bpy.context.evaluated_depsgraph_get()
    e = o.evaluated_get(dg)
    me = e.to_mesh()
    if not me.vertices:
        e.to_mesh_clear()
        return [0.0, 0.0, 0.0]
    lo = [min(v.co[i] for v in me.vertices) for i in range(3)]
    hi = [max(v.co[i] for v in me.vertices) for i in range(3)]
    e.to_mesh_clear()
    s = o.matrix_world.to_scale()
    return [(hi[i] - lo[i]) * abs(s[i]) for i in range(3)]


def load_brief(brief):
    """A dict, or a path to a JSON file."""
    if isinstance(brief, dict):
        return brief
    with open(brief, encoding="utf-8") as f:
        return json.load(f)


def compare_brief(brief, print_json=True):
    """Compare the scene with the brief written in step 0. Brief format (JSON):

      {"unit": "m", "size_tol_mm": 1.0, "gap_tol_mm": 0.1, "triangle_budget": 4000,
       "assemblies": {
         "SWORD": {"Sword_Blade": {"size": [0.032, 0.008, 0.70], "triangles": 120}, ...},
         "SCABBARD": {...}}}

    size = [x, y, z] along the part's own axes in the asset pose; null skips an axis.
    Checks, both ways: every part in the brief exists and matches its size and triangle budget;
    every mesh in an assembly collection is listed in the brief ('unlisted' otherwise);
    total triangles (listed and unlisted meshes) <= triangle_budget; gaps() per assembly with gap_tol_mm.
    Returns {parts, missing, unlisted, triangles, gaps, failures, pass}."""
    b = load_brief(brief)
    unit = b.get("unit", "m")
    if unit not in _UNIT:
        raise ValueError(f"brief unit must be one of {sorted(_UNIT)}, got {unit!r}")
    k = _UNIT[unit]
    size_tol = float(b.get("size_tol_mm", 1.0))
    gap_tol = float(b.get("gap_tol_mm", 0.1))
    parts, missing, unlisted, failures, gap_res = {}, [], [], [], {}
    total = 0
    counted = set()      # a mesh counts once toward the total, even if it sits in two collections
    for asm, spec in b.get("assemblies", {}).items():
        in_file = []
        if asm in bpy.data.collections:
            in_file = [o.name for o in bpy.data.collections[asm].all_objects if o.type == 'MESH']
        else:
            failures.append(f"assembly {asm}: no collection with this name")
        for name in in_file:
            if name not in spec:
                unlisted.append(name)
                failures.append(f"{name}: in collection {asm} but not in the brief")
                if name not in counted:                   # unlisted meshes still count for the total
                    counted.add(name)
                    bm = _bm_eval(bpy.data.objects[name])
                    total += sum(len(f.verts) - 2 for f in bm.faces)
                    bm.free()
        for name, want in spec.items():
            o = bpy.data.objects.get(name)
            if o is None or o.type != 'MESH':
                missing.append(name)
                failures.append(f"{name}: in the brief but not in the file")
                continue
            got = _size_local(o)
            row = dict(size_m=[round(x, 4) for x in got])
            if want.get("size") is not None:
                diff = []
                for i, t in enumerate(want["size"]):
                    if t is None:
                        diff.append(None)
                        continue
                    d = round((got[i] - t * k) * 1000.0, 2)
                    diff.append(d)
                    if abs(d) > size_tol:
                        failures.append(f"{name}: size axis {'xyz'[i]} off by {d} mm "
                                        f"(target {t} {unit})")
                row["diff_mm"] = diff
            bm = _bm_eval(o)
            tri = sum(len(f.verts) - 2 for f in bm.faces)
            bm.free()
            if name not in counted:
                counted.add(name)
                total += tri
            row["triangles"] = tri
            if want.get("triangles") is not None and tri > want["triangles"]:
                failures.append(f"{name}: {tri} triangles > budget {want['triangles']}")
            parts[name] = row
        objs = [n for n in spec if n not in missing] + _unlisted(spec, in_file)
        if len(objs) > 1:
            g = gaps(objs, tol_mm=gap_tol, print_json=False)
            gap_res[asm] = dict(components=g["components"], floating=g["floating"],
                                nearest=g["nearest"])
            if not g["pass"]:
                failures.append(f"assembly {asm}: {len(g['components'])} separate groups "
                                f"(floating: {', '.join(g['floating']) or 'a group of parts'})")
    budget = b.get("triangle_budget")
    if budget is not None and total > budget:
        failures.append(f"total {total} triangles > budget {budget}")
    measured = [bpy.data.objects[n] for n in parts]
    res = dict(parts=parts, missing=missing, unlisted=unlisted,
               triangles=dict(total=total, budget=budget), gaps=gap_res,
               roots_off_pose=_roots_off_pose(measured),
               failures=failures, **{"pass": not failures})
    if print_json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    return res


def _unlisted(spec, in_file):
    """Meshes of the assembly collection that the brief does not list (they still count for gaps)."""
    return [n for n in in_file if n not in spec]
