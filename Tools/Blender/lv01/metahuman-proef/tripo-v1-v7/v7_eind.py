"""Afstand van MHC_tripo_v1_v7 (teruggelezen uit MetaHuman) tot doel_mond_hals_v3.txt, per deel, en a_direct (na het zetten) tegen a_heropend (na bewaren en opnieuw openen).
Schrijft MHC_tripo_v1_huid_v7_terug.obj: de teruggelezen huid, teruggedraaid naar de stand van de vaste huid-OBJ's (m), met de driehoeken van het personage."""
from v7_basis import *
D7=np.loadtxt(V7+r"\doel_mond_hals_v3.txt"); st=lambda e:"mediaan %.5f 95%% %.5f max %.5f mm"%(np.median(e),np.percentile(e,95),e.max()); af=lambda x,y:np.linalg.norm(x-y,axis=1)*10
d=v(T7+r"\a_direct.obj"); P=T7+r"\a_heropend.obj"; h=v(P) if os.path.exists(P) else None; print("punten",len(d),"doel",len(D7)); assert len(d)==len(D7)==33845
if h is not None: print("direct tegen opnieuw geopend: max %.5f mm"%af(h,d).max())
e=af(d,D7); e2=af(h,D7) if h is not None else None
for k,n in enumerate(DEEL): s=slice(OFF[k],OFF[k+1]); print("%-12s %6d punten tot doel: %s%s"%(n,OFF[k+1]-OFF[k],st(e[s]),"" if e2 is None else " | heropend max %.5f"%e2[s].max()))
vr=np.where(af(D7,D6p)[:NH]>1e-4)[0]; r=ONDER
print("verschoven halspunten (%d): %s"%(len(vr),st(e[vr]))); print("mond (%d): %s"%(len(MOND),st(e[MOND]))); print("onderrand (%d): %s"%(len(r),st(e[r]))); print("huidpunten verder dan 0,05 mm van het doel:",int((e[:NH]>.05).sum()))
print("ter vergelijking, teruggelezen v7 tot doel v6: huid max %.4f mm (gevraagd %.4f)"%(af(d,D6p)[:NH].max(),af(D7,D6p)[:NH].max()))
f=np.array([l.split()[1:4] for l in open(T7+r"\a_direct.obj") if l[:2]=="f "],int); fh=f[(f<=NH).all(1)]; q=terug(d)[:NH]/100
with open(V7+r"\MHC_tripo_v1_huid_v7_terug.obj","w") as o:
    o.write("# Neutrale huid, teruggelezen uit /Game/Proef/MHC_tripo_v1_v7 (zonder rig), teruggedraaid naar de stand van de vaste huid-OBJ's, in meter\no MH_huid\n"); o.writelines("v %.8f %.8f %.8f\n"%tuple(p) for p in q); o.writelines("f %d %d %d\n"%tuple(t) for t in fh)
c=v(V7+r"\MHC_tripo_v1_huid_v7_terug.obj"); print("huid-OBJ: %d punten, %d driehoeken; tegen het doel in dezelfde stand max %.5f mm"%(len(c),len(fh),af(c,terug(D7)[:NH]).max()))
g3=np.array([[int(x.split("/")[0]) for x in l.split()[1:4]] for l in open(V3+r"\MHC_tripo_v1_v3_epic_teruggelezen.obj") if l[:2]=="f "]); print("driehoeken gelijk aan die van de teruggelezen v3:",{tuple(sorted(t)) for t in fh}=={tuple(sorted(t)) for t in g3})
