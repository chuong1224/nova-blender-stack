"""Read-only checkpoints for paired stylized head studies in Blender 5.3."""
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

from hashlib import sha256

import numpy as np
import head_trial as ht


def _points(obj):
    if obj.type != 'MESH' or obj.mode != 'OBJECT' or obj.modifiers or obj.data.shape_keys:
        raise ValueError('Use static mesh objects in Object mode without modifiers or shape keys')
    xyz = np.empty(3 * len(obj.data.vertices), dtype=np.float32)
    obj.data.vertices.foreach_get('co', xyz)
    if not xyz.size or not np.isfinite(xyz).all():
        raise ValueError('Missing or non-finite mesh coordinates')
    return xyz.reshape(-1, 3)


def checkpoint(head, base, eyes, profile):
    """Capture values independent of Blender object lifetime. Use an explicit profile."""
    if head.data == base.data:
        raise ValueError('Keep a separate, unchanged reference mesh')
    if profile not in ht.profiles():
        raise ValueError('Specify a registered profile explicitly')
    tag = base.get('nova_head_profile', profile)
    if tag != profile:
        raise ValueError('Base calibration mismatch')
    xyz = _points(head) * 1000
    original = _points(base)
    jaw = xyz[(xyz[:, 1] < -50) & (xyz[:, 2] < -78)]
    if not len(jaw):
        raise ValueError('Chin region missing in the original local frame')
    probes = ht.sample(head, profile)
    ht.lip_delta(probes, probes)  # Reject missing hits before the next stroke.
    return dict(base_digest=sha256(original.tobytes()).hexdigest(),
                chin_z_mm=float(jaw[:, 2].min()), vertices=len(xyz),
                eye_error_mm=ht.check_eyes(head, eyes, profile), probes=probes)


def compare(before, after):
    """Measure both endpoints against the same baseline. Positive chin rise is upward."""
    if before['base_digest'] != after['base_digest']:
        raise ValueError('Base coordinates or vertex order changed')
    a, b = before['probes'], after['probes']
    lips = ht.lip_delta(a, b)
    if any(a[i]['samples'] != b[i]['samples'] for i in (-1, 1)):
        raise ValueError('Eye grids differ')
    return dict(chin_rise_mm=after['chin_z_mm'] - before['chin_z_mm'],
                lip_depth=lips,
                failed_eye_probes={i: (len(a[i]['failures']), len(b[i]['failures']))
                                   for i in (-1, 1)})


def setup(scene):
    """Fingerprint selected render controls. Use after a view layer update."""
    cam = scene.camera
    if cam is None:
        raise ValueError('An active camera is required')
    def freeze(v):
        if isinstance(v, (float, int, str, bool)):
            return v
        return tuple(freeze(x) for x in v)

    controls = {}
    def take(label, obj, fields):
        for field in fields.split():
            if hasattr(obj, field):
                controls[label + '.' + field] = freeze(getattr(obj, field))

    take('camera', cam, 'matrix_world')
    take('camera', cam.data, 'type lens ortho_scale shift_x shift_y sensor_fit sensor_width sensor_height')
    take('render', scene.render, 'engine resolution_x resolution_y resolution_percentage pixel_aspect_x pixel_aspect_y film_transparent')
    take('view', scene.view_settings, 'view_transform look exposure gamma')
    if scene.world:
        take('world', scene.world, 'use_nodes color')
    for obj in scene.objects:
        if obj.type == 'LIGHT':
            key = 'lamp/' + obj.name
            take(key, obj, 'matrix_world hide_render visible_glossy visible_diffuse')
            take(key, obj.data, 'type color energy shape size size_y angle spot_size spot_blend use_nodes')
    return controls


def changed_controls(before, after):
    """Return all changed, removed and added control names."""
    return sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))


