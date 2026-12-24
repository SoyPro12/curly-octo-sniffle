"""Vergelijkt per punt de standen uit Unreals RigLogic (unreal_<stand>.txt) met rig.py op dezelfde DNA. Koppelt punten op hun plek in rust; punten die in rust samenvallen tellen niet mee."""
import numpy as np, v3_render as Q, dna; from v3_basis import *
d=dna.lees(V3+r"\MHC_tripo_v1_v3_Head.dna"); r=Q.RigE(d); m=[(d["M"][k]["V"],k) for k in range(9)]; H=np.concatenate([a[0] for a in m])
u=lambda n:np.loadtxt(T3+f"\\unreal_{n}.txt")[:,[0,2,1]]; U0=u("neutraal")
def dichtst(P,Q_):
    o=np.argsort(Q_[:,0]); X=Q_[o]; j=np.full(len(P),-1); e=np.full(len(P),9.); n=np.zeros(len(P),int)
    lo=np.searchsorted(X[:,0],P[:,0]-.003); hi=np.searchsorted(X[:,0],P[:,0]+.003)
    for i in range(len(P)):
        a=np.linalg.norm(X[lo[i]:hi[i]]-P[i],axis=1)
        if len(a): k=a.argmin(); j[i]=o[lo[i]+k]; e[i]=a[k]; n[i]=(a<.003).sum()
    return j,e,n
j,e,n=dichtst(U0,H); ok=(e<.002)&(n==1); print("Unreal-punten",len(U0),"gekoppeld",ok.sum(),"dubbel",(n>1).sum(),"niet gevonden",(n==0).sum(),"| DNA-punten gedekt %d van %d"%(len(np.unique(j[ok])),len(H)))
deel=np.searchsorted(OFF,j,side="right")-1
for s_,c in Q.STANDEN.items():
    P=np.concatenate(r.pose(c,m)); V=u(s_); f=np.linalg.norm(V-P[j],axis=1)*10; b=np.linalg.norm(P[j]-H[j],axis=1)*10; h=ok&(deel==0); z=ok&(deel>0)
    print("%-24s huid: beweging max %5.2f mm, verschil mediaan %.4f 99%% %.4f max %.4f mm | tanden, ogen, wimpers: max %.4f mm"%(s_,b[h].max(),np.median(f[h]),np.percentile(f[h],99),f[h].max(),f[z].max()))
