"""Join turntable stills into a smooth looping MP4. Run it with a Python outside Blender that
has numpy and opencv-python; ffmpeg must be installed.

python turntable_video.py <folder with turn_000_of_120.png ...> <new out.mp4> [per_gap] [fps]"""
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import os
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np


def load(path):
    image = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)  # non-ASCII paths too
    if image is None:
        raise ValueError(f"Cannot read {path}")
    return image


def motion(a, b):
    """Dense movement in pixels from image a to image b."""
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    dis.setFinestScale(1)
    dis.setPatchSize(12)
    dis.setPatchStride(4)
    dis.setVariationalRefinementIterations(8)
    return dis.calc(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), None)


def _pull(image, offset, how=cv2.INTER_LINEAR):
    h, w = offset.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return cv2.remap(image, x+offset[..., 0], y+offset[..., 1], how, borderMode=cv2.BORDER_REPLICATE)


def between(a, b, times):
    """Images at the given times, 0 is a and 1 is b. Each end is moved along its own motion
    and weighted by how well the forward and backward motion agree at that pixel."""
    ab, ba = motion(a, b), motion(b, a)
    out = []
    for t in times:
        to_a = -t*_pull(ab, -t*ab)
        to_b = -(1-t)*_pull(ba, -(1-t)*ba)
        fa, fb = _pull(ab, to_a), _pull(ba, to_b)
        miss_a = np.linalg.norm(fa+_pull(ba, to_a+fa), axis=2)
        miss_b = np.linalg.norm(fb+_pull(ab, to_b+fb), axis=2)
        wa, wb = (1-t)*np.exp(-miss_a/2)+1e-4, t*np.exp(-miss_b/2)+1e-4
        mix = cv2.GaussianBlur(wa/(wa+wb), (0, 0), 1.2)[..., None]
        image = _pull(a, to_a, cv2.INTER_CUBIC)*mix+_pull(b, to_b, cv2.INTER_CUBIC)*(1-mix)
        out.append(np.clip(np.rint(image), 0, 255).astype(np.uint8))
    return out


def stills(folder):
    """The images of one complete turn, in order."""
    found = [(re.fullmatch(r'turn_(\d+)_of_(\d+)\.png', name), name) for name in os.listdir(folder)]
    found = sorted((int(m[2]), int(m[1]), name) for m, name in found if m)
    counts = {total for total, _, _ in found}
    if len(counts) > 1:
        raise ValueError("The folder holds stills of two different turns. Use one folder for each")
    if not found or found[0][0] < 8 or [i for _, i, _ in found] != list(range(found[0][0])):
        raise ValueError("Expected every still of one turn of at least 8, as turntable.py writes them")
    return [os.path.join(folder, name) for _, _, name in found]


def build(folder, out, per_gap=5, fps=60, ffmpeg='ffmpeg', workers=4, overwrite=False):
    """One seamless turn. per_gap images are made between two neighbouring stills.
    An existing out file is kept unless overwrite, and replaced only by a complete video."""
    out = os.path.abspath(out)
    if not out.lower().endswith('.mp4'):
        raise ValueError("The output name must end in .mp4")
    if os.path.exists(out) and not overwrite:
        raise ValueError(f"{out} exists. Choose another name or pass overwrite=True")
    if not os.path.isdir(os.path.dirname(out)):
        raise ValueError(f"No folder {os.path.dirname(out)}")
    if shutil.which(ffmpeg) is None:
        raise ValueError("ffmpeg was not found. Install it or pass its full path")
    files = stills(folder)
    h, w = load(files[0]).shape[:2]
    if h % 2 or w % 2 or per_gap < 0 or workers < 1:
        raise ValueError("Use an even width and height, per_gap of 0 or more and at least one worker")

    def gap(i):
        a, b = load(files[i]), load(files[(i+1) % len(files)])
        if a.shape[:2] != (h, w) or b.shape[:2] != (h, w):
            raise ValueError("The stills differ in size")
        return [a]+(between(a, b, [k/(per_gap+1) for k in range(1, per_gap+1)]) if per_gap else [])
    part = out+'.part.mp4'
    command = [ffmpeg, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24',
               '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
               '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
               '-c:v', 'libx264', '-crf', '17', '-colorspace', 'bt709', '-color_primaries', 'bt709',
               '-color_trc', 'bt709', '-movflags', '+faststart', part]
    pipe = subprocess.Popen(command, stdin=subprocess.PIPE)
    first = last = None
    step, count, done = [], 0, False
    cv2.setNumThreads(1)
    try:
        with ThreadPoolExecutor(workers) as pool:
            for i in range(0, len(files), 2*workers):  # small batches keep memory low
                for images in pool.map(gap, range(i, min(len(files), i+2*workers))):
                    for image in images:
                        pipe.stdin.write(image.tobytes())
                        small = cv2.resize(image, (w//4, h//4), interpolation=cv2.INTER_AREA).astype(np.float32)
                        if first is None:
                            first = small
                        else:
                            step.append(float(np.abs(small-last).mean()))
                        last = small
                        count += 1
        pipe.stdin.close()
        done = pipe.wait() == 0
    except OSError as error:
        raise RuntimeError("ffmpeg stopped early. Its message is above") from error
    finally:
        if not done:
            pipe.kill()
            pipe.wait()
            if os.path.exists(part):
                os.remove(part)
    if not done:
        raise RuntimeError("ffmpeg failed. Its message is above")
    try:
        os.replace(part, out)
    except OSError as error:
        raise RuntimeError(f"{out} is open in another program. The new video is kept as {part}") from error
    step.append(float(np.abs(first-last).mean()))
    middle = float(np.median(step))
    return dict(images=count, seconds=count/fps, change_median=middle, change_largest=max(step),
                change_at_loop=step[-1], frozen=sum(s <= .3*middle for s in step))


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    print(build(sys.argv[1], sys.argv[2], *map(int, sys.argv[3:5])))