def feature_checkpoint(head, base, eyes, profile):
    """Extend a paired checkpoint with local nose sections and exposed globe spans."""
    report = checkpoint(head, base, eyes, profile)
    globe_y = ht._eyes(profile)[-1]

    def depth(x, z):
        hit, point, _, _ = head.ray_cast((x / 1000, -.2, z / 1000), (0, 1, 0))
        if not hit or not np.isfinite(point.y):
            raise ValueError(f'Missing facial section at X={x}, Z={z}')
        return -1000 * point.y

    report['nose'] = {z: tuple(depth(x, z) for x in (-10, 0, 10))
                      for z in (-34, -37, -40)}
    spans = {}
    for sign in (-1, 1):
        for offset in (-6, 0, 6):
            x = sign * (31.5 + offset)
            # One contiguous visible interval, sampled at 0.1 mm bin centres.
            visible = []
            for i in range(-100, 100):
                z = (i + .5) / 10
                sphere = globe_y + (196 - offset**2 - z**2)**.5
                if depth(x, z) < sphere:
                    visible.append(i)
            if (not visible or visible[0] == -100 or visible[-1] == 99
                    or visible[-1] - visible[0] + 1 != len(visible)):
                raise ValueError(f'Inspect closed, clipped or split opening at X={x}')
            spans[sign, offset] = len(visible) / 10
    report['openings'] = spans
    return report


def compare_features(before, after):
    """Use feature_checkpoint on each revision. Positive depth changes point forward."""
    result = compare(before, after)

    def section(report, z):
        values = np.asarray(report['nose'][z], dtype=float)
        if values.shape != (3,) or not np.isfinite(values).all():
            raise ValueError('Expected three finite nose depths per level')
        return values

    def projection(values):
        return float(values[1] - (values[0] + values[2]) / 2)

    nose = {}
    for z in (-34, -37, -40):
        a, b = section(before, z), section(after, z)
        nose[z] = dict(depth_change_mm=tuple(float(v) for v in b - a),
                       projection_mm=(projection(a), projection(b)))
    result['nose'] = nose
    spans = {}
    for sign in (-1, 1):
        for offset in (-6, 0, 6):
            key = sign, offset
            pair = before['openings'][key], after['openings'][key]
            if not all(0 < h < 20 for h in pair):
                raise ValueError('Invalid eye span')
            spans[key] = pair
    result['opening_mm'] = spans
    peak = result['lip_depth']
    x, j = peak['x_mm'], peak['z_mm'] + 74
    result['lip_signed_mm'] = (after['probes']['lips'][x][j]
                               - before['probes']['lips'][x][j])
    return result


def portrait_checkpoint(head, base, eyes, profile):
    """Extend feature_checkpoint with real globe spans and selected shader inputs."""
    from mathutils import Vector
    report = feature_checkpoint(head, base, eyes, profile)
    spans = {}
    for side, eye in eyes.items():
        to_head = head.matrix_world.inverted() @ eye.matrix_world
        to_eye = to_head.inverted()
        direction = to_eye.to_3x3() @ Vector((0, 1, 0))
        for offset in (-6, 0, 6):
            visible = []
            for j in range(-200, 200):
                start = Vector((side * (31.5 + offset) / 1000, -.2, (j + .5) / 20000))
                skin = head.ray_cast(start, (0, 1, 0))
                globe = eye.ray_cast(to_eye @ start, direction)
                if not skin[0] or not globe[0]:
                    raise ValueError('Missing skin or globe hit')
                if (to_head @ globe[1]).y < skin[1].y:
                    visible.append(j)
            if (not visible or visible[0] == -200 or visible[-1] == 199
                    or visible[-1] - visible[0] + 1 != len(visible)):
                raise ValueError('Inspect closed, clipped or split mesh opening')
            spans[side, offset] = len(visible) / 20
    report['mesh_openings'] = spans

    def upstream(node, name, kind):
        links = node.inputs[name].links
        if len(links) != 1 or not links[0].is_valid or links[0].is_muted:
            raise ValueError(f'Expected a live link at {name}')
        source = links[0].from_node
        if source.type != kind or source.mute:
            raise ValueError(f'Expected active {kind} at {name}')
        return source

    def shader(obj):
        if len(obj.material_slots) != 1:
            raise ValueError('Expected one material slot')
        mat = obj.material_slots[0].material
        out = mat.node_tree.get_output_node('CYCLES') if mat and mat.node_tree else None
        if not out or out.mute:
            raise ValueError('Missing active Cycles output')
        return upstream(out, 'Surface', 'BSDF_PRINCIPLED')

    def scalar(node, name):
        socket = node.inputs[name]
        if socket.is_linked or not np.isfinite(socket.default_value):
            raise ValueError(f'Expected a finite constant at {name}')
        return float(socket.default_value)

    skin = shader(head)
    bump = upstream(skin, 'Normal', 'BUMP')
    attr = upstream(skin, 'Roughness', 'ATTRIBUTE')
    if (attr.attribute_type != 'GEOMETRY' or attr.attribute_name != 'Skin roughness'
            or skin.inputs['Roughness'].links[0].from_socket.name != 'Factor'):
        raise ValueError('Expected Skin roughness geometry factor')
    data = head.data.attributes.get(attr.attribute_name)
    if not data or data.domain != 'POINT' or data.data_type != 'FLOAT':
        raise ValueError('Expected point float roughness')
    values = np.empty(len(data.data), dtype=np.float32)
    data.data.foreach_get('value', values)
    if not np.isfinite(values).all():
        raise ValueError('Non-finite skin roughness')
    settings = dict(sss_weight=scalar(skin, 'Subsurface Weight'),
                    sss_scale=scalar(skin, 'Subsurface Scale'),
                    bump_strength=scalar(bump, 'Strength'),
                    bump_distance=scalar(bump, 'Distance'),
                    roughness_digest=sha256(values.tobytes()).hexdigest())
    for side, eye in eyes.items():
        settings[f'eye_{side}_roughness'] = scalar(shader(eye), 'Roughness')
        settings[f'eye_{side}_specular'] = scalar(shader(eye), 'Specular IOR Level')
    report['portrait_inputs'] = settings
    return report


