# Showing the result as a full turn

Stills hide faults. Before asking the user to approve a head, render a rough turn of 12 views and inspect the back, the ears, the collar and the hair. In the project this showed an open seam at the back of the collar that no earlier image had shown.

## Render

`turntable.render_turn(folder, frames=120, also=[backdrop])` turns the camera, the lights and the objects in `also` around the vertical axis through `center` (the world origin by default) and puts everything back afterwards. The subject stays still, so dense hair is not rebuilt for each frame. Frame 0 is the current camera view. Existing files are kept, so a stopped run can continue. For the same reason use a new folder for every version and for the rough turn, or old images end up in the new turn.

- Render two test frames first with `start` and `stop`, and tell the user the expected time.
- Use an even width and height; a video needs them.
- Try one Blender process before two. On an 8 GB card with dense hair, two at once took about 14 s per frame in total and one took about 6.5 s.
- Clear parents, constraints and animation from the camera and the lights, or use copies. The script refuses them.

## Make it smooth

60 stills per turn look choppy: over a 14 s turn that is about 4 images per second. Render 120 stills, 3 degrees apart, and make the images in between from the motion of the two neighbours:

```
python turntable_video.py <folder> turn.mp4 5 60
```

This gives 720 images, 12 s at 60 images per second, and the end meets the start. It needs a Python outside Blender with `numpy` and `opencv-python`, and `ffmpeg`. It never replaces an existing video unless you pass `overwrite=True` to `build`. The report lists the change per image, the change at the loop and the number of frozen images. Look at several made images where hair crosses the background; with 6 degrees between stills the edges tore there, with 3 degrees they did not.

Say plainly that this is a turn of finished pictures: it cannot be viewed from above or below, and it is not the 3D file.
