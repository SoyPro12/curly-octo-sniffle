"""Dieper: welke lidstand sluit volledig, en ligt de lidrand voor de oogbol?"""
from r2_meet import *
def rand(V,k,H=900):
    c=(V[k].min(0)+V[k].max(0))/2; B0=np.concatenate([V[0],V[3],V[4]])@NAARDNA; f=np.concatenate([F[0],F[3]+24049,F[4]+24819]); cb=c@NAARDNA; box=(cb[0],cb[2],5.0); Z1,_=T.ortho(B0,f[:len(F[0])],0,box,H); Z2,_=T.ortho(B0,f[len(F[0]):],0,box,H); m=(Z2>Z1)&(Z2>-1e8); uit=[]
    for dx,dy in((0,-1),(0,1),(-1,0),(1,0)):
        n=np.roll(m,(dy,dx),(0,1)); y=n&~m; uit.append((Z1-Z2)[y&(Z2>-1e8)&(Z1>-1e8)]*10)
    b=np.concatenate(uit[:2]); return b
def opp(V): return [[round(zicht(V,k,g)[0].sum()*(50/900)**2,1) for g in(0,30,-30,90 if k==4 else -90)] for k in(4,3)]
for nm,S,M in(("ons",s,ms),("archetype",arch,A)):
    V=[m[0] for m in M]
    for k,z in((4,"rechts"),(3,"links")): b=rand(V,k); print(nm,z,"lidrand voor oogbol: mediaan %.2f 5%% %.2f min %.2f mm; deel van de rand <0,1 mm: %.0f%%"%(np.median(b),np.percentile(b,5),b.min(),(b<.1).mean()*100))
V=[m[0] for m in ms]
for k,z in((4,"rechts"),(3,"links")): m,box,H=zicht(V,k); x=np.where(m)[1]; print(z,"midden zichtbare opening x %.2f cm (van %.2f tot %.2f), iris x %.2f"%(box[0]+(x.mean()-H/2)/H*5,box[0]+(x.min()-H/2)/H*5,box[0]+(x.max()-H/2)/H*5,iris(V,k)[0][0]))
print("zichtbaar mm2 per kijkhoek 0/30/-30/zij, [rechts],[links]")
for c in(BL(1,eyeLowerLidUp=.5),BL(1,eyeLowerLidUp=.75),BL(1,eyeLowerLidUp=1),BL(1,eyeLowerLidUp=.75,eyeCheekRaise=.4),BL(1,eyeLowerLidUp=1,eyeSquintInner=.5)): print({a[:-1]:w for a,w in c.items()},opp(s.pose(c,ms)))
for b in(.36,.4): rapport(BL(b,browDown=.3),"rust")
