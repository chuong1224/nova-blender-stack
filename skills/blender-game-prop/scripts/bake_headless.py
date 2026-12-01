# -*- coding: utf-8 -*-
"""Bake the texture set in a background Blender (no window, no MCP wait limit).

Run from a shell, on a .blend saved in the ASSET POSE with the HP_<name> copies already made
(step 6.3 make_highpoly), after Step 6.1-6.2:

  blender -b <item>.blend --python bake_headless.py -- --prefix T_Sword --size 4096 \
      --folder <texture folder> --collections SWORD SCABBARD [--exclude Prop_Ridge] \
      [--channels Normal BaseColor Roughness Metallic AO]

It never saves the .blend: it only writes <prefix>_<channel>.png into --folder and a result file
<prefix>_bake.json (seconds, coverage and mean per channel, or the error) and exits 1 on any
error (missing collection, no mesh left, a failed check), 0 only when every channel baked. Back in the live MCP
session, call bake_textures.load_baked(prefix, folder) to load the PNGs into the images that
pack_textures and final_material read.
"""
import argparse
import json
import os
import sys
import time

sys.dont_write_bytecode = True
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import bake_textures as bt

CHANNELS = ["Normal", "BaseColor", "Roughness", "Metallic", "AO"]


def _write(path, res):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)


def main(argv):
    ap = argparse.ArgumentParser(prog="bake_headless.py")
    ap.add_argument("--prefix", required=True)
    ap.add_argument("--size", type=int, default=4096)
    ap.add_argument("--folder", required=True)
    ap.add_argument("--collections", nargs="+", required=True)
    ap.add_argument("--exclude", nargs="*", default=[])
    ap.add_argument("--channels", nargs="+", default=CHANNELS)
    a = ap.parse_args(argv)
    os.makedirs(a.folder, exist_ok=True)
    out = os.path.join(a.folder, f"{a.prefix}_bake.json")
    res = dict(blend=bpy.data.filepath, blender=bpy.app.version_string, size=a.size,
               game=[], channels={}, ok=False)
    t_all = time.time()
    try:
        missing = [c for c in a.collections if c not in bpy.data.collections]
        if missing:
            raise ValueError(f"no collection named {', '.join(missing)}")
        game = [o for o in bt.game_meshes(a.collections) if o.name not in set(a.exclude)]
        if not game:
            raise ValueError("no game mesh left to bake (check --collections and --exclude)")
        res["game"] = [o.name for o in game]
        bt.make_images(a.prefix, a.size)
        for ch in a.channels:
            t = time.time()
            try:
                n, path = bt.bake(ch, a.prefix, game, a.folder)
            except Exception as e:      # report the channel, then stop: later ones fail the same way
                res["channels"][ch] = dict(error=repr(e)[:400], seconds=round(time.time() - t, 1))
                raise
            res["channels"][ch] = dict(objects=n, seconds=round(time.time() - t, 1), png=path,
                                       stats=bt.image_stats(f"{a.prefix}_{ch}", print_result=False))
            _write(out, res)
            print(f"BAKE {ch}: {json.dumps(res['channels'][ch], ensure_ascii=False)}", flush=True)
        res["ok"] = True
    except Exception as e:
        res["error"] = repr(e)[:400]
        print(f"BAKE ERROR: {res['error']}", flush=True)
    res["total_seconds"] = round(time.time() - t_all, 1)
    _write(out, res)
    print(("BAKE DONE " if res["ok"] else "BAKE FAILED ") + out, flush=True)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    code = main(argv)
    if bpy.app.background:
        sys.exit(code)
