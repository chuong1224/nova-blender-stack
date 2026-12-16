"""Original stylized head preset for Blender 5.3. Import from the scripts folder.
Coordinates in metres, face toward -Y. No file loads, saves or scene resets.
"""
import sys

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import numbers
import tempfile
import bpy
import numpy as np
import sdf_vdb as sv

E=np.exp
def G(v,w): return E(-(v/w)**2)
def S(v): return .5+.5*np.tanh(v)

# Built-in head preset. Add private presets with register_profile().
# Eye tuple: half opening width, tilt, upper and lower lid amplitudes, globe depth (mm).
_PROFILES = {"lin": {"eyes": (12.8, 1.65, 5.35, 4.15, 64.8), "field": None, "finish": None}}
_TAG = "nova_head_profile"


def register_profile(name, eyes, field, finish=None):
    """Add or replace a private head preset kept outside this skill.

    eyes: (half width, tilt, upper lid, lower lid, globe depth) in mm, same frame as Lin.
    field(p): signed distance in metres for the sample grid p, like the Lin field.
    finish(base, polish): optional; must apply the given Smooth modifier. Default is Lin's.
    """
    if not isinstance(name, str) or not name or name == "lin":
        raise ValueError("Choose a new, non-empty profile name")
    values = tuple(eyes)
    if len(values) != 5 or not all(isinstance(v, numbers.Real) and not isinstance(v, bool)
                                   and np.isfinite(v) for v in values):
        raise ValueError("eyes needs five finite numbers")
    if not callable(field) or (finish is not None and not callable(finish)):
        raise ValueError("field and finish must be callables")
    _PROFILES[name] = {"eyes": values, "field": field, "finish": finish}


def profiles():
    """Names of the presets available now. Lin is always built in."""
    return tuple(_PROFILES)


def _eyes(profile):
    if profile not in _PROFILES:
        raise ValueError(f"Unknown head profile {profile!r}; register it first")
    return _PROFILES[profile]["eyes"]


