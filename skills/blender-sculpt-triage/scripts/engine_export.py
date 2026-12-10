# -*- coding: utf-8 -*-
"""Export a rigged, animated character to FBX for Unreal with the data in centimetres
(runs inside Blender, through MCP or `blender -b`).

Why: Blender works in metres. With the usual FBX options the file keeps metre-sized bones and puts
the x100 into a scale: Unreal MCP's import tool (the older FBX importer) then makes the skeleton 100
times too small, and the default editor importer (Interchange) leaves a scale of 100 on the root
bone. Converting the data itself to centimetres before export gave, in Unreal 5.8 through both
importers: mesh 180 cm for a 1.80 m figure, root bone scale 1, pelvis 92 cm above the root,
animation keys moved by the same centimetres as in Blender, first key = Blender's first frame.

  import engine_export as ee
  ee.export_character_fbx("Armature", r"...\\SK_Hero.fbx")

What it does, then undoes: scene unit scale -> 0.01; armature object scale x100, applied to the
armature and its child meshes; a copy of the action with pose-bone location keys x100 is assigned
for the export. Afterwards each change is undone on its own (scale applied back x0.01, unit scale,
original action and slot, selection and active object), the action copy is removed, and the mesh
vertices are compared with their positions before the export. Only what was changed is undone; if
an undo step fails, the remaining steps still run and the first error is raised.

Before changing anything it refuses what it cannot convert safely (see export_character_fbx).

Forward is -Y (the character faces -Y, Z up), as in the rest of this skill.
"""
import os
import sys

sys.dont_write_bytecode = True
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import bpy

CM = 100.0
# Modifiers whose settings do not hold a length, so a x100 scale cannot change their result.
SAFE_MODIFIERS = {"ARMATURE", "SUBSURF", "TRIANGULATE"}
# Bone constraints that hold a length or a distance in scene units. Not a complete guard: drivers
# that read bone locations are not checked.
LENGTH_CONSTRAINTS = {"LIMIT_LOCATION", "LIMIT_DISTANCE", "STRETCH_TO", "FLOOR", "SHRINKWRAP",
                      "SPLINE_IK", "TRANSFORM", "MAINTAIN_VOLUME", "PIVOT", "ACTION"}


def _fcurves(action):
    """All F-curves of an action: Blender 5 keeps them in layers/strips/channel bags."""
    if hasattr(action, "layers") and len(action.layers):
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    out.extend(bag.fcurves)
        return out
    return list(getattr(action, "fcurves", []))


def _is_bone_location(fc):
    return fc.data_path.startswith("pose.bones[") and fc.data_path.endswith("].location")


def _scale_location_keys(action, factor):
    n = 0
    for fc in _fcurves(action):
        if _is_bone_location(fc):
            for k in fc.keyframe_points:
                k.co.y *= factor
                k.handle_left.y *= factor
                k.handle_right.y *= factor
            n += 1
    return n


def _select_only(objs, active):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active


def _apply_scale(objs, active):
    _select_only(objs, active)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


def _world_verts(meshes):
    bpy.context.view_layer.update()
    return {m.name: [tuple(m.matrix_world @ v.co) for v in m.data.vertices] for m in meshes}


def _refusals(arm, meshes):
    """Everything that would stop the conversion or make it wrong, found before any change."""
    out = []
    sc = bpy.context.scene
    if any(abs(s - 1.0) > 1e-6 for s in arm.scale):
        out.append("apply the armature scale first: %s" % (tuple(arm.scale),))
    if abs(sc.unit_settings.scale_length - 1.0) > 1e-9:
        out.append("scene unit scale must be 1.0, found %s" % sc.unit_settings.scale_length)
    if bpy.context.mode != 'OBJECT':
        out.append("switch to Object mode first (now %s)" % bpy.context.mode)
    if arm.data.users > 1:
        out.append("armature data shared with another object")
    shared = [m.name for m in meshes if m.data.users > 1]
    if shared:
        out.append("mesh data shared with other objects: %s" % shared)
    layer_objs = set(bpy.context.view_layer.objects)
    for o in [arm] + meshes:
        if o not in layer_objs or not o.visible_get() or o.hide_select:
            out.append("%s must be visible and selectable in the current view layer" % o.name)
    for m in meshes:
        bad = [md.name for md in m.modifiers if md.type not in SAFE_MODIFIERS]
        if bad:
            out.append("%s: apply or remove these modifiers first (they may hold lengths): %s" % (m.name, bad))
        if m.parent_type != 'OBJECT':
            out.append("%s: parent it to the armature with parent type Object (found %s)" % (m.name, m.parent_type))
    for pb in arm.pose.bones:
        bad = [c.name for c in pb.constraints if c.type in LENGTH_CONSTRAINTS]
        if bad:
            out.append("bone %s: constraints holding lengths: %s" % (pb.name, bad))
    ad = arm.animation_data
    if ad and ad.nla_tracks and len(ad.nla_tracks):
        out.append("NLA tracks are not converted: remove them and keep one active action")
    if ad and ad.action:
        obj_loc = [fc.data_path for fc in _fcurves(ad.action) if fc.data_path in ("location", "delta_location")]
        if obj_loc:
            out.append("object-level location keys are not converted: %s" % obj_loc)
    return out


