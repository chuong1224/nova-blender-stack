# -*- coding: utf-8 -*-
"""Hard-surface modeling helpers for game assets (runs inside Blender, through MCP).

Load:  import sys; sys.path.append(r"<skill folder>/scripts"); import hard_surface as hs

Main functions:
  lathe(profile, seg, sx, sy, cap_start, cap_end)  -> bmesh: revolve a profile [(r, z), ...] around Z,
                                                      oval cross-section scaled by sx, sy
  torus(R, r, m, n)                                -> bmesh: parametric torus (m segments x n sides)
  put_mesh(name, bm, coll, location)               -> object: write a bmesh into an object (new or replaced mesh)
  add_bevel(o, width, segments, angle)             -> add an angle-limited Bevel + WeightedNormal
  split_ngons(o, threshold)                        -> split EVERY face with more than `threshold` vertices
                                                      (default 4, no concavity test) into triangles, then
                                                      join back into quads where possible
  project_to_surface(o, points2d, axis, side)      -> list of 3D points on the real surface of o (ray cast)
  tube_along(name, strokes, radius, coll)          -> round Curve object (raised pattern) along 3D point strokes
"""
import math
import sys

sys.dont_write_bytecode = True
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import bpy
import bmesh
from mathutils import Vector


def lathe(profile, seg=16, sx=1.0, sy=1.0, cap_start=True, cap_end=True):
    """profile: [(radius, z), ...] from bottom to top. A radius of 0 at the end creates duplicate
    vertices (gotcha 3): end on a small radius with cap_end=True, or run bmesh.ops.remove_doubles after."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        rings.append([bm.verts.new((r * sx * math.cos(2 * math.pi * i / seg),
                                    r * sy * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    if cap_start:
        bm.faces.new(list(reversed(rings[0])))
    if cap_end:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def torus(R, r, m=10, n=5):
    """Torus of m x n quads = 2*m*n triangles (10x5 = 100). Use instead of Skin + Subsurf (gotcha 1)."""
    bm = bmesh.new()
    rings = []
    for i in range(m):
        a = 2 * math.pi * i / m
        rings.append([bm.verts.new(((R + r * math.cos(2 * math.pi * j / n)) * math.cos(a),
                                    (R + r * math.cos(2 * math.pi * j / n)) * math.sin(a),
                                    r * math.sin(2 * math.pi * j / n))) for j in range(n)])
    for i in range(m):
        a, b = rings[i], rings[(i + 1) % m]
        for j in range(n):
            bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def put_mesh(name, bm, coll, location=(0.0, 0.0, 0.0), smooth=True):
    """Write a bmesh into object `name` (created if missing), clear old modifiers, free the bmesh."""
    o = bpy.data.objects.get(name)
    if o is None:
        me = bpy.data.meshes.new(name)
        o = bpy.data.objects.new(name, me)
        coll.objects.link(o)
    o.location = location
    o.rotation_euler = (0.0, 0.0, 0.0)
    o.modifiers.clear()
    bm.to_mesh(o.data)
    bm.free()
    for p in o.data.polygons:
        p.use_smooth = smooth
    o.data.update()
    return o


def add_bevel(o, width=0.0008, segments=2, angle=35.0):
    """Angle-limited Bevel + clamp overlap + harden normals, then WeightedNormal to keep edges crisp."""
    m = o.modifiers.new("Bevel", "BEVEL")
    m.width = width
    m.segments = segments
    m.limit_method = 'ANGLE'
    m.angle_limit = math.radians(angle)
    m.use_clamp_overlap = True
    m.harden_normals = True
    w = o.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    w.keep_sharp = True
    return o


def split_ngons(o, threshold=4, angle=40.0):
    """Faces with more than `threshold` vertices -> triangles (beauty) -> joined back into quads where
    possible. Returns the number of faces split."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    big = [f for f in bm.faces if len(f.verts) > threshold]
    if big:
        res = bmesh.ops.triangulate(bm, faces=big, quad_method='BEAUTY', ngon_method='BEAUTY')
        bmesh.ops.join_triangles(bm, faces=res["faces"], angle_face_threshold=math.radians(angle),
                                 angle_shape_threshold=math.radians(angle))
        bm.to_mesh(o.data)
        o.data.update()
    bm.free()
    return len(big)


def project_to_surface(o, points2d, axis="y", side=-1, reach=0.2, offset=0.00015):
    """points2d: [(a, b), ...] in the plane perpendicular to `axis` (world coordinates).
    axis='y': (a, b) = (x, z); axis='x': (a, b) = (y, z); axis='z': (a, b) = (x, y).
    side=-1: the ray starts at axis coordinate -reach and travels in the positive direction (hits the
    negative side first); side=+1: the opposite. Returns world 3D points pushed `offset` metres out of
    the surface; points that miss are dropped."""
    mw = o.matrix_world
    inv = mw.inverted()
    out = []
    for a, b in points2d:
        if axis == "y":
            origin = Vector((a, side * reach, b))
            direction = Vector((0, -side, 0))
        elif axis == "x":
            origin = Vector((side * reach, a, b))
            direction = Vector((-side, 0, 0))
        else:
            origin = Vector((a, b, side * reach))
            direction = Vector((0, 0, -side))
        ok, loc, nor, idx = o.ray_cast(inv @ origin, (inv.to_3x3() @ direction).normalized())
        if ok:
            out.append((mw @ loc) - direction * offset)
    return out


def tube_along(name, strokes, radius=0.00045, coll=None):
    """Each stroke is a list of world Vectors (at least 3 points). Creates a POLY Curve with a round bevel."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = 2
    cu.use_fill_caps = True
    for stroke in strokes:
        if len(stroke) < 3:
            continue
        sp = cu.splines.new('POLY')
        sp.points.add(len(stroke) - 1)
        for p, v in zip(sp.points, stroke):
            p.co = (v.x, v.y, v.z, 1.0)
    ob = bpy.data.objects.new(name, cu)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob
