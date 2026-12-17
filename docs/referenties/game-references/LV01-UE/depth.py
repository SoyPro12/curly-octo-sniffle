import numpy as np,sys
from PIL import Image,ImageDraw
d=np.load(sys.argv[1]+'.npz')
p=d['p'];f=d['f']; f=f[(p[f[:,0],2]>.84)]
im=Image.new("RGB",(640,320));draw=ImageDraw.Draw(im)
for s in [-1,1]:
 for t in f[np.argsort(s*p[f,0].mean(1))]:
  a,b,c=p[t];n=np.cross(b-a,c-a);n/=np.linalg.norm(n)+1e-10
  i=int(45+180*abs(n@[s*.8,-.25,.5]))
  draw.polygon([(int(160+(s+1)*160+2000*s*y),int(2000*(1-z))) for x,y,z in p[t]],fill=(i,i,i))
im.save('depth.png')
