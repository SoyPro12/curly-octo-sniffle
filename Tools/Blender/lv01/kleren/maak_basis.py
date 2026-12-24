"""Bouwt de basisscène voor de kleren van LV 01: Manny (armature en mesh), het ruwe model en het referentiebord.

    LV01_ENGINE=CYCLES python maak_basis.py <manny_basis.blend> <map met referenties> <uit.blend>

De map met referenties heeft de submappen zonder-schort, met-schort en groot (zie referentiebord.py). Het resultaat is
een werkbestand en hoort niet in de repo.
"""
import json
import os
import sys

import bpy

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HIER))
manny, referenties, uit = sys.argv[1:4]
bpy.ops.wm.open_mainfile(filepath=manny)
import blockout  # noqa: E402
import referentiebord  # noqa: E402

referentiebord.bouw(referenties)
print("telling:", json.dumps(blockout.bouw()))
blockout.rok(False)
bpy.ops.wm.save_as_mainfile(filepath=uit)
