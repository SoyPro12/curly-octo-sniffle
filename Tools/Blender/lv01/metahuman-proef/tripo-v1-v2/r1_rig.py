"""Past de archetyperig aan op ons hoofd (lokale benadering): gewrichten verplaatst met een RBF-vervorming archetype -> ons hoofd (huid, tanden, ogen).
Schrijft rig_v2.npz (gewrichten) voor r2_standen.py. Punten in de stand van het OBJ (cm)."""
import sys, numpy as np; from rig import *
sys.path.insert(0,r"C:\Users\Gebruiker\Claude projects\LV01-personage\unreal\MHProef\Tools\tripo_v1"); import teken as T
B=T.UIT; TT=B+r"\v2\tussenstappen"; NAARDNA=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)   # Blender (x,y,z) -> DNA (x, z, -y)
v=lambda p:np.array([l.split()[1:4] for l in open(p) if l[:2]=="v "],float)*100
def ons():
    r=v(B+r"\tussenstappen\mh_ruw.obj"); r[:24049]=v(B+r"\v2\MHC_tripo_v1_huid_v2.obj"); return r
OFF=np.cumsum([0,24049,4246,660,770,770,552,2144,268,386])
def bouw():
    s=Rig(); d=s.d; N=ons()@NAARDNA.T; A=np.concatenate([d["M"][k]["V"] for k in range(9)]); rng=np.random.default_rng(1)
    kies=np.concatenate([rng.choice(24049,1700,replace=False),24049+rng.choice(4246,250,replace=False),rng.choice(np.arange(OFF[3],OFF[5]),200,replace=False)])
    # extra dicht rond ogen en mond
    h=A[:24049]; oog=np.where((np.abs(np.abs(h[:,0])-3)<2)&(np.abs(h[:,1]-149.2)<1.6)&(h[:,2]>6))[0]; mond=np.where((np.abs(h[:,0])<3.5)&(np.abs(h[:,1]-142.6)<1.6)&(h[:,2]>8))[0]
    kies=np.unique(np.concatenate([kies,rng.choice(oog,500,replace=False),rng.choice(mond,300,replace=False)])); P,Q=A[kies],N[kies]
    P,u=np.unique(P.round(5),axis=0,return_index=True); Q=Q[u]; n=len(P); K=np.linalg.norm(P[:,None]-P[None],axis=2); C=np.c_[np.ones(n),P]; M=np.block([[K,C],[C.T,np.zeros((4,4))]]); X=np.linalg.solve(M,np.r_[Q,np.zeros((4,3))])
    warp=lambda p:np.linalg.norm(p[:,None]-P[None],axis=2)@X[:n]+np.c_[np.ones(len(p)),p]@X[n:]
    e=np.linalg.norm(warp(h[::7])-N[:24049:7],axis=1)*10; print("vervorming op huid: mediaan %.2f 95%% %.2f mm"%(np.median(e),np.percentile(e,95)))
    W=warp(s.Wt); 
    for z,o in((3,"_L_"),(4,"_R_")):   # alles wat in het archetype op het oogmiddelpunt draait, precies op ons oogmiddelpunt
        ca=(A[OFF[z]:OFF[z+1]].min(0)+A[OFF[z]:OFF[z+1]].max(0))/2; cn=(N[OFF[z]:OFF[z+1]].min(0)+N[OFF[z]:OFF[z+1]].max(0))/2; j0=d["gewricht"].index("FACIAL"+o+"Eye"); g=np.linalg.norm(s.Wt-s.Wt[j0],axis=1)<.02; W[g]=cn+(s.Wt[j0]-ca); print("oog",o,"gewrichten op middelpunt",g.sum(),"midden archetype",ca.round(2),"ons",cn.round(2),"straal",round(np.ptp(A[OFF[z]:OFF[z+1],0])/2,3),round(np.ptp(N[OFF[z]:OFF[z+1],0])/2,3))
    s.zet_gewrichten(W); return s,N
if __name__=="__main__":
    s,N=bouw(); ms=[(N[OFF[k]:OFF[k+1]],k) for k in range(9)]; r=s.pose({},ms); print("rust blijft rust: %.5f cm"%max(np.abs(a-b[0]).max() for a,b in zip(r,ms)))
    P={"rust":{},"dicht":{"eyeBlinkL":1,"eyeBlinkR":1},"aa":{"jawOpen":.6},"wenkbrauw":{"browDownL":1,"browDownR":1},"half":{"eyeBlinkL":.4,"eyeBlinkR":.4}}; from PIL import Image
    F=[s.driehoeken(k) for k in(0,1,3,4)]; rij=[]
    for n,c in P.items():
        q=s.pose(c,[ms[k] for k in(0,1,3,4)]); V=np.concatenate(q)@NAARDNA; o=np.cumsum([0]+[len(a) for a in q]); f=np.concatenate([a+b for a,b in zip(F,o)])
        rij.append(np.concatenate([T.grijs(*T.ortho(V,f,0,(0,166,30),700))[0],T.grijs(*T.ortho(V,f,0,(0,168.3,13),700))[0]],0))
    Image.fromarray(np.concatenate(rij,1)).save(TT+r"\proef_standen.png")
    print("dicht:",[k for k in s.naam if "eye" in k][:40])
