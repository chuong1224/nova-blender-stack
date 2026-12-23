"""Render one full turn of a subject in Blender. The subject stays still; the camera, and the
lights and backdrop you name, move around it, so heavy hair is not rebuilt for every frame."""
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import math
import os
import time

import bpy
from mathutils import Matrix, Vector

POSE = 'location', 'rotation_euler', 'rotation_quaternion', 'rotation_axis_angle', 'scale'
FORMAT = 'media_type', 'file_format', 'color_mode', 'color_depth'  # restored in this order


def _check(obj):
    if obj.constraints or obj.animation_data or obj.parent:
        raise ValueError(f"{obj.name} is parented, constrained or animated. Use a free copy")
    if min(abs(s) for s in obj.scale) < 1e-6:
        raise ValueError(f"{obj.name} has a zero scale, so its rotation cannot be kept")
    if any(obj.delta_location) or any(obj.delta_rotation_euler) or any(s != 1 for s in obj.delta_scale):
        raise ValueError(f"{obj.name} has delta transforms. Apply them first")


def render_turn(folder, frames=120, start=0, stop=None, center=(0, 0, 0), follow_lights=True,
                also=(), overwrite=False):
    """Write turn_000_of_120.png and so on into folder. Frame 0 is the current camera view.
    center: a point on the vertical axis of the turn, in world units.
    also: objects such as a backdrop that must keep facing the camera.
    Existing images are kept unless overwrite, so a stopped run can continue.
    Use a new folder for every version of the subject."""
    scene, camera = bpy.context.scene, bpy.context.scene.camera
    if camera is None:
        raise ValueError("The scene has no camera")
    stop = frames if stop is None else stop
    if frames < 8 or not 0 <= start < stop <= frames:
        raise ValueError("Use at least 8 frames and a range inside the turn")
    render, image = scene.render, scene.render.image_settings
    if render.use_border:
        raise ValueError("Turn off the render region first")
    size = [int(n*render.resolution_percentage/100) for n in (render.resolution_x, render.resolution_y)]
    if size[0] % 2 or size[1] % 2:
        raise ValueError(f"The image is {size[0]} x {size[1]}. A video needs an even width and height")
    movers = [camera] + [o for o in also if o != camera]
    if follow_lights:
        movers += [o for o in scene.objects if o.type == 'LIGHT' and o not in movers]
    for obj in movers:
        _check(obj)
    folder = os.path.abspath(bpy.path.abspath(folder))  # Blender and Python read "x" and "//x" differently
    os.makedirs(folder, exist_ok=True)
    # matrix_world can be out of date for new or hidden objects; matrix_basis never is.
    home = [(o, o.matrix_basis.copy(), {k: tuple(getattr(o, k)) for k in POSE}) for o in movers]
    keep = render.filepath, render.use_persistent_data
    style = [(k, getattr(image, k)) for k in FORMAT if hasattr(image, k)]
    there, back = Matrix.Translation(Vector(center)), Matrix.Translation(-Vector(center))
    seconds, skipped = [], 0
    try:
        render.use_persistent_data = True
        if hasattr(image, 'media_type'):
            image.media_type = 'IMAGE'
        image.file_format = 'PNG'
        image.color_mode, image.color_depth = 'RGB', '8'
        for i in range(start, stop):
            path = os.path.join(folder, f"turn_{i:03d}_of_{frames:03d}.png")
            if os.path.exists(path) and not overwrite:
                skipped += 1
                continue
            spin = there @ Matrix.Rotation(2*math.pi*i/frames, 4, 'Z') @ back
            for obj, matrix, _ in home:
                obj.matrix_basis = spin @ matrix
            render.filepath = path
            began = time.time()
            bpy.ops.render.render(write_still=True)
            seconds.append(round(time.time()-began, 2))
            print("turn", i, seconds[-1], "s", flush=True)
    finally:
        for obj, _, pose in home:
            for key, value in pose.items():
                setattr(obj, key, value)
        render.filepath, render.use_persistent_data = keep
        for key, value in style:
            setattr(image, key, value)
        bpy.context.view_layer.update()
    return dict(folder=folder, rendered=len(seconds), skipped=skipped, seconds=seconds)
