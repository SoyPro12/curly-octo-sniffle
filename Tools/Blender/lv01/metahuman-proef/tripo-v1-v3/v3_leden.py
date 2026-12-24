"""Deel 1: ligt de oogbol overal achter het lid? Schrijft ook een controlebeeld met oogschil/oogrand/wimpers gekleurd."""
import numpy as np; from PIL import Image; from v3_basis import *; import r2_meet as M
V=[m[0] for m in M.ms]; F=M.F
def rand(V,k,H=900):
    c=(V[k].min(0)+V[k].max(0))/2; B0=np.concatenate([V[0],V[3],V[4]])@NAARDNA; f=np.concatenate([F[0],F[3]+24049,F[4]+24819]); cb=c@NAARDNA; box=(cb[0],cb[2],5.0); Z1,_=T.ortho(B0,f[:len(F[0])],0,box,H); Z2,_=T.ortho(B0,f[len(F[0]):],0,box,H); m=(Z2>Z1)&(Z2>-1e8); u=[]
    for dy in(-1,1): n=np.roll(m,dy,0); y=n&~m; u.append((Z1-Z2)[y&(Z2>-1e8)&(Z1>-1e8)]*10)
    return np.concatenate(u),m
for k,z in((4,"rechts"),(3,"links")):
    b,m=rand(V,k); sp=M.speling(V,k); print(z,"lidrand voor oogbol: mediaan %.2f 5%% %.2f min %.2f mm, <0,1 mm op %.0f%% | huidpunten in de oogbol %d, kleinste speling %.2f mm | opening %.2f mm | zichtbaar %s mm2"%(np.median(b),np.percentile(b,5),b.min(),(b<.1).mean()*100,(sp<0).sum(),sp.min(),M.opening(V,k)[2],[round(M.zicht(V,k,g)[0].sum()*(50/900)**2,1) for g in(0,30,-30)]))
kleur={0:None,3:(1,1,1),4:(1,1,1),5:(.4,.6,1),6:(1,.45,.2),7:(.3,1,.3),8:(1,.5,.7)}; rij=[]
W=np.concatenate(V)@NAARDNA
for g in(0,30,-30):
    uit=None
    for kk in((0,3,4,8),(0,3,4,8,5,7,6)):
        f=np.concatenate([F[k]+OFF[k] for k in kk]); lab=np.concatenate([np.full(len(F[k]),k) for k in kk]); Z,NN=T.ortho(W,f,g,((np.array([0,-11,170])@T.assen(g).T)[0],170.2,11),900); beeld=T.grijs(Z,NN)[0].astype(float)
        if len(kk)>4:
            for k in(5,7,6): Zk,_=T.ortho(W,F[k]+OFF[k],g,((np.array([0,-11,170])@T.assen(g).T)[0],170.2,11),900); m=(Zk>=Z-1e-6)&(Zk>-1e8); beeld[m]*=np.array(kleur[k])
        uit=beeld if uit is None else np.concatenate([uit,beeld],0)
    rij.append(uit)
Image.fromarray(np.concatenate(rij,1).clip(0,255).astype(np.uint8)).save(T3+r"\controle_ogen.png")
