"""Skin between the lips and the cheek: measure it, then solve it again as one smooth sheet.
Needs numpy and scipy. Works on arrays, so it can run in a Python outside Blender. Any length unit.
Default axes: x to the side, front along -y, z up."""
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import numpy as np
import scipy.sparse as sp
from scipy.signal import find_peaks
from scipy.sparse.linalg import spsolve


def sheet(points, triangles, free, reach=None, axis=1):
    """Give every free vertex a new depth, so that the patch becomes one bent sheet. All other vertices stay.
    The sheet leaves the skin around it at the same slope. Free the whole width and length of a fold: a part of
    the fold that is held keeps its slope and goes on into the sheet.
    free: one True or False per vertex. axis: the depth axis; only this coordinate changes.
    reach: length over which the sheet bends freely. Beyond it the sheet also pulls tight. None means bending only.
    Returns (points, report). free is the number of vertices, lowest and highest are the smallest and largest change
    of the depth coordinate: with the front along -y, lowest is the largest move forward.
    A move much larger than the hollow you meant to fill means that the patch reaches too far round the side: there it
    leaves the rim at a steep slope and bulges.
    The patch and the two rows of held triangles around it must be a relief along the depth axis, inside the mesh:
    the slope at the rim is read there. The function stops when they fold back or reach an open border."""
    p, tri = np.array(points, float), np.asarray(triangles, int).reshape(-1, 3)
    free = np.asarray(free)
    if p.ndim != 2 or p.shape[1] != 3 or not np.isfinite(p).all():
        raise ValueError("Supply N finite positions")
    if free.dtype != bool or free.shape != (len(p),):
        raise ValueError("free needs one True or False per vertex")
    if not free.any() or free.all():
        raise ValueError("Leave some vertices free and hold the others")
    if axis not in (0, 1, 2):
        raise ValueError("axis is 0, 1 or 2")
    if reach is not None and not (np.isfinite(reach) and reach > 0):
        raise ValueError("reach is a positive length or None")

    core = tri[free[tri].any(1)]                        # triangles that touch the patch
    if not free[np.unique(core)].sum() == free.sum():
        raise ValueError("A free vertex belongs to no triangle")
    ring = np.zeros(len(p), bool)
    ring[core] = True
    near = tri[ring[tri].any(1)]                        # one more row, to know the slope around the patch
    edge = np.sort(np.concatenate([near[:, [0, 1]], near[:, [1, 2]], near[:, [2, 0]]]), axis=1)
    edge, uses = np.unique(edge, axis=0, return_counts=True)
    if (uses[ring[edge].any(1)] != 2).any():
        raise ValueError("The patch or the held row beside it lies on an open border or on an edge with more than "
                         "two faces. Keep two held rows between the patch and the border")
    ids = np.unique(near)
    local = np.full(len(p), -1)
    local[ids] = np.arange(len(ids))
    t, n = local[near], len(ids)

    flat = np.delete(p[ids], axis, axis=1)
    scale = np.linalg.norm(p[edge[:, 0]] - p[edge[:, 1]], axis=1).mean()
    flat = flat / scale
    a, b = flat[t[:, 1]] - flat[t[:, 0]], flat[t[:, 2]] - flat[t[:, 0]]
    turn = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    true = np.linalg.norm(np.cross(p[near[:, 1]] - p[near[:, 0]], p[near[:, 2]] - p[near[:, 0]]), axis=1) / scale**2
    # The solve replaces the depth of triangles that are free all over, so only their outline must be sound.
    wrong = (turn * np.sign(turn.sum()) <= 0) | (~free[near].all(1) & (np.abs(turn) <= .02 * true))
    if wrong.any():
        raise ValueError("The skin folds back or stands on edge along the depth axis near %s, in the patch or in the "
                         "two held rows beside it. Move the edge of the patch away from the crease"
                         % np.round(p[near[wrong][0]].mean(0), 3).tolist())

    rows, cols, vals, area = [], [], [], np.zeros(n)
    for k in range(3):
        o, i, j = t[:, k], t[:, (k + 1) % 3], t[:, (k + 2) % 3]
        u, v = flat[i] - flat[o], flat[j] - flat[o]
        c = np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0])
        w = (u * v).sum(1) / np.maximum(c, 1e-12) / 2
        if (np.abs(w) > 1e4).any():
            raise ValueError("Points almost coincide near %s: merge them by distance in Blender, before you read the "
                             "mesh. Or a triangle there is squashed to a line: flip its long edge or move a point"
                             % np.round(p[near[np.abs(w).argmax()]].mean(0), 3).tolist())
        rows += [i, j]
        cols += [j, i]
        vals += [w, w]
        np.add.at(area, o, c / 6)
    m = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), (n, n))
    lap = (m - sp.diags(np.asarray(m.sum(1)).ravel())).tocsr()
    use = np.zeros(n)
    use[local[np.unique(core)]] = 1
    bend = sp.diags(use / np.sqrt(area)) @ lap
    f, h = np.where(free[ids])[0], np.where(~free[ids])[0]
    y = p[ids, axis]
    pull = 0. if reach is None else (scale / reach) ** 2
    left = bend[:, f].T @ bend[:, f] - pull * lap[f][:, f]
    right = -(bend[:, f].T @ (bend[:, h] @ y[h])) + pull * (lap[f][:, h] @ y[h])
    new = spsolve(left.tocsc(), right)
    if not np.isfinite(new).all():
        raise ValueError("The patch could not be solved. Hold a full ring of vertices around it")
    out = p.copy()
    out[ids[f], axis] = new
    move = new - y[f]
    return out, dict(free=len(f), lowest=float(move.min()), highest=float(move.max()))


