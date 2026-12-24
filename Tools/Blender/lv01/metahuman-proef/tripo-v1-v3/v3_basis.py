"""Gedeeld voor v3: punten van het teruggelezen v3-hoofd in de stand van de OBJ, en de meetfuncties van r2_meet/r2b op willekeurige punten."""
import sys, contextlib, io, numpy as np
with contextlib.redirect_stdout(io.StringIO()): import r1_rig
from r1_rig import *
V3=B+r"\v3"; T3=V3+r"\tussenstappen"; _st=np.load(TT+r"\stand.npz"); RS,tS=_st["R"],_st["t"]; terug=lambda q:(q-tS)@RS
def obj_v3(p=T3+r"\a_herladen.obj"): return terug(v(p))
r1_rig.ons=obj_v3                       # bouw() maakt nu de proefrig voor v3
with contextlib.redirect_stdout(io.StringIO()): import r2_meet
