import subprocess
from score import soundtrack
ff=r'C:\Users\Gebruiker\AppData\Local\OverWolf\Extensions\ncfplpkmiejjaklknfnkgcpapnhkggmlcppckhcb\270.0.10\obs\bin\64bit\ffmpeg.exe'
seq=[]; cues=[]
def add(i,first,times,fx={}):
 for j,d in enumerate(times):
  if j in fx:cues.append((fx[j],sum(v[2] for v in seq)))
  seq.append((i,j+first,d))
add(2,0,[21])
add(0,0,[10,4,3,6],{1:'metal'})
add(1,0,[6,4,3,5],{0:'hit',2:'metal'})
add(0,4,[8,3],{0:'eye'})
add(2,1,[3,2])
add(1,4,[2,2,1,1],{2:'wind'})
add(0,6,[2,1])
add(2,3,[2,2,3,3,5],{1:'slide'})
add(3,0,[4,3,3,2,2,2,7,2],{1:'metal',5:'charge'})
add(4,0,[2,2,2,2],{2:'boom'})
add(4,2,[3])
add(4,4,[3,4,10,26],{2:'hit'})
n=sum(v[2] for v in seq)
print(n,cues)
soundtrack(n,cues)
filters=[]
for idx,(i,j,d) in enumerate(seq):
 wide=i in [2,4]
 w,h=(756,206) if wide else (606,268)
 x=(887 if wide else 627)*(j%2)+(65 if wide else 10)
 if i==4 and j==5:x+=34
 y=round((221.75 if wide else 313.5)*(j//2))+(7 if wide else 10)
 if i==4 and j==7:x-=55
 if i==0:y+=7 if j<6 else 31
 if i==1:y+=9
 if i==3:y-=6
 extra=''
 if idx==0:extra=',fade=in:n=7'
 if idx==len(seq)-1:extra=',fade=out:s=15:n=10'
 if i==4 and j==3:extra=',eq=contrast=1.5'
 filters.append(f'[{i}:v]crop={w}:{h}:{x}:{y},scale=1440:{392 if wide else 636}:flags=lanczos,setsar=1,pad=1440:640:0:(oh-ih)/2,format=yuv420p,loop=loop={d-1}:size=1:start=0,trim=end_frame={d},settb=1/24,setpts=N{extra}[v{idx}]')
filters.append(''.join(f'[v{i}]' for i in range(len(seq)))+f'concat=n={len(seq)}:v=1:a=0,settb=1/24,setpts=N[out]')
open('cut.txt','w').write(';'.join(filters))
cmd=[ff,'-v','error','-y']
for i in range(5):cmd+=['-framerate','24','-i',f'cel{i}.png']
subprocess.run(cmd+['-i','unit.wav','-filter_complex_script','cut.txt','-map','[out]','-map','5:a','-r','24','-c:v','libx264','-crf','15','-c:a','aac','-b:a','192k','-movflags','+faststart','raw20.mp4'],check=True)
