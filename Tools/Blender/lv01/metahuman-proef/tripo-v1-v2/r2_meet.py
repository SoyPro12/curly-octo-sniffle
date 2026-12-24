"""Metingen op de lokale proefrig: irisafstand, speling oogbol/lid, sluiting, lidstand, rek per zone."""
import numpy as np; from r1_rig import *
s,N=bouw(); d=s.d; ms=[(N[OFF[k]:OFF[k+1]],k) for k in range(9)]; F=[s.driehoeken(k) for k in range(9)]; A=[(d["M"][k]["V"],k) for k in range(9)]; arch=Rig(d)
def iris(V,k): u=d["M"][k]["uv"]; l=d["M"][k]["lay"]; i=np.linalg.norm(u[l[:,1]]-.5,axis=1).argmin(); return V[k][l[i,0]],u[l[i,1]]
for n,M in(("ons",ms),("archetype",A)):
    V=[m[0] for m in M]; a,ua=iris(V,3); b,ub=iris(V,4); ca,cb=[(V[k].min(0)+V[k].max(0))/2 for k in(3,4)]; print(n,"iris-iris %.1f mm (horizontaal %.1f), oogbolmiddens %.1f mm, uv"%(np.linalg.norm(a-b)*10,abs(a[0]-b[0])*10,np.linalg.norm(ca-cb)*10),ua.round(2),"kijkrichting l/r",((a-ca)/np.linalg.norm(a-ca)).round(2),((b-cb)/np.linalg.norm(b-cb)).round(2))
def speling(V,k):
    """huidpunten vlak voor de oogbol: straalafstand min oogbolstraal in die richting (mm); negatief = in de oogbol"""
    E=V[k]; c=(E.min(0)+E.max(0))/2; e=E-c; re=np.linalg.norm(e,axis=1); ue=e/re[:,None]; h=V[0]-c; r=np.linalg.norm(h,axis=1); m=(r<1.9)&(h[:,2]>.25); u=h[m]/r[m,None]; D=u@ue.T; j=np.argsort(-D,1)[:,:4]; w=1/(1e-4+1-np.take_along_axis(D,j,1)); R=(re[j]*w).sum(1)/w.sum(1); return (r[m]-R)*10
def zicht(V,k,g=0,H=900):
    """beeld ingezoomd op oog k: masker van zichtbare oogbol"""
    c=(V[k].min(0)+V[k].max(0))/2; ax=T.assen(g); B0=np.concatenate([V[0],V[3],V[4]])@NAARDNA; f=np.concatenate([F[0],F[3]+24049,F[4]+24819]); cb=c@NAARDNA; box=((ax@cb)[0],cb[2],5.0)
    Z1,_=T.ortho(B0,f[:len(F[0])],g,box,H); Z2,_=T.ortho(B0,f[len(F[0]):],g,box,H); return (Z2>Z1)&(Z2>-1e8),box,H
def opening(V,k):
    m,box,H=zicht(V,k); x=iris(V,k)[0][0]; px=int((x-box[0])/5*H+H/2); y=np.where(m[:,px-3:px+4].any(1))[0]; return (0,0,0) if len(y)==0 else (box[1]+(H/2-y[0])/H*5,box[1]+(H/2-y[-1])/H*5,(y[-1]-y[0]+1)/H*50)
def rapport(c,naam,S=s,M=ms):
    V=S.pose(c,M); t=[]
    for k,z in((4,"rechts"),(3,"links")):
        sp=speling(V,k); o=opening(V,k); t.append("%s open %.2f mm (rand boven %.2f onder %.2f cm), speling min %.2f mm, %d/%d punten in de oogbol, zichtbaar opp %s mm2"%(z,o[2],o[0],o[1],sp.min(),(sp<-.05).sum(),len(sp),[round(zicht(V,k,g)[0].sum()*(50/900)**2,1) for g in(0,30,-30)]))
    print(naam,c); [print("   ",x) for x in t]; return V
BL=lambda x,**k:{**{"eyeBlink"+z:x for z in"LR"},**{a+z:w for a,w in k.items() for z in"LR"}}
if __name__=="__main__":
    rapport({},"neutraal"); rapport({},"neutraal archetype",arch,A)
    rapport(BL(1),"dicht archetype",arch,A)
    for c in(BL(1),BL(1,eyeLidPress=1),BL(1,eyeLowerLidUp=.5),BL(1,eyeLidPress=.5,eyeSquintInner=.3)): rapport(c,"dicht")
    for b in(.2,.3,.4,.5): rapport(BL(b,browDown=.3),"rust")
