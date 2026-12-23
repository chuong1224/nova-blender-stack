"""Soft tissue passes on a dense triangle mesh: relax a region, or fill only its hollows.
Needs numpy only. Works on arrays, so it runs inside or outside Blender. Any length unit."""
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import numpy as np

CUT = .012  # smaller weights count as zero


def read(obj):
    """Local vertex positions and triangles of a static mesh object in Object mode."""
    if obj.type != 'MESH' or obj.mode != 'OBJECT' or obj.modifiers or obj.data.shape_keys:
        raise ValueError("Use an independent static mesh in Object mode")
    mesh = obj.data
    mesh.calc_loop_triangles()
    xyz = np.empty(len(mesh.vertices)*3, 'f')
    mesh.vertices.foreach_get('co', xyz)
    tri = np.empty(len(mesh.loop_triangles)*3, 'i')
    mesh.loop_triangles.foreach_get('vertices', tri)
    return xyz.reshape(-1, 3).astype(float), tri.reshape(-1, 3)


def write(obj, points):
    """Store positions on a copy you made. The vertex count must match."""
    if obj.data.users - obj.data.use_fake_user > 1:
        raise ValueError("Another object shares this mesh. Copy the mesh data first")
    p = np.asarray(points, 'f')
    if p.shape != (len(obj.data.vertices), 3) or not np.isfinite(p).all():
        raise ValueError("Vertex count changed or a position is not finite")
    obj.data.vertices.foreach_set('co', p.ravel())
    obj.data.update()


def fade(value, start, stop):
    """Smooth 0 to 1 between start and stop. Swap them for a falling ramp."""
    t = np.clip((np.asarray(value, float)-start)/(stop-start), 0, 1)
    return t*t*(3-2*t)


def _region(points, triangles, weight, steps, amount):
    p, tri = np.array(points, float), np.asarray(triangles)
    w = np.array(weight, float)
    if p.ndim != 2 or p.shape[1] != 3 or w.shape != (len(p),) or not np.isfinite(p).all():
        raise ValueError("Supply N positions and one weight per vertex")
    if not np.isfinite(w).all() or w.min() < 0 or w.max() > 1 or steps < 1 or not 0 < amount <= 1:
        raise ValueError("Weights and amount stay within 0 and 1, steps is at least 1")
    w[w < CUT] = 0
    if not (w > 0).any():
        raise ValueError("Empty region")
    edge = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
    # Keep every neighbour of a moving vertex. With a partial list the rim is pulled to one
    # side at each step and the outline of the mask appears on the skin.
    edge = np.unique(edge[(w[edge] > 0).any(1)], axis=0)
    ids = np.unique(edge)
    local = np.full(len(p), -1)
    local[ids] = np.arange(len(ids))
    e = local[edge]
    a, b = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])
    count = np.maximum(np.bincount(a, minlength=len(ids)), 1)

    def mean(v):
        v = v.reshape(len(ids), -1)
        out = np.stack([np.bincount(a, v[b, j], len(ids)) for j in range(v.shape[1])], 1)
        return out/count[:, None]
    return p, tri, w[ids], ids, local, mean


def _report(before, after):
    travel = np.linalg.norm(after-before, axis=1)
    return dict(moved=int((travel > 0).sum()), largest=float(travel.max()))


def relax(points, triangles, weight, steps=150, amount=.5):
    """Average each vertex with its neighbours. Melts plane edges and also shrinks
    rounded forms, so measure widths before and after and give the volume back."""
    p, _, w, ids, _, mean = _region(points, triangles, weight, steps, amount)
    q = p[ids]
    for _ in range(steps):
        q = q + amount*w[:, None]*(mean(q)-q)
    out = p.copy()
    out[ids] = q
    return out, _report(p, out)


def fill_hollows(points, triangles, weight, steps=400, amount=.5):
    """Move vertices outward along the surface normal where the skin is concave, never
    inward. Triangles must wind so that their normals point out of the body."""
    p, tri, w, ids, local, mean = _region(points, triangles, weight, steps, amount)
    f = local[tri]
    f = f[(f >= 0).all(1)]
    q = p[ids]
    for step in range(steps):
        if step % 15 == 0:
            n = np.cross(q[f[:, 1]]-q[f[:, 0]], q[f[:, 2]]-q[f[:, 0]])
            total = np.zeros_like(q)
            for corner in range(3):
                total += np.stack([np.bincount(f[:, corner], n[:, j], len(q)) for j in range(3)], 1)
            normal = total/np.maximum(np.linalg.norm(total, axis=1), 1e-12)[:, None]
        rise = ((mean(q)-q)*normal).sum(1)
        q = q + amount*(w*np.maximum(rise, 0))[:, None]*normal
    out = p.copy()
    out[ids] = q
    return out, _report(p, out)


def half_widths(points, levels, band, up=2, side=0, keep=None):
    """Largest distance from the middle plane at each height. Compare before and after
    a relax to see how much jaw or chin width was lost. Pass keep, one True or False per
    vertex, to leave out the neck and the back of the head: they are often wider."""
    p = np.asarray(points, float)
    if keep is not None:
        p = p[np.asarray(keep, bool)]
    rows = {}
    for level in levels:
        near = np.abs(p[:, up]-level) <= band
        if not near.any():
            raise ValueError(f"No vertex near height {level}")
        rows[float(level)] = float(np.abs(p[near, side]).max())
    return rows
