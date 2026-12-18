const fs=require('fs');let seed=2026;const r=()=>((seed=seed*16807%2147483647)/2147483647)
const dots=Array.from({length:105},()=>[r()*720,r()*320,r()*3+.4,r()*1.8,r()*1.6+.3])
const sparks=Array.from({length:85},()=>[r()*6.28,5+r()*35,r()*2+1,r()*10])
for(let n=0;n<181;n++){
let b=Buffer.alloc(720*320*4),wide=n<21||(n>=73&&n<78)||(n>=87&&n<102)||n>=127
function dot(x,y,size,c,a){
 for(let i=-Math.floor(size);i<=size;i++)for(let j=-Math.floor(size);j<=size;j++){
 let X=Math.round(x+i),Y=Math.round(y+j),p=(Y*720+X)*4
 if(X<0||X>=720||Math.abs(Y-160)>(wide?96:157)||i*i+j*j>size*size)continue
 b[p]=c[0];b[p+1]=c[1];b[p+2]=c[2];b[p+3]=Math.min(255,Math.max(0,a*Math.min(n/9,1,(180-n)/11)))
 }}
for(let [x,y,v,w,s] of dots){
let X=(x+1440-n*v*.48-Math.max(0,Math.min(9,n-80))*v*4+Math.max(0,n-131)*v*3)%720
dot(X,(y+640-n*w*.45+9*Math.sin(x+n*.05))%320,s,x>300?[255,236,205]:[28,20,36],(48+30*Math.sin(n*.14+y)))
}
for(let [a,v,s,l] of sparks){
let u=n-131
if(u>=0&&u<l+5)for(let k=0;k<6;k++)dot(455+Math.cos(a)*v*(u+1-k*.13),154+Math.sin(a)*v*.59*(u+1-k*.13)+u*u*.31,s*(1-k/7),k<2?[235,255,255]:[75,218,255],240*(1-u/(l+5)))
}
fs.writeSync(1,b)
}
