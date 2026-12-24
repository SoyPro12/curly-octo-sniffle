"""v3_render.py <rig> <stand>: rig = proef (proefrig opnieuw gebouwd op v3) of epic (Epics DNA). Zelfde camera's, licht en uitsnede als r4_render.py, plus iris en pupil op de oogbollen."""
import sys, contextlib, io
from v3_basis import *; import r2_meet as M, r4_render as Q, dna
from PIL import Image
LR=lambda **k:{a+z:w for a,w in k.items() for z in"LR"}; VIER=lambda n,w:{n+z:w for z in("UL","UR","DL","DR")}
STANDEN={"neutraal":{},"ogen_dicht_alleen_blink":LR(eyeBlink=1),"ogen_dicht":LR(eyeBlink=1,eyeLowerLidUp=1),"mond_open_aa":{"jawOpen":.6},"wenkbrauwen_omlaag":LR(browDown=1),"rustuitdrukking":LR(eyeBlink=.38,browDown=.3),
 "glimlach":LR(mouthCornerPull=1,mouthStretch=.2,eyeCheekRaise=.5),"oo":{**VIER("mouthFunnel",.5),**VIER("mouthLipsPurse",.8),"jawOpen":.12},"kijkt_links":LR(eyeLookLeft=1)}
class RigE(Rig):
    """Rig.py, met het aantal besturingen uit de DNA zelf en met blendshapes. Kanaal = besturing; hoort bij mesh volgens mesh_bs."""
    def gedrag(s,c):
        d=s.d; pr,pk,pv=d["psd"]; m=max(len(d["raw"])+d["psd_n"],d["kol"],826); x=np.zeros(m)
        for k,w in c.items(): x[s.naam[k]]=w
        u=np.unique(pr); p=np.ones(m); np.multiply.at(p,pr,x[pk]*pv); x[u]=np.clip(p[u],0,1); return x
    def pose(s,c,meshes):
        x=s.gedrag(c); lod,inn,uit=s.d["bsk"]; kan=np.zeros(max(len(s.d["bskanaal"]),1))
        if len(inn): kan[uit]=x[inn]
        nieuw=[]
        for V,k in meshes:
            V=V.copy()
            for D,idx,ch in s.d["M"][k]["bs"]:
                if ch<len(kan) and kan[ch]: V[idx]+=D*kan[ch]
            nieuw.append((V,k))
        return super().pose(c,nieuw)
def laad(naam,pad=None):
    """-> pose-functie c -> 9 onderdelen in DNA-assen, stand van de OBJ"""
    if naam=="proef": return lambda c:M.s.pose(c,M.ms)
    d=dna.lees(pad or V3+r"\MHC_tripo_v1_v3_Head.dna"); r=RigE(d); m=[(d["M"][k]["V"],k) for k in range(9)]
    for k in range(5): assert np.array_equal(np.asarray(r.driehoeken(k)),M.F[k]),"andere vlakken in deel %d"%k
    return lambda c:[terug(p@NAARDNA)@NAARDNA.T for p in r.pose(c,m)]
ACHT=(0,1,3,4,8); FA=np.concatenate([M.F[k]+OFF[k] for k in ACHT]); REST=[m[0] for m in M.ms]
def iris_attr():
    """per punt een richting waarvan de z-as de kijkas in rust is; de kleur volgt uit de hoek daarmee"""
    A=np.tile([1.,0,0],(OFF[-1],1))
    for k in(3,4):
        X=REST[k]; c=(X.min(0)+X.max(0))/2; z=M.iris(REST,k)[0]-c; z/=np.linalg.norm(z); x=np.cross([0,1,0],z); x/=np.linalg.norm(x); y=np.cross(z,x); e=X-c; A[OFF[k]:OFF[k+1]]=(e/np.linalg.norm(e,axis=1,keepdims=True))@np.stack([x,y,z],1)
    return A
ATTR=iris_attr()
def beeld(W,g,box,H=2000):
    Z,NN=T.ortho(W,FA,g,box,H); im=T.grijs(Z,NN)[0].astype(float); fo=np.concatenate([M.F[k]+OFF[k] for k in(3,4)]); p=W@T.assen(g).T; cx,cz,sz=box
    Zo,Ao=T.raster(np.stack([(p[:,0]-cx)/sz*H+H/2,H/2-(p[:,1]-cz)/sz*H,p[:,2]],1)[fo],ATTR[fo],H); zicht=(Zo>=Z-1e-6)&(Zo>-1e8); h=np.degrees(np.arccos(np.clip(Ao[...,2],-1,1)))
    im[zicht]=im[zicht]*1.15; im[zicht&(h<29)]*=np.array([.38,.27,.18]); im[zicht&(h>27)&(h<29)]*=.5; im[zicht&(h<11)]*=.12   # iris 10,9 mm, pupil ca. 4 mm
    return Image.fromarray(im.clip(0,255).astype(np.uint8))
