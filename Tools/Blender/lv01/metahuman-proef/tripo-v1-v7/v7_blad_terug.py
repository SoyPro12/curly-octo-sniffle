"""metahuman_terug.png: v7 zoals teruggelezen uit MetaHuman naast het doel (hoofd, hals en mond dichtbij), met rechts de afstand per punt. Zonder Unreal."""
from v7_basis import *; from concurrent.futures import ProcessPoolExecutor
MAXMM=.01; H=900
def taak(t):
    w,mid,g,maat=t; sys.path.insert(0,r"C:\Users\Gebruiker\Claude projects\LV01-personage\unreal\MHProef\Tools\tripo_v1"); import teken as T
    D7=np.loadtxt(V7+r"\doel_mond_hals_v3.txt"); d=v(T7+r"\a_direct.obj"); f=np.load(T5+r"\vlakken.npy"); P=terug(d if w=="terug" else D7); A=T.assen(g); q=np.array(mid)@A.T; box=(q[0],q[1],maat)
    if w!="afstand": return T.grijs(*T.ortho(P,f,g,box,H))[0]
    e=np.linalg.norm(d-D7,axis=1)*10; p=P@A.T; Z,_=T.ortho(P,f,g,box,H); i3=np.repeat(e[:,None]/MAXMM,3,1); i3[:,2]=1.; n=np.linalg.norm(i3,axis=1,keepdims=True); Z,N=T.raster(np.stack([(p[:,0]-box[0])/maat*H+H/2,H/2-(p[:,1]-box[1])/maat*H,p[:,2]],1)[f],(i3/n)[f],H)
    x=np.where(Z>-1e8,N[...,0]/np.maximum(N[...,2],1e-6),0).clip(0,1)[...,None]; im=np.array([225,232,240.])*(1-x)+np.array([200,30,30.])*x; im[Z<=-1e8]=(41,41,43); return im.astype(np.uint8)
if __name__=="__main__":
    from PIL import Image,ImageDraw,ImageFont; ft=lambda n:ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf",n); D7=np.loadtxt(V7+r"\doel_mond_hals_v3.txt"); P=terug(D7); d=v(T7+r"\a_direct.obj"); e=np.linalg.norm(d-D7,axis=1)*10
    m=P[MOND].mean(0); h=(P[:NH].min(0)+P[:NH].max(0))/2; RY=[("hoofd, van voor",tuple(h),0,38.),("hals, van voor",(.3,-5,153.),0,17.),("hals, driekwart",(-1,-5,152.),30,17.),("mond, van voor",tuple(m),0,9.),("mond, driekwart",tuple(m),35,9.)]
    ta=[(w,c,g,s) for _,c,g,s in RY for w in("doel","terug","afstand")]
    with ProcessPoolExecutor(8) as p: B_=list(p.map(taak,ta))
    s=620; b=Image.new("RGB",(3*(s+8)+8,len(RY)*(s+42)+118),(24,24,26)); t=ImageDraw.Draw(b); t.text((14,10),"Hoofd LV01 v7: teruggelezen uit MetaHuman naast het doel",font=ft(34),fill=(235,235,235))
    t.text((14,60),"Rechts: afstand per punt, van wit (0 mm) naar rood (%s mm of meer). Grootste afstand huid: %s mm."%(str(MAXMM).replace(".",","),("%.4f"%e[:NH].max()).replace(".",",")),font=ft(24),fill=(255,205,130))
    for i,(n,*_) in enumerate(RY):
        for j,(kn,kl) in enumerate((("doel",(255,150,150)),("teruggelezen",(150,220,160)),("afstand",(200,200,200)))): y=110+i*(s+42); t.text((14+j*(s+8),y),kn+", "+n,font=ft(24),fill=kl); b.paste(Image.fromarray(B_[3*i+j]).resize((s,s),Image.LANCZOS),(8+j*(s+8),y+36))
    b.save(V7+r"\metahuman_terug.png"); print(b.size)