def field(p, profile="lin"):
 width, tilt, upper, lower, depth_mm = _eyes(profile)
 custom = _PROFILES[profile]["field"]
 if custom is not None:
  return custom(p)
 X,Y,Z=p
 x=abs(float(X[0,0])*1000)
 y=Y*1000;z=Z[:1,:]*1000
 def curve(a):
  t=np.array(a).reshape(-1,2)
  v=np.interp(z[0],t[:,0],t[:,1])
  k=G(np.arange(-22,23),9)
  return np.convolve(v,k/k.sum(),'same')[None].astype('f')
 w=curve([-105,1,-102,11,-97,21,-88,32,-75,44,-60,54,-45,60,-24,66,-10,68,10,67,40,69,62,65,80,56,94,40,104,19,107,1])
 f=curve([-105,68,-102,78,-97,83,-91,85,-84,84,-79,83,-70,85,-60,86,-44,86,-24,85,-5,83,10,86,21,88,39,86,56,81,72,71,86,56,100,30,107,0])
 b=curve([-105,-68,-100,-51,-92,-28,-84,1,-73,28,-64,42,-50,55,-40,68,-30,84,-11,98,13,104,40,100,62,91,80,77,94,58,104,33,107,0])
 u=x/w
 c=(b-f)*.5
 h=(b+f)*.5
 a=np.sqrt(np.maximum(0,1-u*u))
 front=-c+h*a
 front+= 5.4*G(x-32,22)*G(z+21,20)-4*G(x-32,20)*G(z,12)+2*G(x-26,23)*G(z-14,8)
 front+= 2*G(x,26)*G(z+60,19)+2*G(x,16)*G(z+91,10)
 if x<59:
  # eyelids wrap sphere
  t=(x-31.5)/width
  v=z-tilt*t
  span=max(0,1-t*t)**.78
  top=upper*span-.7*t*span;bot=-lower*span
  edge=np.maximum(v-top,bot-v)
  dist=np.sqrt(np.maximum(edge,0)**2+max(0,abs(x-31.5)-width)**2)
  sphere=depth_mm+np.sqrt(np.maximum(.01,14**2-(x-31.5)**2-z*z))
  wrap=79.75-((x-31.5)**2+z*z)*.036
  lid=np.maximum(wrap,sphere+1.05)
  front=front+(lid-front)*G(dist,7.8)
  front+=.65*G(dist-1,1.05)-1.28*G(v-top-3.25,1.15)*G(t,1.06)
  front=-sv.smooth_union(-front,-(80.12-((x-31.5)**2+z*z)/28-.000045*((x-31.5)**2+z*z)**2),2.4)
  front-=9*S((-edge-.15)/.37)*S((1-abs(t))*28)
  # nose
  front+=G(x,9.6)*(9*G(z+19,23)+4*G(z+32,15))+11*G(x,8.6)*G(z+34,8.1)
  front+=8.9*G(x-10.3,5.8)*G(z+38,5.6)-1.25*G(x-15,1.85)*G(z+39,4.4)
  front+=4.1*G(x,3.8)*G(z+42,5.1)-5*G(x-7.6,3.6)*G(z+41-.22*(x-7),1.45)
  front+=.78*G(x-3.2,2)*G(z+51,6)-.52*G(x,2.4)*G(z+51,6)
  # lips
  t=x/22
  q=z+66.8-1.3*G(x-6,4.3)-1.5*t*t
  mask=E(-t**4*1.55)
  front+=mask*(4.65*G(q-3.3,4.6)+4.05*G(q+4.4,5.35)-2.65*G(q,.94))
  front-=1.7*G(x-21,3.1)*G(q,2.6)+1.3*G(x,13)*G(z+78,3.4)
 side=(np.sqrt(x*x+((y-c)*w/np.maximum(h,1))**2)-w)
 d=np.maximum.reduce(np.broadcast_arrays(-front-y,y-c-h*a,(x-w)*1.35,-104-z,z-106))
 k=S((u-.81)*26)
 d=d*(1-k)+side*k
 d=np.maximum(np.maximum(d,-104-z),z-106)
 U=sv.smooth_union
 # ear
 if x>49:
  r=np.sqrt(((y+4-.17*(z+15))/14)**2+((z+15)/29)**2)
  ear=(np.sqrt(r*r+((x-66-.29*(y+4)-.095*(z+15))/8)**2)-1)*10-2.6*G(r-.78,.16)+4*G(r,.48)
  d=U(d,ear,3)
 neck=np.sqrt((x*.99)**2+((y-8-.17*(z+100))*.89)**2)-34-.12*(z+120)-.005*np.maximum(-z-133,0)**2
 d=U(d,np.maximum(neck,z+19),13)
 d=np.maximum(d,-178-z)
 return d*.001


def build(profile="lin"):
    """Use a fresh empty scene. Preserve the base and return (base, sculpt)."""
    _eyes(profile)
    if bpy.data.objects or bpy.context.mode != 'OBJECT':
        raise RuntimeError("Start with an empty Blender file in Object mode")
    with tempfile.TemporaryDirectory(prefix="head-trial-") as scratch:
        base, _, _ = sv.build_mesh(lambda p: field(p, profile), ((-.091,.091),(-.12,.117),(-.184,.115)),
                                   .0007, 'HeadTrial', scratch)
    base.data.remesh_voxel_size = .00055
    bpy.ops.object.voxel_remesh()
    polish = base.modifiers.new('Polish', 'SMOOTH')
    finish = _PROFILES[profile]["finish"]
    if finish is not None:
        finish(base, polish)
    else:
        polish.factor, polish.iterations = .72, 15
        bpy.ops.object.modifier_apply(modifier=polish.name)
    bpy.ops.object.shade_smooth()
    base[_TAG] = profile
    base.select_set(False)
    base.hide_render = True
    base.hide_set(True)
    work = base.copy()
    work.data = base.data.copy()
    work.name = base.name + '_Sculpt'
    bpy.context.scene.collection.objects.link(work)
    work.hide_render = False
    work.hide_set(False)
    bpy.context.view_layer.objects.active = work
    work.select_set(True)
    return base, work


