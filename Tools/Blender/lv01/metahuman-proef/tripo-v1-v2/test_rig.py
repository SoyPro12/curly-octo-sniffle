"""Controle van rig.py op Epics eigen archetypehoofd, waarvoor de rig gemaakt is."""
import sys,numpy as np; from rig import *; from PIL import Image
sys.path.insert(0,r"C:\Users\Gebruiker\Claude projects\LV01-personage\unreal\MHProef\Tools\tripo_v1"); import teken as T
s=Rig(); d=s.d; ms=[(d["M"][k]["V"],k) for k in(0,1,3,4)]; F=[s.driehoeken(k) for k in(0,1,3,4)]
r=s.pose({},ms); print("rust: grootste afwijking %.5f cm"%max(np.abs(a-b[0]).max() for a,b in zip(r,ms)))
print("weging som",min(a[0].sum() for a in d["M"][0]["w"])); print("eye",[ (n,s.Wt[i].round(2)) for i,n in enumerate(d["gewricht"]) if n in("FACIAL_L_Eye","FACIAL_R_Eye","FACIAL_C_Jaw","head")])
P={"rust":{},"dicht":{"eyeBlinkL":1,"eyeBlinkR":1},"aa":{"jawOpen":1},"wenkbrauw":{"browDownL":1,"browDownR":1}}; rij=[]
for n,c in P.items():
    q=s.pose(c,ms); V=np.concatenate(q)@np.array([[1,0,0],[0,0,1],[0,-1,0]]); o=np.cumsum([0]+[len(a) for a in q]); f=np.concatenate([a+b for a,b in zip(F,o)]); Z,N=T.ortho(V,f,0,(0,146,28),700); rij.append(T.grijs(Z,N)[0])
    print(n,"verplaatsing max %.2f cm"%np.linalg.norm(q[0]-ms[0][0],axis=1).max())
Image.fromarray(np.concatenate(rij,1)).save(r"C:\Users\Gebruiker\Claude projects\LV01-personage\metahuman\tripo_v1\v2\tussenstappen\test_archetype.png")
