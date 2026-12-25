"""Cut a triangle mesh and read its depth, so a body is judged by its sections and not only by its outline.
Needs numpy only. Works on arrays, inside or outside Blender. Any length unit.
Default axes: x to the side, front along -y, z up."""
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import numpy as np


def cut(points, tri, axis, value, keep=None):
    """Segments (n, 2, 3) where the plane axis = value crosses the mesh. keep: mask per vertex, to leave out arms."""
    p = np.asarray(points, float)
    t = np.asarray(tri, int).reshape(-1, 3)
    if keep is not None:
        t = t[np.asarray(keep, bool)[t].all(1)]
    s = p[t][:, :, axis] - value
    s = np.where(s == 0, 1e-9, s)               # a vertex exactly on the plane counts as just above it
    hit = (s.min(1) < 0) & (s.max(1) > 0)
    t, s = t[hit], s[hit]
    ends = np.full((len(t), 3, 3), np.nan)
    for k, (a, b) in enumerate(((0, 1), (1, 2), (2, 0))):
        c = s[:, a] * s[:, b] < 0
        f = (s[c, a] / (s[c, a] - s[c, b]))[:, None]
        ends[c, k] = p[t[c, a]] + (p[t[c, b]] - p[t[c, a]]) * f
    ok = ~np.isnan(ends[:, :, 0])
    return ends[ok].reshape(-1, 2, 3)


def depth(points, tri, height, xs, keep=None):
    """{x: (front y, back y)} of the section at this height; None where the section does not reach x.
    On an open shell with one layer, front and back are the same surface. Close the mesh, or read one side only."""
    seg = cut(points, tri, 2, height, keep)[:, :, :2]
    out = {}
    for x in xs:
        a, b = seg[:, 0], seg[:, 1]
        c = (a[:, 0] - x) * (b[:, 0] - x) <= 0
        a, b = a[c], b[c]
        w = b[:, 0] - a[:, 0]
        f = np.where(np.abs(w) < 1e-12, .5, (x - a[:, 0]) / np.where(np.abs(w) < 1e-12, 1, w))
        y = a[:, 1] + (b[:, 1] - a[:, 1]) * f
        out[x] = (float(y.min()), float(y.max())) if len(y) else None
    return out


def compare(points, tri, targets, keep=None):
    """targets: {height: {'front': {x: y}, 'back': {x: y}}}. Returns rows (height, side, x, wanted, found, difference) and
    a summary. found is None where the mesh has no surface at that place; such rows are counted, not averaged."""
    rows = []
    for h, sides in targets.items():
        for side, want in sides.items():
            if side not in ("front", "back"):
                raise ValueError("Use 'front' or 'back'")
            got = depth(points, tri, h, list(want), keep)
            for x, y in want.items():
                g = None if got[x] is None else got[x][0 if side == "front" else 1]
                rows.append((h, side, x, y, g, None if g is None else g - y))
    d = np.array([abs(r[5]) for r in rows if r[5] is not None])
    return rows, {"points": len(rows), "missing": sum(r[5] is None for r in rows),
                  "mean": float(d.mean()) if len(d) else None, "largest": float(d.max()) if len(d) else None}


def draw(path, points, tri, heights, sides=(), targets=None, keep=None, columns=4):
    """Write the sections as line drawings into one SVG file: horizontal cuts first, then vertical cuts at x = sides.
    Target points are red dots. Existing files are not replaced."""
    p = np.asarray(points, float)
    k = np.ones(len(p), bool) if keep is None else np.asarray(keep, bool)
    lo, hi = p[k].min(0), p[k].max(0)
    span = float(max(hi[0] - lo[0], hi[1] - lo[1]))
    cells = [("z %g" % h, cut(p, tri, 2, h, keep)[:, :, [0, 1]], 1, h) for h in heights]
    cells += [("x %g" % s, cut(p, tri, 0, s, keep)[:, :, [1, 2]], -1, None) for s in sides]
    size, pad, body = 300., 14., []
    for n, (name, seg, sign, h) in enumerate(cells):
        ox, oy = (n % columns) * size, (n // columns) * size
        if sign > 0:
            c, s = (lo[:2] + hi[:2]) / 2, (size - 2 * pad) / max(span, 1e-9)
        else:
            c, s = (lo[1:] + hi[1:]) / 2, (size - 2 * pad) / max(float((hi[1:] - lo[1:]).max()), 1e-9)

        def at(q):
            return ox + size / 2 + (q[0] - c[0]) * s, oy + size / 2 + sign * (q[1] - c[1]) * s
        d = " ".join("M%.1f %.1fL%.1f %.1f" % (*at(a), *at(b)) for a, b in seg)
        body.append('<rect x="%.0f" y="%.0f" width="%.0f" height="%.0f" fill="none" stroke="#ddd"/>' % (ox, oy, size, size))
        body.append('<path d="%s" fill="none" stroke="#000" stroke-width="1"/>' % d)
        body.append('<text x="%.0f" y="%.0f" font-size="14" fill="#00a">%s</text>' % (ox + 6, oy + 18, name))
        for want in (targets or {}).get(h, {}).values() if h is not None else ():
            for x, y in want.items():
                body.append('<circle cx="%.1f" cy="%.1f" r="3" fill="#d00"/>' % at((x, y)))
    w, t = columns * size, ((len(cells) + columns - 1) // columns) * size
    with open(path, "x", encoding="utf-8") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" width="%.0f" height="%.0f" viewBox="0 0 %.0f %.0f">'
                '<rect width="100%%" height="100%%" fill="#fff"/>%s</svg>' % (w, t, w, t, "".join(body)))
    return path