def blik(V):
    u=[]
    for k in(3,4):
        c=(V[k].min(0)+V[k].max(0))/2; z=M.iris(V,k)[0]-c; z/=np.linalg.norm(z); u.append("%s %.1f gr naar zijn links, %.1f omhoog"%("links" if k==3 else "rechts",np.degrees(np.arctan2(z[0],z[2])),np.degrees(np.arcsin(z[1]))))
    return "; ".join(u)
def meet(n,c,V,V0,arch):
    r=[n+" "+str(c)]; F0=M.F[0]
    def rek(q,P):
        e=np.unique(np.sort(np.concatenate([F0[:,[0,1]],F0[:,[1,2]],F0[:,[2,0]]]),1),axis=0); l0=np.linalg.norm(q[e[:,0]]-q[e[:,1]],axis=1); l=np.linalg.norm(P[e[:,0]]-P[e[:,1]],axis=1)/np.maximum(l0,1e-6)
        nr=lambda X:np.cross(X[F0[:,1]]-X[F0[:,0]],X[F0[:,2]]-X[F0[:,0]]); return e,l,l0,(nr(q)*nr(P)).sum(1)<0
    E,l,l0,om=rek(V0[0],V[0]); _,lA,_,oA=rek(M.A[0][0],arch); q=V0[0]
    z=lambda P:{"oor rechts":(P[:,0]<-7.4)&(P[:,1]>165)&(P[:,1]<174),"mondhoeken":(np.abs(np.abs(P[:,0])-2.9)<1)&(np.abs(P[:,1]-162.6)<1.3)&(P[:,2]>8),"hals":P[:,1]<157,"oogleden":(np.abs(np.abs(P[:,0])-3)<2)&(np.abs(P[:,1]-170)<1.5)&(P[:,2]>9)}
    fz=z(q[F0[:,0]])
    for k,m in z(q[E[:,0]]).items(): r.append("   %-11s rek 1%% %.2f 99%% %.2f max %.2f, langste rand %.2f mm | Epics standaardhoofd 99%% %.2f max %.2f | omgeklapt %d, standaardhoofd %d"%(k,np.percentile(l[m],1),np.percentile(l[m],99),l[m].max(),(l*l0)[m].max()*10,np.percentile(lA[m],99),lA[m].max(),om[fz[k]].sum(),oA[fz[k]].sum()))
    for k,zz in((4,"rechts"),(3,"links")):
        m,box,H=M.zicht(V,k); sp=m.any(0); y=[(np.where(m[:,i])[0].ptp()+1 if hasattr(np.ndarray,"ptp") else np.ptp(np.where(m[:,i])[0])+1) for i in np.where(sp)[0]]
        r.append("   oog %-6s spleet bij iris %.2f mm, grootste spleet %.2f mm, zichtbare oogbol recht/30/-30: %s mm2"%(zz,M.opening(V,k)[2],max(y,default=0)*50/H,[round(M.zicht(V,k,g)[0].sum()*(50/900)**2,1) for g in(0,30,-30)]))
    a=V[0]@NAARDNA; r.append("   blik: "+blik(V)); return "\n".join(r)
def main(rig,n,pad=None):
    c=STANDEN[n]; f=laad(rig,pad); V=f(c); V0=f({}); W=np.concatenate(V)@NAARDNA; map_=V3 if rig=="epic" else T3; vz="" if rig=="epic" else "proefrig_"
    open(T3+f"\\meting_{rig}_{n}.txt","w").write(meet(n,c,V,V0,M.arch.pose(c,M.A)[0])+"\n")
    I=T.laad(T.TUS+r"\invoer_tripo_v1.obj")[0]; top=I[:,2].max(); m=I[:,2]>top-26
    for w,g in(("voor",0),("profiel_rechts",90),("driekwart_rechts",30)): x=(I[m]@T.assen(g).T)[:,0]; beeld(W,g,(0.0 if g==0 else (x.min()+x.max())/2,top-15,32.4)).save(map_+f"\\{vz}{n}_{w}.png")
    for w,box in(("ogen",(0,170,13)),("mond",(0,162.5,12))): beeld(W,0,box,900).save(T3+f"\\detail_{rig}_{n}_{w}.png")
if __name__=="__main__": [main(sys.argv[1],n) for n in sys.argv[2:]]
