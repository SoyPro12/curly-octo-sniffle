from PIL import Image,ImageOps
import sys,shutil
from pathlib import Path
k=sys.argv[1]
out=Path('Level1')/k
out.mkdir(parents=True,exist_ok=True)
for t in ('basecolor','metallic','roughness','normal'):
 src=next(Path(k).rglob('*_'+t+'.jpg'))
 im=Image.open(src)
 print(t,im.size,im.getextrema())
 if t=='normal':
  shutil.copyfile(src,out/'OriginalNormal.jpg')
  r,g,b=im.convert('RGB').resize((4096,4096),Image.Resampling.LANCZOS).split()
  Image.merge('RGB',(r,ImageOps.invert(g),b)).save(out/'Normal_DX.png')
  Image.merge('RGB',(r,g,b)).save(out/'normal.png')
 else:
  assert im.size==(4096,4096)
  shutil.copyfile(src,out/(t+'.jpg'))
