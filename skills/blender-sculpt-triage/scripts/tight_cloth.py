"""Stretched cloth around a trunk, clearance between a garment and the skin, clean garment borders.
Needs numpy and scipy (not shipped with Blender: run it in a Python outside Blender on exported arrays,
or install scipy yourself). Any length unit. Axes: x to the side, front along -y, z up."""
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree


def normals(points, tri):
    """Unit vertex normals. They point out of the body when the triangles do."""
    p, t = np.asarray(points, float), np.asarray(tri, int)
    c = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    n = np.stack([sum(np.bincount(t[:, i], c[:, j], len(p)) for i in range(3)) for j in range(3)], 1)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


def check_facing(points, tri):
    """Raise when triangles are turned both ways, or when a connected piece faces into the body. A wrong side makes every
    distance a lie. Pass the whole trunk: a patch cut from a hollow looks reversed. A nearly flat piece cannot be judged.
    Loose triangles are judged as one surface when their corners lie at exactly the same positions."""
    p, t = np.asarray(points, float), np.asarray(tri, int)
    if len(t) == 0:
        raise ValueError("No triangles")
    e = np.r_[t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]].astype(np.int64)
    if len(np.unique(e[:, 0] * len(p) + e[:, 1])) < len(e):
        raise ValueError("Triangles are turned both ways, or more than two share an edge. Repair the skin mesh first")
    c = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]) / 2
    area, m = np.linalg.norm(c, axis=1), p[t].mean(1)

    def reversed_piece(e):
        link = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(p), len(p)))
        piece = np.unique(connected_components(link, False)[1][e[:len(t), 0]], return_inverse=True)[1]
        size = np.bincount(piece, area)
        mid = np.stack([np.bincount(piece, area * m[:, k]) for k in range(3)], 1) / np.maximum(size, 1e-300)[:, None]
        volume = np.bincount(piece, ((m - mid[piece]) * c).sum(1)) / 3
        # The areas of a closed piece add up to zero, even in a thin shell: any negative volume there is a reversed one.
        # The more a piece looks one way, like a patch, the more it may curve inward before it counts as reversed.
        one_way = np.linalg.norm(np.stack([np.bincount(piece, c[:, k]) for k in range(3)], 1), axis=1)
        return (volume < -(.01 * one_way * size ** .5 + 1e-6 * size ** 1.5)).any()

    wrong = reversed_piece(e)
    order = np.lexsort(p.T)
    same = np.zeros(len(p), np.int64)
    same[order[1:]] = np.cumsum((np.diff(p[order], axis=0) != 0).any(1))
    if not wrong and same.max() < len(p) - 1:               # some corners coincide: judge them joined as well
        along, side = p[e[:, 1]] - p[e[:, 0]], p[np.r_[t[:, 2], t[:, 0], t[:, 1]]] - p[e[:, 0]]
        side -= along * ((side * along).sum(1) / np.maximum((along ** 2).sum(1), 1e-300))[:, None]
        side /= np.maximum(np.linalg.norm(side, axis=1), 1e-300)[:, None]
        e = same[e]
        use = np.unique(e.min(1) * len(p) + e.max(1), return_inverse=True)[1]
        # Two triangles that run the same way along an edge: on opposite sides of it, one of them is turned.
        # On the same side they are taken as two layers that face the same way, such as a lining pinned to a hem. A turned
        # piece behind a crease sharper than 90 degrees looks the same.
        layers = (np.stack([np.bincount(use, side[:, k]) for k in range(3)], 1) ** 2).sum(1) > 2 + 1e-6
        if ((np.bincount(use) == 2) & (np.abs(np.bincount(use, np.sign(e[:, 1] - e[:, 0]))) == 2) & ~layers).any():
            raise ValueError("Loose pieces that touch are turned both ways. Merge them by distance and make them face "
                             "outward first")
        wrong = reversed_piece(e)
    if wrong:
        raise ValueError("A piece of the skin faces into the body. Reverse that piece, or pass the whole trunk "
                         "if this is only a patch of a hollow")