def export_character_fbx(armature_name, path, forward='-Y', up='Z'):
    """Export the armature and its child meshes to `path`, data in centimetres.

    Raises ValueError, before changing anything, if: the object is not an armature or has no child
    mesh; the armature scale is not (1, 1, 1); the scene unit scale is not 1.0; the scene is not in
    Object mode; armature or mesh data is shared with another object; an object is hidden, not
    selectable or not in the view layer; a child mesh has a modifier other than Armature,
    Subdivision Surface or Triangulate, or a parent type other than Object; a bone has a constraint
    that holds a length (LENGTH_CONSTRAINTS; drivers are not checked); the armature has NLA tracks
    or object-level location keys.
    Returns {"bytes", "meshes", "bones", "location_curves", "restore_max_diff_m", "extra_root_bone"}.
    "restore_max_diff_m" compares mesh vertices only (float round trip: about 6e-8 m).
    "extra_root_bone" is None when the object is named "Armature"; with any other name Unreal adds
    one extra root bone named after the object (measured: "Character_Rig" above "root"), and the
    value is that name: rename the object to "Armature" before export to avoid it.
    """
    arm = bpy.data.objects[armature_name]
    if arm.type != 'ARMATURE':
        raise ValueError("%s is not an armature" % armature_name)
    meshes = [c for c in arm.children if c.type == 'MESH']
    if not meshes:
        raise ValueError("%s has no child mesh" % armature_name)
    problems = _refusals(arm, meshes)
    if problems:
        raise ValueError("; ".join(problems))

    sc = bpy.context.scene
    vl = bpy.context.view_layer
    before = _world_verts(meshes)
    objs = [arm] + meshes
    sel_before = [o for o in vl.objects if o.select_get()]
    active_before = vl.objects.active
    ad = arm.animation_data
    original = ad.action if ad else None
    slot_before = getattr(ad, "action_slot", None) if ad else None
    slot_id = slot_before.identifier if slot_before is not None else None
    copy = None
    done = {"unit": False, "scaled": False, "action": False}
    n_loc = 0
    try:
        sc.unit_settings.scale_length = 1.0 / CM
        done["unit"] = True
        arm.scale = (CM, CM, CM)              # the child meshes inherit it
        _apply_scale(objs, arm)
        done["scaled"] = True
        if original:
            copy = original.copy()
            n_loc = _scale_location_keys(copy, CM)
            ad.action = copy
            done["action"] = True
            if slot_id is not None:
                match = [s for s in copy.slots if s.identifier == slot_id]
                if match:
                    ad.action_slot = match[0]
        _select_only(objs, arm)
        if os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'ARMATURE', 'MESH'},
                                 apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE',
                                 mesh_smooth_type='FACE', axis_forward=forward, axis_up=up,
                                 path_mode='STRIP', add_leaf_bones=False, bake_anim=True,
                                 bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
                                 bake_anim_simplify_factor=0.0)
    finally:
        errors = []

        def undo(step):
            try:
                step()
            except Exception as e:  # keep undoing the other changes
                errors.append(e)

        if done["action"]:
            def _action_back():
                ad.action = original
                if slot_before is not None:
                    ad.action_slot = slot_before
            undo(_action_back)
        if copy is not None:
            undo(lambda: bpy.data.actions.remove(copy))
        if done["scaled"]:
            def _scale_back():
                arm.scale = (1.0 / CM,) * 3
                _apply_scale(objs, arm)
            undo(_scale_back)
        elif any(abs(s - 1.0) > 1e-9 for s in arm.scale):
            def _scale_reset():
                arm.scale = (1.0, 1.0, 1.0)
            undo(_scale_reset)
        if done["unit"]:
            def _unit_back():
                sc.unit_settings.scale_length = 1.0
            undo(_unit_back)

        def _selection_back():
            for o in vl.objects:
                o.select_set(o in sel_before)
            vl.objects.active = active_before
        undo(_selection_back)
        if errors:
            if sys.exc_info()[0] is None:
                raise errors[0]
            print("engine_export: WARNING: the export failed and %d undo step(s) failed too; "
                  "check the scene unit scale, the armature scale and the action: %s" % (len(errors), errors))
    after = _world_verts(meshes)
    diff = max((max(abs(a - b) for a, b in zip(p, q)) for name in before
                for p, q in zip(before[name], after[name])), default=0.0)
    return {"bytes": os.path.getsize(path), "meshes": [m.name for m in meshes],
            "bones": len(arm.data.bones), "location_curves": n_loc, "restore_max_diff_m": diff,
            "extra_root_bone": None if arm.name == "Armature" else arm.name}
