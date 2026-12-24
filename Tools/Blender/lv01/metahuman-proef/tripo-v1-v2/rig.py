"""Eigen, lokale benadering van de gezichtsrig: gedrag en gewichten van Epics archetype (SKM_Face.dna), gewrichten verplaatst naar ons hoofd.
GEEN resultaat van Epics autorig-dienst. Rekent RigLogic na: besturing -> PSD -> gewrichtsdelta's -> skinning. DNA-assen: Y omhoog, gezicht langs +Z, cm."""
import numpy as np, dna
def eul(r):
    x,y,z=np.radians(r).T; cx,sx,cy,sy,cz,sz=np.cos(x),np.sin(x),np.cos(y),np.sin(y),np.cos(z),np.sin(z); M=np.empty((len(x),3,3))
    M[:,0]=np.stack([cy*cz,sx*sy*cz-cx*sz,cx*sy*cz+sx*sz],1); M[:,1]=np.stack([cy*sz,sx*sy*sz+cx*cz,cx*sy*sz-sx*cz],1); M[:,2]=np.stack([-sy,sx*cy,cx*cy],1); return M
class Rig:
    def __init__(s,d=None):
        s.d=d or dna.lees(); d=s.d; s.n=len(d["gewricht"]); s.R0=eul(d["Ro"]); s.T0=d["T"]; s.naam={k.split(".")[1]:i for i,k in enumerate(d["raw"])}; s.LR=s.R0; s.schaal=np.ones(s.n)
        s.volg=[]; kl=np.zeros(s.n,bool)
        while not kl.all():
            for j in range(s.n):
                if not kl[j] and (d["ouder"][j]==j or kl[d["ouder"][j]]): kl[j]=True; s.volg.append(j)
        s.Wr,s.Wt=s.wereld(s.R0,s.T0,np.ones((s.n,3)))
    def wereld(s,R,T,S):
        o=s.d["ouder"]; A=np.empty((s.n,3,3)); t=np.empty((s.n,3)); L=R*S[:,None,:]
        for j in s.volg:
            if o[j]==j: A[j]=L[j]; t[j]=T[j]
            else: A[j]=A[o[j]]@L[j]; t[j]=t[o[j]]+A[o[j]]@T[j]
        return A,t
    def zet_gewrichten(s,W):
        """nieuwe wereldposities van de gewrichten; wereldrotaties blijven gelijk"""
        o=s.d["ouder"]; T=np.empty_like(W)
        for j in range(s.n): T[j]=W[j] if o[j]==j else np.linalg.solve(s.Wr[o[j]],W[j]-W[o[j]])
        s.T0=T; s.Wt=W
    def delta(s,c):
        d=s.d; pr,pk,pv=d["psd"]; m=826; x=np.zeros(m)
        for k,v in c.items(): x[s.naam[k]]=v
        u=np.unique(pr); p=np.ones(m); np.multiply.at(p,pr,x[pk]*pv); x[u]=np.clip(p[u],0,1); y=np.zeros(d["rij"])
        for g in d["groepen"]:
            if len(g["uit"]): y[g["uit"]]+=g["w"].reshape(len(g["uit"]),len(g["inn"]))@x[g["inn"]]
        return y.reshape(-1,9)
    def pose(s,c,meshes):
        """meshes: lijst (V in rust, meshnummer) -> vervormde V"""
        D=s.delta(c); A,t=s.wereld(s.R0@eul(D[:,3:6]),s.T0+D[:,:3]*s.schaal[:,None],1+D[:,6:9]); Bi=np.linalg.inv(s.Wr); M=A@Bi; m=t-np.einsum("nij,nj->ni",M,s.Wt); uit=[]
        for V,k in meshes:
            w=s.d["M"][k]["w"]; n=np.array([len(a[0]) for a in w]); i=np.repeat(np.arange(len(w)),n); W=np.concatenate([a[0] for a in w]); J=np.concatenate([a[1] for a in w])
            P=(np.einsum("nij,nj->ni",M[J],V[i])+m[J])*W[:,None]; uit.append(np.stack([np.bincount(i,P[:,a],len(V)) for a in range(3)],1))
        return uit
    def driehoeken(s,k):
        m=s.d["M"][k]; return np.array([[m["lay"][f[0],0],m["lay"][f[a],0],m["lay"][f[a+1],0]] for f in m["vl"] for a in range(1,len(f)-1)])
