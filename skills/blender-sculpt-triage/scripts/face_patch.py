"""Local face sections and reversible proposals. Coordinates are (right, down, forward) mm."""
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import numpy as np


def _static(obj):
    if (obj.type != 'MESH' or obj.mode != 'OBJECT' or obj.modifiers or
            obj.data.shape_keys or not len(obj.data.vertices)):
        raise ValueError("Use an independent static mesh in Object mode")


def geometry(obj):
    """Read the standard head-local frame. Ignore object and camera transforms."""
    _static(obj)
    mesh = obj.data
    xyz = np.empty(len(mesh.vertices)*3, 'f')
    mesh.vertices.foreach_get('co', xyz)
    if not np.isfinite(xyz).all():
        raise ValueError("Non-finite mesh")
    tri = np.empty(len(mesh.loop_triangles)*3, 'i')
    mesh.loop_triangles.foreach_get('vertices', tri)
    return xyz.reshape(-1, 3)[:, [0, 2, 1]].astype(float)*[1000, -1000, -1000], tri.reshape(-1, 3)


def sections(obj, heights, offsets, side):
    """Fixed signed samples and the sampled envelope, including separate lateral peaks."""
    _static(obj)
    x, h = np.asarray(offsets, float), np.asarray(heights, float)
    if (x.ndim != 1 or h.ndim != 1 or not h.size or not np.isfinite(x).all()
            or not np.isfinite(h).all() or not np.all(np.diff(x) > 0)
            or side <= 0 or not all(i in x for i in (-side, 0, side))):
        raise ValueError("Supply increasing offsets containing zero and both side markers")
    start = min(c[1] for c in obj.bound_box) - .05
    rows = []
    for level in h:
        depths = []
        for u in x:
            ok, hit, _, _ = obj.ray_cast((u*.001, start, -level*.001), (0, 1, 0))
            if not ok or not np.isfinite(hit.y):
                raise ValueError(f"Missing surface at x={u}, h={level}")
            depths.append(-1000*hit.y)
        d = np.asarray(depths)
        left, mid, right = [float(d[np.flatnonzero(x == i)[0]]) for i in (-side, 0, side)]
        peaks = []
        for sign in (-1, 1):
            ids = np.flatnonzero(sign*x > 0)
            j = ids[d[ids].argmax()]
            peaks.append((float(x[j]), depths[j]))
        rows.append(dict(height=float(level), depths=depths, peaks=peaks,
                         center=mid, relief=(left+right)/2-mid, envelope=max(depths)))
    return dict(offsets=x.tolist(), side=float(side), rows=rows)


def front_patch(obj, points, triangles, mask, seed, tolerance=.02):
    """Limit a candidate mask to the visible connected sheet around seed."""
    _static(obj)
    allowed = np.asarray(mask, bool)
    if allowed.shape != (len(points),) or not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("Invalid selection or tolerance")
    visible = np.zeros(len(points), bool)
    start = min(c[1] for c in obj.bound_box) - .05
    for i in np.flatnonzero(allowed):
        x, h, d = points[i]
        ok, hit, _, _ = obj.ray_cast((x*.001, start, -h*.001), (0, 1, 0))
        # Boundary rays can graze an open edge. Probe a sub-micron ring
        # only on a miss and use the nearest hit, never a deeper sheet.
        if not ok:
            hits = []
            for dx in (-.0001, 0., .0001):
                for dh in (-.0001, 0., .0001):
                    found, point, _, _ = obj.ray_cast(((x+dx)*.001, start, -(h+dh)*.001), (0, 1, 0))
                    if found:
                        hits.append(-1000*point.y)
            visible[i] = bool(hits) and abs(max(hits)-d) <= tolerance
        else:
            visible[i] = abs(-1000*hit.y-d) <= tolerance
    if not 0 <= seed < len(points) or not visible[seed]:
        raise ValueError("Choose a visible seed inside the selection")
    neighbors = {}
    for face in triangles[visible[triangles].sum(axis=1) >= 2]:
        group = {int(i) for i in face if visible[i]}
        for i in group:
            neighbors.setdefault(i, set()).update(group)
    seen, todo = {seed}, [seed]
    while todo:
        for i in neighbors.get(todo.pop(), set()) - seen:
            seen.add(i)
            todo.append(i)
    chosen = np.zeros(len(points), bool)
    chosen[list(seen)] = True
    return chosen


def _selection(points, mask):
    mask = np.asarray(mask, bool)
    if (points.shape != (len(points), 3) or mask.shape != (len(points),)
            or not mask.any() or not np.isfinite(points).all()):
        raise ValueError("Expected finite XYZ rows and a nonempty selection")
    return mask


