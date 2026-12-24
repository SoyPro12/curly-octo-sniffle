"""Neutrale mesh met Epics rig: afstand tot het doel, en wegschrijven als OBJ. Daarna de oogsluiting nog eens met de punten uit Unreal zelf."""
import numpy as np, v3_render as Q, r2_meet as M, dna; from v3_basis import *; import v3_vergelijk_unreal as U
q=v(T3+r"\b_epic_herladen.obj"); D=np.loadtxt(V3+r"\doel_ogen.txt"); D=D*(1 if abs(D).max()>10 else 100); e=np.linalg.norm(q-D,axis=1)*10
for k,n in enumerate("huid tanden speeksel oogbol_l oogbol_r oogschil wimpers oogrand traanheuvel".split()): x=e[OFF[k]:OFF[k+1]]; print("%-12s mediaan %.4f 95%% %.4f max %.4f mm"%(n,np.median(x),np.percentile(x,95),x.max()))
p=terug(q)[:24049]/100; i=0
with open(V3+r"\MHC_tripo_v1_v3_epic_teruggelezen.obj","w") as f:
    f.write("# Neutrale huid met Epics rig, vers van schijf gelezen uit /Game/Proef/MHC_tripo_v1_v3, teruggedraaid naar de stand van MHC_tripo_v1_huid_v3.obj\n")
    for l in open(V3+r"\MHC_tripo_v1_huid_v3.obj"):
        if l[0]=="#": continue
        if l[:2]=="v ": f.write("v %.6f %.6f %.6f\n"%tuple(p[i])); i+=1
        else: f.write(l)
print("OBJ punten",i,"grootste verschil met MHC_tripo_v1_huid_v3.obj %.4f mm"%(np.linalg.norm(p-v(V3+r"\MHC_tripo_v1_huid_v3.obj")/100,axis=1).max()*1000))
for n in Q.STANDEN:
    P=np.concatenate(U.r.pose(Q.STANDEN[n],U.m)); P[U.j[U.ok]]=U.u(n)[U.ok]; P=terug(P@NAARDNA)@NAARDNA.T; V=[P[OFF[k]:OFF[k+1]] for k in range(9)]
    print("%-24s Unreal-punten: %s"%(n,"; ".join("%s iris %.2f mm, zichtbaar recht/30/-30 %s mm2"%(z,M.opening(V,k)[2],[round(M.zicht(V,k,g)[0].sum()*(50/900)**2,2) for g in(0,30,-30)]) for k,z in((4,"rechts"),(3,"links")))))
