# -*- coding: utf-8 -*-
"""Drive real sculpt brush strokes through MCP, measure and roll back (Blender 5.x, runs inside Blender).

  import sculpt_strokes as ss
  o = ss.prepare("Head_Sculpt")                   # enter Sculpt mode, turn on X symmetry on the mesh
  ss.view((0, -1, 0.05), center=(0, -0.05, -0.02), distance=0.3)
  snap = ss.snapshot(o)                           # take vertex coordinates BEFORE a strong stroke
  count, direction = ss.stroke("Smooth", ss.path(o, ss.line((-0.04, 0.0), (-0.04, -0.05), 12)), r=0.008, strength=0.5)
  ss.section(o, x=0.0, zs=[-0.056, -0.060, -0.065])   # face depth (mm, Y axis) along a vertical line
  ss.restore(o, snap)                             # roll back to the snapshot if it went wrong

Stroke points are world coordinates (metres). The function projects them to the screen from the current
view, so the area to sculpt must be inside the viewport (set it with `view`, which updates the view
matrix at once). Every function that switches mode (Object/Sculpt) restores the previous mode in finally.
`path` switches Sculpt -> Object -> Sculpt on every call (a ~600,000-face mesh is rebuilt each time):
compute ALL paths first, then draw the strokes. For a brush without a direction option, invert=True has
no effect.
"""
import math
import sys
from contextlib import contextmanager

sys.dont_write_bytecode = True
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import bpy
from bpy_extras import view3d_utils
from mathutils import Vector

BRUSH_LIBRARY = "brushes/essentials_brushes-mesh_sculpt.blend/Brush/"


def _ctx():
    if bpy.app.background:
        raise RuntimeError("Sculpt brushes require an interactive Blender 3D View. Save and reopen in a separate window.")
    w = bpy.context.window_manager.windows[0]
    area = next(a for a in w.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    return w, area, region, area.spaces.active.region_3d


def _set_mode(mode):
    w, area, region, _ = _ctx()
    if bpy.context.mode != mode:
        with bpy.context.temp_override(window=w, area=area, region=region):
            bpy.ops.object.mode_set(mode=mode)


@contextmanager
def _in_object_mode():
    """Switch to Object mode for a while (mesh and BVH update), then back to Sculpt mode if it was on."""
    was_sculpt = bpy.context.mode == 'SCULPT'
    if was_sculpt:
        _set_mode('OBJECT')
    try:
        yield
    finally:
        if was_sculpt:
            _set_mode('SCULPT')


def prepare(name):
    w, area, region, _ = _ctx()
    o = bpy.data.objects[name]
    with bpy.context.temp_override(window=w, area=area, region=region):
        if bpy.context.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        for s in bpy.context.selected_objects:
            s.select_set(False)
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.mode_set(mode='SCULPT')
    o.data.use_mirror_x = True     # Blender 5.x: sculpt symmetry lives on the mesh
    return o


def view(direction, center=(0, -0.05, -0.02), distance=0.35, lens=85):
    """Point the viewport from `direction` at `center`, `distance` metres away; updates the view matrix at once."""
    w, area, region, rv3d = _ctx()
    d = Vector(direction).normalized()
    rv3d.view_location = Vector(center)
    rv3d.view_rotation = (-d).to_track_quat('-Z', 'Y')
    rv3d.view_distance = distance
    rv3d.view_perspective = 'PERSP'
    area.spaces.active.lens = lens
    rv3d.update()
    bpy.context.view_layer.update()


def pick_brush(name):
    w, area, region, _ = _ctx()
    with bpy.context.temp_override(window=w, area=area, region=region):
        bpy.ops.brush.asset_activate(asset_library_type='ESSENTIALS', asset_library_identifier="",
                                     relative_asset_identifier=BRUSH_LIBRARY + name)
    return bpy.context.tool_settings.sculpt.brush


def stroke(brush, points, r=0.006, strength=0.5, invert=False, spacing=None):
    """One brush stroke through 3D points. r = radius (metres). Returns (points drawn, brush direction set, or
    None). Brush names from the Essentials library: Smooth, Draw, Clay Strips, Inflate/Deflate,
    Pinch/Magnify, Crease Sharp, Crease Polish, Grab... A brush without a direction option (for example
    Pinch) returns direction None: `invert=True` then has no effect — check with section."""
    w, area, region, rv3d = _ctx()
    b = pick_brush(brush)
    b.strength = strength
    b.use_locked_size = 'SCENE'
    if hasattr(b, "unprojected_size"):      # Blender 5.x: diameter
        b.unprojected_size = 2 * r
    else:
        b.unprojected_radius = r
    direction = None
    for wanted in (('SUBTRACT', 'DEFLATE', 'ENHANCE_DETAILS') if invert else ('ADD', 'INFLATE', 'SMOOTH')):
        try:
            b.direction = wanted
            direction = wanted
            break
        except TypeError:
            continue
    if spacing is not None:
        b.spacing = spacing
    elements = []
    for i, p in enumerate(points):
        m = view3d_utils.location_3d_to_region_2d(region, rv3d, Vector(p))
        if m is None:
            continue
        elements.append({"name": "", "location": tuple(p), "mouse": (m.x, m.y), "mouse_event": (m.x, m.y),
                         "pressure": 1.0, "size": 50.0, "time": float(i), "is_start": len(elements) == 0,
                         "x_tilt": 0.0, "y_tilt": 0.0})
    if not elements:
        return 0, direction
    with bpy.context.temp_override(window=w, area=area, region=region):
        bpy.ops.sculpt.brush_stroke(stroke=elements, mode='NORMAL')
    return len(elements), direction


def segment(a, b, n=12):
    return [tuple(a[k] + (b[k] - a[k]) * i / (n - 1) for k in range(3)) for i in range(n)]


def line(a, b, n=12):
    """Straight segment in the (x, z) plane."""
    return [(a[0] + (b[0] - a[0]) * i / (n - 1), a[1] + (b[1] - a[1]) * i / (n - 1)) for i in range(n)]


def arc(cx, cz, rx, rz, a0, a1, n=16):
    """Elliptic arc in the (x, z) plane, angle a0 -> a1 (degrees)."""
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1))),
             cz + rz * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]