def compare_portraits(before, after):
    """Compare two portrait checkpoints without judging gaze or skin quality."""
    result = compare_features(before, after)
    a, b = before['portrait_inputs'], after['portrait_inputs']
    if not a or a.keys() != b.keys():
        raise ValueError('Different material fields')
    result['changed_inputs'] = {k: (a[k], b[k]) for k in a if a[k] != b[k]}
    spans = {}
    for key, ideal in result['opening_mm'].items():
        pair = before['mesh_openings'][key], after['mesh_openings'][key]
        if not all(0 < h < 20 for h in pair):
            raise ValueError('Invalid globe span')
        spans[key] = pair
    result['mesh_opening_mm'] = spans
    result['max_span_error_mm'] = max(abs(x - y) for key, pair in spans.items()
                                     for x, y in zip(pair, result['opening_mm'][key]))
    return result


def skin_checkpoint(scene, head, base, eyes, profile):
    """Capture a static portrait plus conservative checks for material-only trials."""
    report = portrait_checkpoint(head, base, eyes, profile)
    report['controls'] = setup(scene)

    def signature(obj):
        digest = sha256(_points(obj).tobytes())
        digest.update(np.asarray(obj.matrix_world, dtype='<f8').tobytes())
        for seq, field, width in ((obj.data.edges, 'vertices', 2),
                                  (obj.data.loops, 'vertex_index', 1),
                                  (obj.data.polygons, 'loop_total', 1)):
            buf = np.empty(len(seq) * width, dtype=np.int32)
            seq.foreach_get(field, buf)
            digest.update(len(buf).to_bytes(8, 'little'))
            digest.update(buf.tobytes())
        return digest.hexdigest()

    report['geometry'] = tuple(signature(ob) for ob in (head, eyes[-1], eyes[1]))
    fields = {}
    for name, kind, width in [('Pigment', 'FLOAT_COLOR', 4), ('Pore contrast', 'FLOAT', 1)]:
        layer = head.data.attributes.get(name)
        if layer is None and name == 'Pore contrast':
            fields[name] = None
            continue
        if not layer or layer.domain != 'POINT' or layer.data_type != kind:
            raise ValueError(f'Expected point {kind} for {name}')
        values = np.empty(len(layer.data) * width, dtype=np.float32)
        layer.data.foreach_get('color' if width == 4 else 'value', values)
        if not np.isfinite(values).all():
            raise ValueError(f'Invalid {name}')
        fields[name] = sha256(values.tobytes()).hexdigest()
    tree = head.material_slots[0].material.node_tree
    shader = tree.get_output_node('CYCLES').inputs['Surface'].links[0].from_node
    for name in ('Subsurface Radius', 'Specular IOR Level'):
        socket = shader.inputs[name]
        if socket.is_linked or not np.isfinite(socket.default_value).all():
            raise ValueError(f'Expected a finite unlinked {name}')
        fields[name] = tuple(socket.default_value) if name == 'Subsurface Radius' else float(socket.default_value)
    report['skin_fields'] = fields
    return report