def handles(points, mask, targets, radius):
    """Map vertex IDs to signed forward travel in mm. Use zero to pin."""
    mask = _selection(points, mask)
    ids = list(targets)
    if (not ids or len(ids) > 256 or not np.isfinite(radius) or radius <= 0 or
            any(not isinstance(i, (int, np.integer)) or i < 0 or i >= len(mask) or not mask[i] for i in ids)):
        raise ValueError("Invalid handles, mask or radius")
    moves = np.array([targets[i] for i in ids], float)
    if moves.shape != (len(ids),) or not np.isfinite(moves).all():
        raise ValueError("Need one finite distance per handle")
    centers = points[ids]

    def kernel(batch):
        t = np.linalg.norm(batch[:, None, :]-centers, axis=2)/radius
        u = np.clip(t, 0, 1)
        return (1-u)**4*(1+4*u)

    matrix = kernel(centers)
    if np.linalg.cond(matrix) > 1e8:
        raise ValueError("Coincident or unstable controls")
    weights = np.linalg.solve(matrix, moves)
    result = np.zeros(len(points))
    chosen = np.flatnonzero(mask)
    for i in range(0, len(chosen), 2048):
        subset = chosen[i:i+2048]
        result[subset] = kernel(points[subset]) @ weights
    result[ids] = moves
    return result


def band(points, mask, width, heights, travel, center=0.):
    """Flat interior with smooth lateral and vertical transitions. Return distances only."""
    mask = _selection(points, mask)
    inner, outer = width
    top, upper, lower, bottom = heights
    if (not 0 <= inner < outer or not top < upper <= lower < bottom or
            not np.isfinite([*width, *heights, center, travel]).all()):
        raise ValueError("Invalid band dimensions")

    def ease(t):
        v = np.clip(t, 0, 1)
        return v*v*(3-2*v)

    x, h = points[mask, :2].T
    d = np.zeros(len(points))
    d[mask] = (travel*ease((outer-abs(x-center))/(outer-inner)) *
               ease((h-top)/(upper-top))*ease((bottom-h)/(bottom-lower)))
    return d


def _pairs(p, tri, relevant):
    from mathutils.bvhtree import BVHTree
    faces = tri[relevant]
    ids, local = np.unique(faces, return_inverse=True)
    tree = BVHTree.FromPolygons(p[ids].tolist(), local.reshape(-1, 3).tolist(), all_triangles=True)
    return {(int(relevant[i]), int(relevant[j])) for i, j in tree.overlap(tree)
            if i < j and not set(faces[i]).intersection(faces[j])}


def inspect(before, after, triangles, mask, pins=(), min_ratio=.1):
    """Compare aligned, same-topology surfaces and report new non-adjacent intersections."""
    mask = _selection(before, mask)
    tri = np.asarray(triangles)
    if (after.shape != before.shape or not np.isfinite(after).all() or not 0 < min_ratio <= 1
            or tri.ndim != 2 or tri.shape[1] != 3 or not len(tri)
            or not np.issubdtype(tri.dtype, np.integer) or tri.min() < 0 or tri.max() >= len(before)):
        raise ValueError("Incompatible geometry")
    pins = list(pins)
    if any(not isinstance(i, (int, np.integer)) or not 0 <= i < len(mask) for i in pins):
        raise ValueError("Invalid pin")
    diff = after-before
    move = np.linalg.norm(diff, axis=1)
    changed = move > 0
    active = changed[tri].any(axis=1)
    f = tri[active]
    if np.any(changed) and not len(f):
        raise ValueError("No affected faces")
    bad = contacts = 0
    if len(f):
        def normals(arr):
            a, b, c = arr[f].transpose(1, 0, 2)
            return np.cross(b-a, c-a)
        old, new = normals(before), normals(after)
        base = np.sum(old*old, axis=1)
        bad = int(np.count_nonzero((base <= 1e-18) | (np.sum(old*new, axis=1) < base*min_ratio)))
        lo = after[f].min(axis=(0, 1))
        hi = after[f].max(axis=(0, 1))
        nearby = np.flatnonzero(active | ((after[tri].min(axis=1) <= hi).all(axis=1) &
                                          (after[tri].max(axis=1) >= lo).all(axis=1)))
        hits = _pairs(after, tri, nearby)
        if hits:
            contacts = len(hits - _pairs(before, tri, nearby))
    outside = float(move[~mask].max(initial=0))
    fixed = float(move[pins].max(initial=0)) if pins else 0.
    return dict(changed=int(changed.sum()), forward=float(diff[:, 2].max(initial=0)),
                backward=float(-diff[:, 2].min(initial=0)), outside=outside, pin_drift=fixed,
                unsafe_faces=bad, new_intersections=contacts,
                safe=not (bad or contacts or fixed > 1e-5 or outside > 1e-5))
