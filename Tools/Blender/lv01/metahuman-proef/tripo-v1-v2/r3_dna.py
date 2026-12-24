"""Schrijft proefrig.dna: kopie van Epics archetype-DNA met onze punten en verplaatste gewrichten, in de stand van het bewaarde personage. Lijstlengtes blijven gelijk."""
import numpy as np; from r1_rig import *
def naar_euler(M): return np.degrees([np.arctan2(M[2,1],M[2,2]),-np.arcsin(np.clip(M[2,0],-1,1)),np.arctan2(M[1,0],M[0,0])])
s,N=bouw(); d=s.d; b=bytearray(open(dna.ARCH,"rb").read()); st=np.load(TT+r"\stand.npz"); R=NAARDNA@st["R"]@NAARDNA.T; t=NAARDNA@st["t"]; A0=np.concatenate([d["M"][k]["V"] for k in range(9)])
def zet(loc,X):
    for a in range(3): b[loc[a]:loc[a]+4*len(X)]=X[:,a].astype(">f4").tobytes()
# lagere LOD's: dichtste LOD0-punt van hetzelfde soort onderdeel levert de verschuiving
soort=lambda n:n.split("_")[0]; basis={soort(n):k for k,n in enumerate(d["mesh"][:9])}
for k,n in enumerate(d["mesh"]):
    V=d["M"][k]["V"]
    if k<9: X=N[OFF[k]:OFF[k+1]]
    else:
        g=basis[soort(n)]; P=d["M"][g]["V"]; j=np.concatenate([((V[a:a+500,None]-P[None])**2).sum(2).argmin(1) for a in range(0,len(V),500)]); X=N[OFF[g]:OFF[g+1]][j]+(V-P[j])
    zet(d["M"][k]["V_loc"],X@R.T+t)
T0=s.T0.copy(); Ro=d["Ro"].copy(); 
for j in np.where(d["ouder"]==np.arange(s.n))[0]: T0[j]=R@T0[j]+t; Ro[j]=naar_euler(R@s.R0[j])
zet(d["T_loc"],T0); zet(d["Ro_loc"],Ro); open(TT+r"\proefrig.dna","wb").write(b)
c=Rig(dna.lees(TT+r"\proefrig.dna")); e=np.abs(c.Wt-(s.Wt@R.T+t)).max(); print("teruggelezen: gewrichten verschil %.5f cm, huid verschil %.5f cm"%(e,np.abs(c.d["M"][0]["V"]-(N[:24049]@R.T+t)).max()))