def compare_skin(before, after):
    """Refuse attribution across changed sampled geometry or selected scene controls."""
    if before['geometry'] != after['geometry']:
        raise ValueError('Head or globe coordinates, topology or transform changed')
    changed = changed_controls(before['controls'], after['controls'])
    if changed:
        raise ValueError(f'Changed scene controls: {changed}')
    report = compare_portraits(before, after)
    a, b = before['skin_fields'], after['skin_fields']
    if a.keys() != b.keys() or not a:
        raise ValueError('Different skin fields')
    report['changed_skin'] = {key: (a[key], b[key]) for key in a if a[key] != b[key]}
    return report


def patch_rgb(paths, x, y, radius):
    """Read identical opaque disks in matched 8-bit RGB(A) PNGs. Origin is top left."""
    import bpy
    from pathlib import Path
    if not all(type(v) is int for v in (x, y, radius)) or radius < 1:
        raise ValueError('Use integer pixel centres and a positive integer radius')
    if isinstance(paths, (str, bytes)):
        raise ValueError('Supply a sequence of paths')
    rows = []
    size = None
    for path in paths:
        path = Path(path).resolve()
        with path.open('rb') as stream:
            header = stream.read(26)
        if (len(header) != 26 or header[:8] != bytes.fromhex('89504e470d0a1a0a')
                or header[24] != 8 or header[25] not in (2, 6)):
            raise ValueError('Use 8-bit RGB or RGBA PNG files')
        img = bpy.data.images.load(str(path), check_existing=False)
        try:
            img.colorspace_settings.name = 'Non-Color'
            w, h = img.size
            if size is None:
                size = (w, h)
            if size != (w, h) or radius > min(x, y, w - x - 1, h - y - 1):
                raise ValueError('Different resolution or clipped patch')
            data = np.empty(4 * w * h, dtype=np.float32)
            img.pixels.foreach_get(data)
            patch = data.reshape(h, w, 4)[::-1][y-radius:y+radius+1, x-radius:x+radius+1]
            yy, xx = np.ogrid[-radius:radius+1, -radius:radius+1]
            pixels = patch[xx*xx + yy*yy <= radius*radius]
            if not np.isfinite(pixels).all() or not np.all(pixels[:, 3] == 1):
                raise ValueError('Expected an opaque finite patch')
            rgb = np.rint(pixels[:, :3] * 255).mean(axis=0, dtype=np.float64)
            rows.append(dict(path=str(path), count=len(pixels), rgb=tuple(map(float, rgb)),
                             red_minus_green=float(rgb[0] - rgb[1])))
        finally:
            bpy.data.images.remove(img)
    if len(rows) < 2:
        raise ValueError('Supply at least two matched renders')
    return rows


def form_bounds(objects):
    """World-space vertex extents of explicit static mesh parts, in Blender units."""
    parts = {}
    for obj in objects:
        if obj.name in parts:
            raise ValueError('Supply each mesh only once')
        mat = np.asarray(obj.matrix_world, dtype=float)
        if not np.isfinite(mat).all() or np.linalg.matrix_rank(mat[:3, :3]) != 3:
            raise ValueError('Invalid object transform')
        xyz = _points(obj) @ mat[:3, :3].T + mat[:3, 3]
        parts[obj.name] = (xyz.min(axis=0), xyz.max(axis=0))
    if not parts:
        raise ValueError('Supply at least one mesh')
    low, high = np.asarray(list(parts.values())).transpose(1, 0, 2)
    lo, hi = low.min(axis=0), high.max(axis=0)
    return dict(center=tuple(map(float, (lo + hi) / 2)), size=tuple(map(float, hi - lo)),
                parts={k: (tuple(map(float, a)), tuple(map(float, b))) for k, (a, b) in parts.items()})