def hollow(xs, forward):
    """Deepest place of a section below the straight line stretched over its high points: (depth, x).
    xs: positions from the middle to the side. forward: how far the skin stands forward at each one.
    A round cheek gives almost 0. A valley between the lips and the cheek gives its depth."""
    x, d = np.asarray(xs, float), np.asarray(forward, float)
    if x.ndim != 1 or x.shape != d.shape or len(x) < 3 or (np.diff(x) <= 0).any():
        raise ValueError("Supply increasing positions with one depth each, three or more")
    if not np.isfinite(x).all() or not np.isfinite(d).all():
        raise ValueError("The section has a gap. Shorten it to the part that has skin")
    top = []
    for q in zip(x, d):
        while len(top) > 1 and (top[-1][0]-top[-2][0])*(q[1]-top[-2][1]) >= (top[-1][1]-top[-2][1])*(q[0]-top[-2][0]):
            top.pop()
        top.append(q)
    gap = np.interp(x, *np.array(top).T) - d
    k = int(gap.argmax())
    return float(gap[k]), float(x[k])


def lips(heights, forward, nose, chin, step=None):
    """Read a face profile along the middle and compare both lips with the straight line from nose tip to chin.
    heights: from the nose down to the chin. forward: how far the skin stands forward at each height.
    nose, chin: (low, high) height ranges that contain the nose tip and the front of the chin.
    step: smallest bump that counts as a lip; None takes 0.3 % of the distance from nose tip to chin.
    The lips are found by their shape, not at fixed heights, so the reading stays valid when the mouth moves. The nose
    tip and the chin must stand out inside their ranges; otherwise the function stops. Look at points before you use
    the numbers: a bump under the nose can still pass for a lip when both lips melt into one."""
    z, d = np.asarray(heights, float), np.asarray(forward, float)
    if z.ndim != 1 or z.shape != d.shape or len(z) < 8:
        raise ValueError("Supply one depth per height, from the nose down to the chin")
    if not np.isfinite(d).all() or not np.isfinite(z).all():
        raise ValueError("The profile has a gap, for example an open mouth. Leave those heights out")
    order = np.argsort(-z)
    z, d = z[order], d[order]
    if (np.diff(z) == 0).any():
        raise ValueError("Two depths at the same height")

    def foremost(limits, name):
        i = np.where((z >= min(limits)) & (z <= max(limits)))[0]
        if not len(i):
            raise ValueError("No height inside the %s range" % name)
        k = i[d[i].argmax()]
        if k in (0, len(d) - 1):
            raise ValueError("The profile ends at the foremost point of the %s. Extend it past that point" % name)
        if d[k - 1] > d[k] or d[k + 1] > d[k]:
            raise ValueError("The %s does not stand out inside its range: the skin goes on further forward at height "
                             "%g. Move the range so that it holds the %s and not a lip" % (name, z[k], name))
        return k
    tip, point = foremost(nose, "nose"), foremost(chin, "chin")
    if point - tip < 6:
        raise ValueError("The nose must lie above the chin, with the lips between them")
    inner = d[tip:point + 1]
    step = .003 * (z[tip] - z[point]) if step is None else step
    peaks = find_peaks(inner, prominence=step)[0] + tip
    if len(peaks) != 2:
        found = ", ".join("%g" % z[i] for i in peaks) or "none"
        raise ValueError("Expected two lips between nose and chin, found bumps at: %s. "
                         "Smooth the profile, change step or check the ranges" % found)
    up, low = peaks
    line = up + d[up:low + 1].argmin()
    fold = low + d[low:point + 1].argmin()

    def ahead(i):
        return float(d[i] - np.interp(z[i], [z[point], z[tip]], [d[point], d[tip]]))
    at = dict(nose=tip, upper=up, line=line, lower=low, fold=fold, chin=point)
    return dict(points={k: (float(z[i]), float(d[i])) for k, i in at.items()},
                upper=ahead(up), lower=ahead(low),            # positive: in front of the line
                lower_drop=float(z[line] - z[low]),           # how far the lower lip peaks below the mouth line
                lower_over_chin=float(d[low] - d[point]))
