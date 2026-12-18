import numpy as np,wave
def soundtrack(n,cues):
 sr=48000
 t=np.arange(n*2000)/sr
 rng=np.random.default_rng(20)
 noise=rng.normal(size=len(t))
 low=np.convolve(noise,np.ones(120)/11,'same')
 s=.027*low+.047*np.sin(2*np.pi*(39*t+.25*np.sin(t)))+.023*np.sin(2*np.pi*59*t)
 for name,frame in cues:
  x=t-frame/24
  u=np.maximum(0,x)
  def osc(f):return np.sin(2*np.pi*f)
  def env(f):return (x>=0)*np.exp(-u*f)
  def peak(w):return np.exp(-(x/w)**2)
  if name=='metal':
   s+=env(11)*(.17*noise+.22*osc(167*u)+.13*osc(493*u))+.045*env(2)*osc(1428*u)
  if name=='eye':
   s+=env(7)*.09*(osc(1240*u)+osc(1243*u))+.05*env(22)*noise
  if name=='wind':
   s+=peak(.155)*(.28*low+.05*noise+.25*osc(89*x-48*x*x))
  if name=='charge':
   s+=peak(.34)*(.09*osc(412*x+185*x*x)+.07*osc(620*x+285*x*x)+.038*noise)
  if name in ['boom','hit']:
   k=1 if name=='boom' else .58
   s+=k*env(3)*(.98*osc(42*u-3.1*np.exp(-42*u))+.56*low+.48*noise*np.exp(-u*16))
   s+=k*.31*env(1.7)*osc(63*u-12*np.exp(-u*15))
   for a in rng.uniform(.04,1.52,48):
    y=np.maximum(0,x-a)
    s+=k*.12*(x>a)*np.exp(-y*70)*(noise+osc(rng.uniform(200,1500)*y))
  if name=='slide':
   s+=env(4)*(.23*noise+.28*low)
  if name=='boom':
   s+=env(2)*(.23*noise+.29*low+.18*osc(115*u-35*np.exp(-u*16)))
 s=np.tanh(s)*np.clip((n/24-t)*1.6,0,1)*np.clip(t*16,0,1)
 with wave.open('unit.wav','wb') as w:
  w.setparams((2,2,sr,0,'NONE','NONE'));w.writeframes((np.stack([s,np.roll(s,12)],1)*30000).astype('<i2').tobytes())
