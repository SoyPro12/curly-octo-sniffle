"""Deel 1: afstand van het van schijf teruggelezen personage tot doel_ogen.txt, iris, kijkrichting, en of oogschil, oogrand en wimpers mee zijn."""
import numpy as np; import dna
class K:   # dichtste punt zonder scipy
    def __init__(s,P): s.P=P
    def query(s,Q):
        r=[((Q[a:a+400,None]-s.P[None])**2).sum(2) for a in range(0,len(Q),400)]; return np.concatenate([np.sqrt(x.min(1)) for x in r]),np.concatenate([x.argmin(1) for x in r])
B=r"C:\Users\Gebruiker\Claude projects\LV01-personage\metahuman\tripo_v1"
v=lambda p:np.array([l.split()[1:4] for l in open(p) if l[:2]=="v "],float)*100
DEEL=dict(huid=(0,24049),tanden=(24049,4246),speeksel=(28295,660),oogbol_l=(28955,770),oogbol_r=(29725,770),oogschil=(30495,552),wimpers=(31047,2144),oogrand=(33191,268),traanheuvel=(33459,386))
st=np.load(B+r"\v2\tussenstappen\stand.npz"); R,t=st["R"],st["t"]; terug=lambda q:(q-t)@R
if __name__=="__main__":
    q=v(B+r"\v3\tussenstappen\a_herladen.obj"); D=np.loadtxt(B+r"\v3\doel_ogen.txt"); w=v(B+r"\v2\tussenstappen\d_herladen.obj"); e=np.linalg.norm(q-D,axis=1)*10
    for n,(a,m) in DEEL.items():
        x=e[a:a+m]; k=a+x.argmax(); print("%-12s tot doel: mediaan %.4f 95%% %.4f max %.4f mm (punt %d op %s cm)"%(n,np.median(x),np.percentile(x,95),x.max(),k,terug(q[k:k+1])[0].round(2)))
    d=dna.lees(); q,w,D=terug(q),terug(w),terug(D); A=np.concatenate([d["M"][k]["V"] for k in range(9)])[:,[0,2,1]]*[1,-1,1]
    def iris(X,k,a): u=d["M"][k]["uv"]; l=d["M"][k]["lay"]; i=np.linalg.norm(u[l[:,1]]-.5,axis=1).argmin(); return X[a+l[i,0]]
    for naam,X in(("v2",w),("v3",q),("doel",D)):
        I=[]; C=[]; g=[]
        for k,a in((3,28955),(4,29725)): o=X[a:a+770]; c=(o.min(0)+o.max(0))/2; i=iris(X,k,a); z=(i-c)/np.linalg.norm(i-c); I.append(i); C.append(c); g.append("omhoog %.2f, naar buiten %.2f gr"%(np.degrees(np.arcsin(z[2])),np.degrees(np.arctan2(z[0]*(1 if k==3 else -1),-z[1]))))
        print(naam,"iris-iris %.2f mm, oogbolmiddens %.2f mm, links %s, rechts %s"%(np.linalg.norm(I[0]-I[1])*10,np.linalg.norm(C[0]-C[1])*10,*g))
    # aanligging: afstand van oogrand/wimperwortel/schil tot huid resp. oogbol, vergeleken met v2 en het archetype
    for naam,X in(("archetype",A),("v2",w),("v3",q)):
        h=K(X[:24049]); o=K(X[28955:30495]); s=X[30495:31047]; r=X[33191:33459]; y=X[31047:33191]
        dw=h.query(y)[0]*10; dr=h.query(r)[0]*10; ds=o.query(s)[0]*10
        print("%-9s oogrand tot huid: mediaan %.2f 95%% %.2f max %.2f | wimpers dichtste kwart tot huid: mediaan %.2f max %.2f | schil tot oogbol: mediaan %.2f max %.2f mm"%(naam,np.median(dr),np.percentile(dr,95),dr.max(),np.median(np.sort(dw)[:536]),np.sort(dw)[535],np.median(ds),ds.max()))