def ray(o, origin, direction):
    mw = o.matrix_world
    inv = mw.inverted()
    ok, loc, nor, idx = o.ray_cast(inv @ Vector(origin), (inv.to_3x3() @ Vector(direction)).normalized())
    return tuple(mw @ loc) if ok else None


def on_surface(o, x, z, y0=-0.2):
    """First point on the front surface (a ray from y0 along +Y). Call in Object mode for the newest mesh."""
    return ray(o, (x, y0, z), (0, 1, 0))


def path(o, xz, y0=-0.2):
    """List of (x, z) points -> points on the surface; switches to Object mode while casting rays (fresh
    BVH), drops points that miss."""
    out = []
    with _in_object_mode():
        for x, z in xz:
            p = on_surface(o, x, z, y0)
            if p is not None:
                out.append(p)
    return out


def section(o, x, zs, y0=-0.2):
    """Face depth (mm, Y axis) at heights z along the vertical line x."""
    res = {}
    with _in_object_mode():
        for z in zs:
            p = on_surface(o, x, z, y0)
            res[round(z * 1000, 2)] = round(p[1] * 1000, 2) if p else None
    return res


def snapshot(o, file_path=None):
    """Snapshot of vertex coordinates (numpy). Pass a .npy file_path to save it to disk."""
    import numpy as np
    with _in_object_mode():
        a = np.empty(len(o.data.vertices) * 3, dtype=np.float32)
        o.data.vertices.foreach_get("co", a)
        if file_path:
            np.save(file_path, a)
    return a


def restore(o, snap):
    """Set vertex coordinates back from a snapshot (same vertex count). `snap` is an array or a .npy path."""
    import numpy as np
    if isinstance(snap, str):
        snap = np.load(snap)
    with _in_object_mode():
        if len(snap) != len(o.data.vertices) * 3:
            raise ValueError("the snapshot does not have the same vertex count as the current mesh")
        o.data.vertices.foreach_set("co", snap)
        o.data.update()
    return True