def face_balance(head, profile):
    """Report mirrored frontal depth differences on a calibrated neutral head in local mm."""
    if profile not in ht.profiles():
        raise ValueError('Specify a registered profile explicitly')
    ht._resolve(head, profile)
    _points(head)

    def depth(x, z):
        hit, p, _, _ = head.ray_cast((x / 1000, -.2, z / 1000), (0, 1, 0))
        if not hit:
            return None
        if not np.isfinite(p.y):
            raise ValueError('Non-finite facial depth')
        return -1000 * p.y

    result = {}
    for name, start, end in [('brow', 9, 23), ('cheek', -51, -12),
                             ('mouth', -76, -52), ('jaw', -95, -77)]:
        samples = []
        one_sided = 0
        for z in range(start, end + 1):
            for x in range(1, 54):
                a, b = depth(-x, z), depth(x, z)
                valid_a = a is not None and a > 48
                valid_b = b is not None and b > 48
                if valid_a and valid_b:
                    samples.append((b - a, x, z))
                elif valid_a != valid_b:
                    one_sided += 1
        if not samples:
            raise ValueError(f'No paired frontal samples in {name}')
        peak, x, z = max(samples, key=lambda row: abs(row[0]))
        median, p95 = np.percentile(np.abs([v for v, _, _ in samples]), [50, 95])
        result[name] = dict(pairs=len(samples), one_sided=one_sided,
                            median_mm=float(median), p95_mm=float(p95),
                            peak_signed_mm=peak, abs_x_mm=x, z_mm=z)
    return result


def midline_depth(head, profile):
    """Front surface depth in mm keyed by fixed local Z (not moving landmarks)."""
    if profile not in ht.profiles() or head.get('nova_head_profile', profile) != profile:
        raise ValueError('Use a calibrated head of a registered profile')
    _points(head)
    ht._resolve(head, profile)
    result = {}
    for z in range(-90, -29):
        hit, point, _, _ = head.ray_cast((0, -.2, z / 1000), (0, 1, 0))
        if not hit or not np.isfinite(point.y):
            raise ValueError(f'Missing midline at Z={z} mm')
        result[z] = -1000 * point.y
    return result


def lid_columns(head, eyes, profile):
    """Sample real globes in head space. Return runs of visible Z samples in mm.

    For each side, keys are lateral offsets in mm from the globe centre.
    Empty tuples at the corners are normal. More than one run needs review.
    """
    from mathutils import Vector
    if profile not in ht.profiles() or head.get('nova_head_profile', profile) != profile:
        raise ValueError('Use a calibrated head of a registered profile')
    _points(head)
    ht.check_eyes(head, eyes, profile)
    report = {}
    for side, eye in eyes.items():
        to_head = head.matrix_world.inverted() @ eye.matrix_world
        to_eye = to_head.inverted()
        direction = to_eye.to_3x3() @ Vector((0, 1, 0))
        columns = {}
        for k in range(-54, 55):
            x = side * (31.5 + k / 4) / 1000
            runs = []
            for j in range(-85, 86):
                start = Vector((x, -.2, j / 10000))
                hit, globe, _, _ = eye.ray_cast(to_eye @ start, direction)
                if not hit:
                    if (k / 4)**2 + (j / 10)**2 < 13.8**2:
                        raise ValueError('Unexpected missing globe hit')
                    continue
                ok, skin, _, _ = head.ray_cast(start, (0, 1, 0))
                if not ok:
                    raise ValueError('Missing head surface behind eye')
                if (to_head @ globe).y < skin.y:
                    if runs and runs[-1][1] == j - 1:
                        runs[-1][1] = j
                    else:
                        runs.append([j, j])
            columns[k / 4] = tuple((a / 10, b / 10) for a, b in runs)
        if not columns[0] or any(a == -8.5 or b == 8.5 for runs in columns.values() for a, b in runs):
            raise ValueError('Inspect closed or clipped opening')
        report[side] = columns
    return report
