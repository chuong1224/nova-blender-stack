# -*- coding: utf-8 -*-
"""Build a blockout from a smooth signed distance function (SDF) -> OpenVDB -> mesh
(runs inside Blender, through MCP).

  import sdf_vdb as sv
  def head(p):                     # p = [X, Y, Z] numpy float32 arrays, metres; face towards -Y, Z up
      x, y, z = p; pm = [np.abs(x), y, z]        # left-right symmetry
      d = sv.ellipsoid(p, (0, 0.014, 0.026), (0.073, 0.093, 0.078))
      d = sv.smooth_union(d, sv.ellipsoid(pm, (0.034, -0.062, -0.028), (0.026, 0.024, 0.03)), 0.02)
      return d
  o, n_verts, seconds = sv.build_mesh(head, ((-0.095, 0.095), (-0.125, 0.115), (-0.195, 0.13)), 0.0007, "Head")

Every build writes the VDB under a NEW name (Blender caches volumes by file path) and deletes old VDB files.
Needs the `openvdb` module shipped with Blender (check: `import openvdb`).
"""
import os
import sys
import tempfile
import time

sys.dont_write_bytecode = True
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import numpy as np

F = np.float32


def length(p):
    return np.sqrt(p[0] * p[0] + p[1] * p[1] + p[2] * p[2])


def ellipsoid(p, c, r):
    q = [(p[i] - F(c[i])) / F(r[i]) for i in range(3)]
    k0 = length(q)
    q2 = [(p[i] - F(c[i])) / F(r[i] * r[i]) for i in range(3)]
    k1 = length(q2) + F(1e-12)
    return k0 * (k0 - 1) / k1


def sphere(p, c, r):
    return length([p[i] - F(c[i]) for i in range(3)]) - F(r)


def capsule(p, a, b, r):
    pa = [p[i] - F(a[i]) for i in range(3)]
    ba = [F(b[i] - a[i]) for i in range(3)]
    h = np.clip((pa[0] * ba[0] + pa[1] * ba[1] + pa[2] * ba[2]) / (ba[0] ** 2 + ba[1] ** 2 + ba[2] ** 2), 0, 1)
    return length([pa[i] - ba[i] * h for i in range(3)]) - F(r)


def smooth_union(a, b, k):
    k = F(k)
    h = np.clip(F(0.5) + F(0.5) * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smooth_subtract(a, b, k):
    """a minus b (b is the shape to carve out)."""
    return -smooth_union(-a, b, k)


def tilt(p, center, degrees):
    """Rotate around the Y axis through `center` (degrees, positive = outer side tilts up). Used for an
    almond eye opening."""
    t = np.radians(degrees)
    dx, dz = p[0] - F(center[0]), p[2] - F(center[2])
    ct, st = F(np.cos(t)), F(np.sin(t))
    return [F(center[0]) + ct * dx + st * dz, p[1], F(center[2]) - st * dx + ct * dz]


def density(sdf_fn, bounds, step):
    """Compute density (0..1, surface at 0.5) on the grid one X slice at a time to save RAM."""
    xs = [np.arange(b[0], b[1] + step, step, dtype=F) for b in bounds]
    out = np.empty((len(xs[0]), len(xs[1]), len(xs[2])), dtype=F)
    Y, Z = np.meshgrid(xs[1], xs[2], indexing='ij')
    for i, xv in enumerate(xs[0]):
        X = np.full_like(Y, xv)
        out[i] = np.clip(F(0.5) - sdf_fn([X, Y, Z]) / F(2 * step), 0, 1)
    return out, (bounds[0][0], bounds[1][0], bounds[2][0])


def build_mesh(sdf_fn, bounds, step, name, temp_dir=None):
    """Build mesh object `name` from an SDF function. Replaces an old object with the same name.
    Returns (object, vertex count, seconds)."""
    import bpy
    import openvdb
    t0 = time.time()
    dens, origin = density(sdf_fn, bounds, step)
    g = openvdb.FloatGrid()
    g.copyFromArray(dens)
    g.name = "density"
    g.transform = openvdb.createLinearTransform(voxelSize=step)
    tm = temp_dir or os.path.join(tempfile.gettempdir(), "sdf_vdb")
    os.makedirs(tm, exist_ok=True)
    for f in os.listdir(tm):
        if f.endswith(".vdb"):
            try:
                os.remove(os.path.join(tm, f))
            except OSError:
                pass
    path = os.path.join(tm, "%s_%d.vdb" % (name, int(time.time() * 1000)))
    openvdb.write(path, grids=[g])
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for n in (name, name + "_Vol"):
        o = bpy.data.objects.get(n)
        if o:
            data = o.data
            bpy.data.objects.remove(o)
            if data is not None and data.users == 0:
                if isinstance(data, bpy.types.Mesh):
                    bpy.data.meshes.remove(data)
                elif isinstance(data, bpy.types.Volume):
                    bpy.data.volumes.remove(data)
    vol = bpy.data.volumes.new(name + "_Vol")
    vol.filepath = path
    vo = bpy.data.objects.new(name + "_Vol", vol)
    bpy.context.scene.collection.objects.link(vo)
    vo.location = origin
    me = bpy.data.meshes.new(name)
    mo = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(mo)
    m = mo.modifiers.new("v2m", "VOLUME_TO_MESH")
    m.object = vo
    m.threshold = 0.5
    m.resolution_mode = 'GRID'
    m.adaptivity = 0.0
    for s in bpy.context.selected_objects:
        s.select_set(False)
    bpy.context.view_layer.objects.active = mo
    mo.select_set(True)
    bpy.ops.object.modifier_apply(modifier="v2m")
    bpy.data.objects.remove(vo)
    for v in list(bpy.data.volumes):
        if v.users == 0:
            bpy.data.volumes.remove(v)
    for poly in mo.data.polygons:
        poly.use_smooth = True
    return mo, len(mo.data.vertices), round(time.time() - t0, 1)
