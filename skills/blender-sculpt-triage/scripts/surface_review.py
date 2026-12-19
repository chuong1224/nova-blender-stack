"""Read-only multi-view comparisons of unrelated static surfaces. Units are mm."""
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import numpy as np


def _points(a):
    a = np.asarray(a, dtype=float)
    if a.ndim != 2 or a.shape[1] != 3 or len(a) < 3 or not np.isfinite(a).all():
        raise ValueError("Expected finite N by 3 coordinates")
    return a


def align(points, source, target, *, scale=True, max_rms):
    """Fit ordered corresponding landmarks. Return transformed points and diagnostics."""
    p, a, b = map(_points, (points, source, target))
    if a.shape != b.shape or not np.isfinite(max_rms) or max_rms < 0:
        raise ValueError("Check paired landmarks and RMS tolerance")
    x, y = a - a.mean(0), b - b.mean(0)
    for z in (x, y):
        s = np.linalg.svd(z, compute_uv=False)
        if s[1] <= s[0] * 1e-5 or len(np.unique(z, axis=0)) < len(z):
            raise ValueError("Use distinct, well-spread, non-collinear anchors")
    u, w, vt = np.linalg.svd(x.T @ y)
    if w[1] <= w[0] * 1e-10:
        raise ValueError("Ambiguous landmark correspondence")
    if np.linalg.det(u @ vt) < 0:
        if w[2] > w[0] * 1e-10:
            raise ValueError("Reflected landmark fit. Check side labels")
        u[:, -1] *= -1
    rot = u @ vt
    gain = float(np.sum((x @ rot) * y) / np.sum(x * x)) if scale else 1.
    offset = b.mean(0) - gain * a.mean(0) @ rot
    err = np.linalg.norm(gain * a @ rot + offset - b, axis=1)
    rms = float(np.sqrt(np.mean(err ** 2)))
    if not np.isfinite(rms) or not gain > 0 or rms > max_rms:
        raise ValueError("Fit exceeds tolerance or is invalid")
    return gain * p @ rot + offset, dict(scale=gain, rotation=rot, offset=offset,
                                         rms=rms, residuals=err)


def surface(points, faces):
    """Build a Blender BVH from one skin. No shared vertex order is required."""
    from mathutils.bvhtree import BVHTree
    p, t = _points(points), np.asarray(faces)
    if (t.ndim != 2 or t.shape[1] != 3 or not t.size or
            not np.issubdtype(t.dtype, np.integer) or t.min() < 0 or t.max() >= len(p)):
        raise ValueError("Expected valid triangle indices")
    # Work in batches to bound peak memory on dense sculpt meshes.
    for start in range(0, len(t), 65536):
        a, b, c = p[t[start:start+65536]].transpose(1, 0, 2)
        if np.any(np.linalg.norm(np.cross(b-a, c-a), axis=1) == 0):
            raise ValueError("Degenerate triangle")
    return (BVHTree.FromPolygons(p.tolist(), t.tolist(), all_triangles=True),
            float(np.max(np.linalg.norm(p[:, (0, 2)], axis=1))))


def _axis(values):
    a = np.asarray(values, float)
    if a.ndim != 1 or not a.size or not np.isfinite(a).all() or (np.diff(a) <= 0).any():
        raise ValueError("Use finite increasing sample positions")
    return a


def sample(mesh, columns, rows, angle=0., min_cos=.2):
    """Orthographic first hits in a right, down, forward frame at the given yaw."""
    x, h = _axis(columns), _axis(rows)
    if not np.isfinite(angle) or not 0 <= min_cos <= 1:
        raise ValueError("Invalid view angle or incidence limit")
    tree, radius = mesh
    r = radius + 1.
    a = np.radians(angle)
    c, s = float(np.cos(a)), float(np.sin(a))
    direction = (-s, 0., -c)
    depth = np.full((len(h), len(x)), np.nan)
    hit = np.zeros(depth.shape, bool)
    starts = [(float(u*c+r*s), float(-u*s+r*c)) for u in x]
    for i, y in enumerate(h):
        for j, (u, v) in enumerate(starts):
            pt, normal, _, _ = tree.ray_cast((u, float(y), v), direction)
            if pt is not None:
                hit[i, j] = True
                if abs(normal.x*s + normal.z*c) >= min_cos:
                    depth[i, j] = pt.x*s + pt.z*c
    return dict(depth=depth, hit=hit, columns=x.copy(), rows=h.copy(),
                angle=float(angle), min_cos=float(min_cos))


def compare(candidate, reference, mask=None, *, min_coverage=.5):
    """Signed visible depth difference. Separate coverage and silhouette disagreement."""
    for key in ('columns', 'rows', 'angle', 'min_cos'):
        if not np.array_equal(candidate[key], reference[key]):
            raise ValueError("Require identical view and sampling")
    a, b = candidate['depth'], reference['depth']
    region = np.ones_like(a, bool) if mask is None else np.asarray(mask)
    if region.shape != a.shape or region.dtype != bool or not 0 <= min_coverage <= 1:
        raise ValueError("Check region and coverage threshold")
    union = region & (candidate['hit'] | reference['hit'])
    valid = union & np.isfinite(a) & np.isfinite(b)
    count = int(valid.sum())
    coverage = count / max(1, int(union.sum()))
    if not count or coverage < min_coverage:
        raise ValueError("Insufficient common visible area")
    diff = np.where(valid, a-b, np.nan)
    d = diff[valid]
    mismatch = union & (candidate['hit'] ^ reference['hit'])
    return dict(delta=diff, count=count, coverage=coverage,
                outline_pixels=int(mismatch.sum()), union_pixels=int(union.sum()),
                bias=float(np.mean(d)), median_abs=float(np.median(abs(d))),
                p90_abs=float(np.percentile(abs(d), 90)))


def colors(delta, limit):
    """RGBA bytes. Blue behind, white at zero, orange in front, missing transparent."""
    if not np.isfinite(limit) or limit <= 0:
        raise ValueError("Use a positive fixed range")
    d = np.asarray(delta, float)
    if d.ndim != 2 or not d.size:
        raise ValueError("Expected a non-empty 2D depth map")
    ok = np.isfinite(d)
    w = np.clip(np.where(ok, d, 0.) / limit, -1., 1.)[..., None]
    end = np.where(w < 0, [37, 110, 224], [242, 88, 33])
    rgba = np.zeros(d.shape + (4,), np.uint8)
    rgba[..., :3] = np.rint(245 + abs(w) * (end - 245)).astype(np.uint8)
    rgba[..., 3] = ok * 255
    return rgba
