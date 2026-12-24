"""r4_render.py <stand>: drie aanzichten 2000 x 2000 (zelfde camera, licht en uitsnede als de beelden van v1) + rek per zone. Grijs, zonder textuur; wimpers en doorzichtige hulpdelen niet getekend."""
import sys, contextlib, io
with contextlib.redirect_stdout(io.StringIO()): from r2_meet import *
from PIL import Image
STANDEN={"neutraal":{},"ogen_dicht":BL(1,eyeLowerLidUp=1),"mond_open_aa":{"jawOpen":.6},"wenkbrauwen_omlaag":BL(0,browDown=1),"rustuitdrukking":BL(.38,browDown=.3)}
def main():
    n=sys.argv[1]; c=STANDEN[n]; V=s.pose(c,ms); I=T.laad(T.TUS+r"\invoer_tripo_v1.obj")[0]; top=I[:,2].max(); W=np.concatenate(V)@NAARDNA; f=np.concatenate([F[k]+OFF[k] for k in(0,1,3,4,8)])
    for w,g in(("voor",0),("profiel_rechts",90),("driekwart_rechts",30)):
        m=I[:,2]>top-26; x=(I[m]@T.assen(g).T)[:,0]; box=(0.0 if g==0 else (x.min()+x.max())/2,top-15,32.4); Image.fromarray(T.grijs(*T.ortho(W,f,g,box))[0]).save(B+f"\\v2\\{n}_{w}.png")
    for g,w,box in((0,"ogen",(0,170,13)),(90,"oor",None),(0,"mond",(0,162.5,12))):
        if box is None: q=V[0]@NAARDNA; e=q[(q[:,0]<-7.6)&(q[:,2]>165)&(q[:,2]<174)]@T.assen(90).T; box=((e[:,0].min()+e[:,0].max())/2,169.5,12)
        Image.fromarray(T.grijs(*T.ortho(W,f,g,box,900))[0]).save(TT+f"\\detail_{n}_{w}.png")
    r=[n+" "+str({a:b for a,b in c.items() if b})]
    def rek(M,P):
        q=M[0][0]; f=F[0]; e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0); l0=np.linalg.norm(q[e[:,0]]-q[e[:,1]],axis=1); l=np.linalg.norm(P[e[:,0]]-P[e[:,1]],axis=1)/np.maximum(l0,1e-6)
        nr=lambda X:np.cross(X[f[:,1]]-X[f[:,0]],X[f[:,2]]-X[f[:,0]]); a,b=nr(q),nr(P); om=(a*b).sum(1)<0; return e,l,l0,om
    E,l,l0,om=rek(ms,V[0]); VA=arch.pose(c,A); EA,lA,_,omA=rek(A,VA[0]); q=N[:24049]; h=q[E[:,0]]; z=lambda P:{"oor rechts":(P[:,0]<-7.4)&(P[:,1]>165)&(P[:,1]<174),"mondhoeken":(np.abs(np.abs(P[:,0])-2.9)<1)&(np.abs(P[:,1]-162.6)<1.3)&(P[:,2]>8),"hals":(P[:,1]<157),"oogleden":(np.abs(np.abs(P[:,0])-3)<2)&(np.abs(P[:,1]-170)<1.5)&(P[:,2]>9)}
    fz=z(q[F[0][:,0]])
    for k,m in z(h).items(): r.append("   %-11s rek ons 1%% %.2f 99%% %.2f max %.2f (langste rand %.2f mm) | zelfde punten op archetype 99%% %.2f max %.2f | omgeklapte vlakken ons %d, archetype %d"%(k,np.percentile(l[m],1),np.percentile(l[m],99),l[m].max(),(l*l0)[m].max()*10,np.percentile(lA[m],99),lA[m].max(),om[fz[k]].sum(),omA[fz[k]].sum()))
    for k,zz in((4,"rechts"),(3,"links")): r.append("   oog %s: opening %.2f mm, zichtbare oogbol recht/30/-30: %s mm2"%(zz,opening(V,k)[2],[round(zicht(V,k,g)[0].sum()*(50/900)**2,1) for g in(0,30,-30)]))
    open(TT+f"\\meting_{n}.txt","w").write("\n".join(r)+"\n")
if __name__=="__main__": main()