def _resolve(obj, profile):
    stored = obj.get(_TAG)
    if stored is not None and profile is not None and stored != profile:
        raise ValueError("Eye calibration conflicts with the stored head profile")
    if profile is None:
        # Preserve the original default for legacy Lin objects, including renamed copies.
        profile = stored if stored is not None else "lin"
    _eyes(profile)
    return profile


def sample(obj, profile=None):
    """Return local mm probes for this preset only. Missing hits are failures."""
    profile = _resolve(obj, profile)
    width, tilt, upper, lower, depth_mm = _eyes(profile)
    if obj.type != 'MESH' or obj.mode != 'OBJECT' or obj.modifiers:
        raise ValueError("Measure the unmodified mesh in Object mode")
    def depth(x, z):
        hit, loc, _, _ = obj.ray_cast((x/1000, -.2, z/1000), (0, 1, 0))
        return -1000*loc.y if hit else None

    result = {"profile": profile}
    for sign in (-1, 1):
        failed = []
        count = 0
        for i in range(-27, 28):
            for j in range(-27, 28):
                x, z = i/2, j/2
                rr = x*x + z*z
                if rr >= 196:
                    continue
                t = x/width
                v = z - tilt*t
                span = max(0, 1-t*t)**.78
                if abs(t)<1.08 and -lower*span-1.25 < v < (upper-.7*t)*span+1.25:
                    continue
                count += 1
                xx = sign*(31.5+x)
                skin = depth(xx,z)
                if skin is None or skin < depth_mm+(196-rr)**.5:
                    failed.append((xx,z))
        result[sign] = dict(samples=count, failures=failed)
    result['lips'] = {x: [depth(x,z) for z in range(-74,-58)]
                      for x in (-16,-8,0,8,16)}
    return result

def lip_delta(before, after):
    """Largest absolute depth change (mm) and its X,Z on the five sections."""
    _eyes(before.get("profile"))
    if before["profile"] != after.get("profile"):
        raise ValueError("Cannot compare different profiles")
    xs = (-16, -8, 0, 8, 16)
    def matrix(report):
        a = np.asarray([report["lips"][x] for x in xs], dtype=float)
        if a.shape != (5, 16) or not np.isfinite(a).all():
            raise ValueError("Expected 80 valid lip depths")
        return a
    delta = np.abs(matrix(after) - matrix(before))
    i, j = np.unravel_index(delta.argmax(), delta.shape)
    return dict(max_mm=float(delta[i,j]), x_mm=xs[i], z_mm=int(j)-74)


def check_eyes(head, eyes, profile=None, tolerance_mm=0.05):
    '''Check the two supplied, unmodified spherical meshes in head-local mm.
    Keys are -1 and 1 (local X). Reject missing, displaced or deformed globes.
    This is a calibration check, not a test of lid contact or gaze.
    '''
    depth = _eyes(_resolve(head, profile))[-1]
    if set(eyes) != {-1, 1} or not np.isfinite(tolerance_mm) or tolerance_mm < 0:
        raise ValueError("Supply both eye objects and a nonnegative finite tolerance")
    inverse = head.matrix_world.inverted()
    errors = {}
    for sign, obj in eyes.items():
        if obj.type != "MESH" or obj.mode != "OBJECT" or obj.modifiers or obj.data.shape_keys:
            raise ValueError("Use static eye meshes without modifiers or shape keys")
        mat = np.asarray(inverse @ obj.matrix_world, dtype=float)
        xyz = np.empty(3*len(obj.data.vertices), dtype=np.float32)
        if not xyz.size:
            raise ValueError("Empty eye mesh")
        obj.data.vertices.foreach_get("co", xyz)
        points = (xyz.reshape(-1,3) @ mat[:3,:3].T + mat[:3,3])*1000
        delta = points - [sign*31.5, -depth, 0]
        radial = np.abs(np.linalg.norm(delta, axis=1)-14)
        error = float(radial.max())
        if not np.isfinite(error) or error > tolerance_mm or np.any(np.ptp(points, axis=0)<27.8):
            raise ValueError(f"Eye at X sign {sign} does not fit the {depth} mm calibration")
        errors[sign] = error
    return errors
