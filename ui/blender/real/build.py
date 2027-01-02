# Builds the realistic city's models (docs/APP.md) into one directory:
#
#   bun run models [-- ids...] [--no-bake] [--no-tex]
#   (blender -b --factory-startup -P blender/real/build.py -- public/models a1 s1)
#
# Writes tex/*.png (the shared texture library; --no-tex skips it, but a
# model's own textures are always made with it), and per model <id>.glb
# (pieces as nodes, materials named by role) and <id>_ao.png (AO baked on
# its lightmap UVs). The output is git-ignored; the city needs every model.
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import lib  # noqa: E402

MODELS = {"a1": "a1_apartment", "a2": "a2_brownstone", "c1": "c1_farmhouse", "c2": "c2_cottage", "c3": "c3_modern", "c4": "c4_aframe", "s1": "s1_shop", "s2": "s2_cafe", "s3": "s3_diner", "s4": "s4_factory", "o1": "o1_tower", "o2": "o2_round", "o3": "o3_brutalist", "o4": "o4_stone", "o5": "o5_slab", "s9": "s9_market", "l1": "l1_deco", "l2": "l2_supertall", "l4": "l4_twist", "s5": "s5_store", "s6": "s6_brewery", "s7": "s7_corner", "l3": "l3_gothic", "a3": "a3_balcony", "c5": "c5_stone", "c6": "c6_bungalow", "c7": "c7_timber", "a4": "a4_deco", "a5": "a5_paris", "a6": "a6_modern", "a7": "a7_canal", "c8": "c8_barn", "c9": "c9_queenanne", "s10": "s10_cinema", "s11": "s11_windmill", "l14": "l14_bus", "l8": "l8_museum", "l9": "l9_theatre", "l10": "l10_cathedral", "cars": "vehicles", "trees": "trees", "street": "street", "bridge": "bridge", "civic": "civic", "s8": "s8_station", "p1": "p1_substation", "f1": "f1_fire", "e1": "e1_school", "h1": "h1_clinic", "l5": "l5_cityhall", "e2": "e2_police", "e3": "e3_library", "h2": "h2_hospital", "p2": "p2_power", "w2": "w2_pumping", "l7": "l7_monument"}

argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
flags = {a for a in argv if a.startswith("--")}
args = [a for a in argv if not a.startswith("--")]
out = args[0] if args else "public/models"
ids = args[1:] or list(MODELS)
os.makedirs(out, exist_ok=True)

if "--no-tex" not in flags:
    lib.textures(os.path.join(out, "tex"))
for id_ in ids:
    lib.reset()
    mod = importlib.import_module(MODELS[id_])
    # A model's own textures (leaves, bark, ...) are made with it.
    if hasattr(mod, "TEXTURES"):
        lib.textures(os.path.join(out, "tex"), mod.TEXTURES)
    mod.build(out, bake="--no-bake" not in flags)
