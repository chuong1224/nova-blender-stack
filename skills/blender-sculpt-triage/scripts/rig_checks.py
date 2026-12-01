# -*- coding: utf-8 -*-
"""Number checks for a rigged character (runs inside Blender, through MCP or `blender -b`).
Generator route, steps 5-7: joints inside the mesh, IK pole angle, foot sliding, loop seam,
mesh under the floor. Every function returns numbers. None edits the scene except
`pick_pole_angle(..., apply=True)`, which leaves the chosen pole angle set; every function that
changes frames puts the scene back on the frame it started from.

  import rig_checks as rc
  rc.joints_inside("Character_LOD", joints)              # joints = {name: (x, y, z)} -> names OUTSIDE
  rc.pick_pole_angle("Character_Rig", ["mixamorig:LeftLeg", "mixamorig:RightLeg"],
                     ["mixamorig:LeftUpLeg", "mixamorig:RightUpLeg"], test_frame=13)
  rc.foot_slide("Character_Rig", ["mixamorig:LeftFoot", "mixamorig:LeftToeBase"], range(1, 26), tail=[False, True])
  rc.loop_seam("Character_LOD", 1, 25)                    # mm between the first and the last frame
  rc.lowest_point("Character_LOD", (1, 7, 13, 19, 25))   # lowest vertex z per frame, mm

Forward is -Y (the character faces -Y, Z up), as in the rest of this skill.
"""
import json
import math
import sys

sys.dont_write_bytecode = True
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import bpy

_RAY_DIRS = ((0.5773, 0.5880, 0.5667), (-0.7071, 0.3124, 0.6345), (0.2127, -0.8571, 0.4693))


def _obj(o):
    return bpy.data.objects[o] if isinstance(o, str) else o


def _crossings(p, d, tree):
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


def joints_inside(mesh, joints, print_json=True):
    """Ray-parity test (3 directions, majority) of every joint against the evaluated mesh in world
    space. Returns the names of joints OUTSIDE the mesh. The evaluated (deformed) mesh is used:
    call it in the rest pose (armature pose_position = 'REST', or before parenting).
    A wrist placed from a proportion table can fall in the gap between a forearm and a detached
    hand: place it from the mesh instead."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    m = _obj(mesh)
    dg = bpy.context.evaluated_depsgraph_get()
    tree = BVHTree.FromObject(m, dg)
    inv = m.matrix_world.inverted()
    out = []
    for name, p in joints.items():
        q = inv @ Vector(p)                      # FromObject builds the tree in object space
        if sum(_crossings(q, d, tree) % 2 for d in _RAY_DIRS) < 2:
            out.append(name)
    if print_json:
        print(json.dumps(dict(checked=len(joints), outside=out)))
    return out


def _world(rig, bone, tail=False):
    pb = rig.pose.bones[bone]
    return rig.matrix_world @ (pb.tail if tail else pb.head)


def pick_pole_angle(rig, ik_bones, thigh_bones, test_frame, angles=(-90, 0, 90, 180), apply=True, print_json=True):
    """Try each pole angle on the IK constraints of `ik_bones`; for each, measure the largest twist
    of `thigh_bones` (a name or a list, e.g. both thighs) at the rest frame (frame_start;
    0 = no twist) and how far the knee (head of ik_bones[0]) moves forward (-Y) at test_frame.
    Picks the angle with no twist whose knee goes forward. With apply=True and a pick, that angle
    is set on every IK constraint; otherwise every angle is put back as it was.
    Hand-set FK rotations on the IK chain steer the solver: remove them first, or the knee can
    bend backwards whatever the angle."""
    rig = _obj(rig)
    sc = bpy.context.scene
    start_frame = sc.frame_current
    thighs = [thigh_bones] if isinstance(thigh_bones, str) else list(thigh_bones)
    iks = [c for b in ik_bones for c in rig.pose.bones[b].constraints if c.type == 'IK']
    saved = [c.pole_angle for c in iks]
    rest = {t: rig.data.bones[t].matrix_local.to_3x3().col[0].copy() for t in thighs}
    knee0 = rig.matrix_world @ rig.data.bones[ik_bones[0]].head_local
    table = []
    try:
        for deg in angles:
            for c in iks:
                c.pole_angle = math.radians(deg)
            sc.frame_set(sc.frame_start)
            bpy.context.view_layer.update()
            twist = max((rig.pose.bones[t].matrix.to_3x3().col[0] - rest[t]).length for t in thighs)
            sc.frame_set(test_frame)
            bpy.context.view_layer.update()
            fwd = -(_world(rig, ik_bones[0]).y - knee0.y)
            table.append(dict(angle_deg=deg, rest_twist=round(twist, 3), knee_forward_mm=round(fwd * 1000, 1)))
    finally:
        for c, a in zip(iks, saved):
            c.pole_angle = a
    ok = [r for r in table if r["rest_twist"] < 0.01 and r["knee_forward_mm"] > 0]
    best = max(ok, key=lambda r: r["knee_forward_mm"]) if ok else None
    if apply and best:
        for c in iks:
            c.pole_angle = math.radians(best["angle_deg"])
    sc.frame_set(start_frame)
    res = dict(table=table, chosen=best)
    if print_json:
        print(json.dumps(res))
    return res


def foot_slide(rig, bones, frames, tail=None, print_json=True):
    """For each bone (head, or tail where tail[i] is True): largest move in the ground plane (XY)
    and in height (Z) from its position on the first frame given, in mm. A planted foot reads ~0.
    For a walk cycle, pass only the frames where that foot should stand on the ground."""
    rig = _obj(rig)
    start_frame = bpy.context.scene.frame_current
    tail = tail or [False] * len(bones)
    frames = list(frames)
    track = {b: [] for b in bones}
    for f in frames:
        bpy.context.scene.frame_set(f)
        for b, t in zip(bones, tail):
            track[b].append(_world(rig, b, t).copy())
    bpy.context.scene.frame_set(start_frame)
    res = {}
    for b, pts in track.items():
        res[b] = dict(max_xy_mm=round(max((p - pts[0]).to_2d().length for p in pts) * 1000, 2),
                      max_z_mm=round(max(abs(p.z - pts[0].z) for p in pts) * 1000, 2))
    if print_json:
        print(json.dumps(res))
    return res


def _coords(m, f):
    bpy.context.scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    e = m.evaluated_get(dg)
    me = e.to_mesh()
    c = [m.matrix_world @ v.co for v in me.vertices]
    e.to_mesh_clear()
    return c


def loop_seam(mesh, first, last):
    """Largest vertex distance (mm) between two frames of a loop; 0 = the loop closes."""
    m = _obj(mesh)
    f0 = bpy.context.scene.frame_current
    a, b = _coords(m, first), _coords(m, last)
    bpy.context.scene.frame_set(f0)
    return round(max((a[i] - b[i]).length for i in range(len(a))) * 1000, 3)


def lowest_point(mesh, frames):
    """Lowest vertex height (mm) on each frame; negative = the mesh goes under the floor."""
    m = _obj(mesh)
    f0 = bpy.context.scene.frame_current
    res = {f: round(min(p.z for p in _coords(m, f)) * 1000, 1) for f in frames}
    bpy.context.scene.frame_set(f0)
    return res
