"""Afstand per punt van het van schijf teruggelezen personage tot de OBJ, na terugdraaien van de starre verplaatsing. Schrijft de neutrale mesh als OBJ met UV's."""
import numpy as np, sys
B=r"C:\Users\Gebruiker\Claude projects\LV01-personage\metahuman\tripo_v1"; T=B+r"\v2\tussenstappen"; v=lambda p:np.array([l.split()[1:4] for l in open(p) if l[:2]=="v "],float)*100
st=np.load(T+r"\stand.npz"); R,t=st["R"],st["t"]; ruw=v(B+r"\tussenstappen\mh_ruw.obj"); doel=v(B+r"\v2\MHC_tripo_v1_huid_v2.obj")
def meet(n,q):
    q=(q-t)@R; e=np.linalg.norm(q[:24049]-doel,axis=1)*10; k=e.argmax(); print("%s huid: mediaan %.5f 95%% %.5f max %.5f mm bij x %.2f y %.2f z %.2f cm"%(n,np.median(e),np.percentile(e,95),e.max(),*doel[k]))
    for o,a,m in(("tanden",24049,4246),("speeksel",28295,660),("oogbol_l",28955,770),("oogbol_r",29725,770),("oogschil",30495,552),("wimpers",31047,2144),("oogrand",33191,268),("traanheuvel",33459,386)): e=np.linalg.norm(q[a:a+m]-ruw[a:a+m],axis=1)*10; print("   %-12s t.o.v. v1: mediaan %.3f 95%% %.3f max %.3f mm"%(o,np.median(e),np.percentile(e,95),e.max()))
    return q
for n in("x_star","d_herladen"): q=meet(n,v(T+"\\"+n+".obj"))
r=[l for l in open(B+r"\v2\MHC_tripo_v1_huid_v2.obj")]; i=0
with open(B+r"\v2\MHC_tripo_v1_v2_teruggelezen.obj","w") as f:
    f.write("# Neutrale huid, teruggelezen uit /Game/Proef/MHC_tripo_v1_v2, teruggedraaid naar de stand van MHC_tripo_v1_huid_v2.obj\n")
    for l in r:
        if l[0]=="#": continue
        if l[:2]=="v ": f.write("v %.6f %.6f %.6f\n"%tuple(q[i]/100)); i+=1
        else: f.write(l)
print("geschreven punten",i)
