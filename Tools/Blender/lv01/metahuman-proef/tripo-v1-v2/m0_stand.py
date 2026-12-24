"""Zet v2 + ogen + tanden als star geheel in het assenstelsel van het bewaarde personage (passing op het hoofd boven z 160). Schrijft stand.npz (R,t) en doelen in cm, Blender-assen."""
import numpy as np
B=r"C:\Users\Gebruiker\Claude projects\LV01-personage\metahuman\tripo_v1"; T=B+r"\v2\tussenstappen"
v=lambda p:np.array([l.split()[1:4] for l in open(p) if l[:2]=="v "],float)*100
ruw=v(B+r"\tussenstappen\mh_ruw.obj"); a=v(T+r"\a_begin.obj"); v2=v(B+r"\v2\MHC_tripo_v1_huid_v2.obj"); m=np.where(ruw[:24049,2]>160)[0]; g=np.ones(len(m),bool)
for _ in range(8):   # herhaald passen, punten die niet meebewegen (nek, >0,1 mm) vallen weg
    P,Q=ruw[m][g],a[m][g]; p,q=P.mean(0),Q.mean(0); U,S,Vt=np.linalg.svd((P-p).T@(Q-q)); R=Vt.T@np.diag([1,1,np.linalg.det(Vt.T@U.T)])@U.T; t=q-R@p; e=np.linalg.norm(ruw[m]@R.T+t-a[m],axis=1)*10; g=e<max(.1,np.median(e)*3)
print("star deel: %d van %d punten, rest mediaan %.4f max %.4f mm; hoek %.3f graden, t"%(g.sum(),len(m),np.median(e[g]),e[g].max(),np.degrees(np.arccos((np.trace(R)-1)/2))),t.round(4))
np.savez(T+r"\stand.npz",R=R,t=t); z=np.r_[v2,ruw[24049:]]@R.T+t
open(T+r"\doel_x.txt","w").writelines("%.6f %.6f %.6f\n"%tuple(p) for p in z)
y=a.copy(); y[:24049]+=(v2-ruw[:24049])@R.T; open(T+r"\doel_y.txt","w").writelines("%.6f %.6f %.6f\n"%tuple(p) for p in y)