def taut(support, center_y, bottom, top, cell, hoop=2., give=.1, bands=(), steps=500):
    """Radius of a cloth tube pulled tight around the vertical axis (0, center_y).
    support: skin points the cloth may rest on, WITHOUT arms and hands, or the hem flares out to them.
    cell: finest grid size, about the edge length of the garment mesh.
    hoop: pull around the body compared with the pull up and down. give: how far it sinks into hollows, 0 to 1.
    bands: (low, high) heights of elastic edges, where the cloth sits on the skin.
    Returns radius(points): the distance from the axis at the angle and height of each point."""
    q = np.asarray(support, float)
    q = q[(q[:, 2] >= bottom) & (q[:, 2] <= top)]
    if len(q) < 100 or top - bottom < 8 * cell:
        raise ValueError("Too few support points, or a tube shorter than 8 cells")
    if not 0 <= give <= 1:
        raise ValueError("give is a share from 0 to 1")
    a, r = np.arctan2(q[:, 0], -(q[:, 1] - center_y)), np.hypot(q[:, 0], q[:, 1] - center_y)
    for low, high in bands:
        if not bottom <= low < high <= top or high - low < cell:
            raise ValueError("A band needs low < high, inside bottom and top, and at least one cell high")
    small, R = .2 * float(np.median(r)), None
    turns = max(48, int(2 * np.pi * np.median(r) / (8 * cell) / 4) * 4)
    for level in range(4):                      # coarse to fine, so a wide gap settles quickly
        nt, dz = turns * 2 ** level, cell * 2 ** (3 - level)
        nz = max(3, int(round((top - bottom) / dz)) + 1)
        dz = (top - bottom) / (nz - 1)
        i = np.round((a + np.pi) / (2 * np.pi) * nt).astype(int) % nt
        k = np.clip(np.round((q[:, 2] - bottom) / dz).astype(int), 0, nz - 1)
        skin = np.zeros((nt, nz))
        np.maximum.at(skin, (i, k), r)
        if R is None:
            R = np.maximum(skin, small)
        else:
            at = np.meshgrid(np.arange(nt) / 2, np.arange(nz) * (R.shape[1] - 1) / (nz - 1), indexing="ij")
            R = np.maximum(skin, map_coordinates(np.vstack([R, R[:1]]), at, order=1, mode="nearest"))
        pinned = np.zeros(nz, bool)
        for low, high in bands:
            z = bottom + np.arange(nz) * dz
            pinned |= (z >= low) & (z <= high)
        pinned = pinned[None] & (skin > 0)
        turn = 2 * np.pi / nt
        for _ in range(steps):
            p, n = np.roll(R, 1, 0), np.roll(R, -1, 0)
            chord = 2 * np.cos(turn) * p * n / (p + n)      # a straight line between the two neighbours
            up, down = np.c_[R[:, 1:], R[:, -1:]], np.c_[R[:, :1], R[:, :-1]]
            wa, wz = hoop / (R * turn) ** 2, 1 / dz ** 2
            R = np.where(pinned, skin, np.maximum(skin, (wa * chord + wz * (up + down) / 2) / (wa + wz)))
    mode = ("wrap", "nearest")
    base = gaussian_filter(np.where(skin > 0, skin, R), 2, mode=mode)
    cloth = gaussian_filter(R - gaussian_filter(give * np.maximum(R - base, 0), 8, mode=mode), 8, mode=mode)
    soft = 6 * cell                             # cloth leaves the body on a curve, not on a crease
    h = np.clip(.5 + .5 * (cloth - base) / soft, 0, 1)
    out = base + (cloth - base) * h + soft * h * (1 - h) * .5
    w = gaussian_filter(np.broadcast_to(pinned.any(0), out.shape).astype(float), (0, 4), mode=mode)
    out = np.vstack([out * (1 - w) + base * w] * 2)[:nt + 1]

    def radius(points):
        s = np.asarray(points, float)
        i = (np.arctan2(s[:, 0], -(s[:, 1] - center_y)) + np.pi) / (2 * np.pi) * nt
        return map_coordinates(out, [i, np.clip((s[:, 2] - bottom) / dz, 0, nz - 1)], order=1, mode="nearest")
    return radius


def pull_out(points, center_y, radius, gap):
    """Move garment points outward along the horizontal ray until they lie gap outside the taut tube. Never inward."""
    q = np.array(points, float)
    d = q[:, :2] - [0, center_y]
    r = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)
    q[:, :2] += d / r[:, None] * np.maximum(radius(q) + gap - r, 0)[:, None]
    return q


def clearance(garment, skin, skin_tri, reach):
    """Signed distance of every garment point from the skin, along the skin normal; negative is inside the body.
    Points farther than reach from any skin vertex are not judged (nan). A point deep inside the body can be one of
    them, so count the nan values and look at them. The skin triangles must face outward; this is checked."""
    check_facing(skin, skin_tri)
    s = np.asarray(skin, float)
    n = normals(s, skin_tri)
    used = np.zeros(len(s), bool)
    used[np.unique(skin_tri)] = True
    s, n = s[used], n[used]
    d, i = cKDTree(s).query(np.asarray(garment, float))
    h = ((np.asarray(garment, float) - s[i]) * n[i]).sum(1)
    h[d > reach] = np.nan
    return h


def lift(garment, skin, skin_tri, gap, rounds=2):
    """Move garment points that are closer than gap outward along the skin normal. Run it again after every smoothing.
    The skin triangles must face outward; this is checked."""
    check_facing(skin, skin_tri)
    q, s = np.array(garment, float), np.asarray(skin, float)
    n = normals(s, skin_tri)
    used = np.unique(skin_tri)
    tree = cKDTree(s[used])
    for _ in range(rounds):
        d, i = tree.query(q, 3)
        w = 1 / (d + 1e-6)
        w /= w.sum(1)[:, None]
        c = (s[used][i] * w[..., None]).sum(1)
        m = (n[used][i] * w[..., None]).sum(1)
        m /= np.maximum(np.linalg.norm(m, axis=1), 1e-12)[:, None]
        q += m * np.maximum(gap - ((q - c) * m).sum(1), 0)[:, None]
    return q


def smooth_border(ring, width):
    """Smooth a closed border (points in order) by arc length, so tiny triangles do not leave teeth.
    Corners tighter than width are rounded. Rings shorter than 6 widths come back unchanged."""
    p = np.asarray(ring, float)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.roll(p, -1, 0) - p, axis=1))]
    if t[-1] < 6 * width:
        return p.copy()
    n = max(len(p), int(t[-1] / width * 5))
    u = np.arange(n) * t[-1] / n
    q = np.stack([np.interp(u, t, np.r_[p[:, k], p[:1, k]]) for k in range(3)], 1)
    q = gaussian_filter1d(q, width * n / t[-1], axis=0, mode="wrap")
    return np.stack([np.interp(t[:-1], np.r_[u, t[-1]], np.r_[q[:, k], q[:1, k]]) for k in range(3)], 1)
