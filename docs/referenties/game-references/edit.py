import numpy as np,wave,subprocess
ff=r'C:\Users\Gebruiker\AppData\Local\OverWolf\Extensions\ncfplpkmiejjaklknfnkgcpapnhkggmlcppckhcb\270.0.10\obs\bin\64bit\ffmpeg.exe'
frames=[40,24,17,13,28,12,22,54]
sr=48000
T=sum(frames)/24
t=np.arange(round(T*sr))/sr
rng=np.random.default_rng(16)
noise=rng.normal(size=len(t))
low=np.convolve(noise,np.ones(85)/9,'same')
s=.038*low+.054*np.sin(2*np.pi*42*t)+.026*np.sin(2*np.pi*64*t)
for i,n in enumerate(frames):
 start=sum(frames[:i])/24
 x=t-start
 u=np.maximum(0,x)
 if i in (0,1,3,6,7):
  s+=(.85 if i==6 else .38)*np.exp(-u*(3 if i==6 else 6))*(x>=0)*(np.sin(6.283*(46*u-2.8*np.exp(-42*u)))+.45*low+.35*noise*np.exp(-u*20))
 if i in (1,3,5,6):
  s+=np.exp(-((x+.035)/.105)**2)*(.19*low+.038*noise)
 if i in (2,4,5):
  k=u/(n/24)
  s+=.11*np.sin(6.283*(230*u+180*u*k))*np.sin(np.pi*np.minimum(1,k))**2
 if i==6:
  s+=(x>=0)*np.exp(-u*2)*(.28*noise+.32*low+.22*np.sin(6.28*(90*u-27*np.exp(-u*14))))
  for a in rng.uniform(.2,2.6,70):
   y=np.maximum(0,x-a)
   s+=.12*(x>a)*np.exp(-y*70)*(noise+np.sin(rng.uniform(400,3700)*y))
s=np.tanh(s)*np.clip((T-t)*1.6,0,1)*np.clip(t*90,0,1)
with wave.open('sound.wav','wb') as w:
 w.setparams((2,2,sr,0,'NONE','NONE'));w.writeframes((np.stack([s,np.roll(s,12)],1)*29300).astype('<i2').tobytes())
filters=[]
for i,n in enumerate(frames):
 z=['1+.09*on/40','1+.2*on/24','1+.15*on/17','1.25-.2*on/13','1+.14*on/28','1+.27*on/12','1.32-.24*on/22','1.13-.13*on/54'][i]
 shake='35*sin(on*4)*exp(-on/9)' if i in (3,6,7) else '0'
 extra={0:',fade=in:n=8',3:',fade=in:n=2:color=white',6:',fade=in:n=4:color=white',7:',fade=out:s=40:n=14'}.get(i,'')
 filters.append(f"[0:v]crop=608:304:{10+627*(i%2)}:{round(5+313.5*(i//2))},scale=2432:1216:flags=lanczos,zoompan=z='{z}':x='(iw-iw/zoom)*{.7 if i==5 else .5}+{shake}':y='(ih-ih/zoom)/2+{shake}':d={n}:s=1280x640:fps=24,format=yuv420p{extra}[v{i}]")
filters.append(''.join(f'[v{i}]' for i in range(8))+'concat=n=8:v=1:a=0[out]')
subprocess.run([ff,'-v','error','-y','-i','Pulse.png','-i','sound.wav','-filter_complex',';'.join(filters),'-map','[out]','-map','1:a','-c:v','libx264','-b:v','7M','-c:a','aac','-movflags','+faststart','Pulse-Counter.mp4'],check=True)
