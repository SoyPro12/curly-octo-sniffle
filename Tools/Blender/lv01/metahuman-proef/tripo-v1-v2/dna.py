"""Leest een MetaHuman .dna (2.2 en hoger) zonder Unreal. Big-endian; elke lijst = uint32 aantal + inhoud (zie RigLogicLib/Private/dna/DNA.h).
Bij float-lijsten wordt de plek in het bestand bewaard (LOC), zodat ze met dezelfde lengte overschreven kunnen worden."""
import struct, numpy as np
ARCH=r"D:\Programma's\Unreal Engine\UE_5.9\Engine\Plugins\MetaHuman\MetaHumanCoreTechLib\Content\ArchetypeDNA\SKM_Face.dna"
class R:
    def __init__(s,b,p=0): s.b=b; s.p=p
    def u2(s): s.p+=2; return struct.unpack_from(">H",s.b,s.p-2)[0]
    def u4(s): s.p+=4; return struct.unpack_from(">I",s.b,s.p-4)[0]
    def arr(s,t):
        n=s.u4(); a=np.frombuffer(s.b,t,n,s.p); s.p+=a.nbytes; return a
    def f(s): s.loc=s.p+4; return s.arr(">f4").astype(np.float64)
    def h(s): return s.arr(">u2").astype(int)
    def i(s): return s.arr(">u4").astype(int)
    def st(s): n=s.u4(); s.p+=n; return s.b[s.p-n:s.p].decode()
    def lst(s,fn): return [fn() for _ in range(s.u4())]
    def v3(s):
        r=[];l=[]
        for _ in range(3): r.append(s.f()); l.append(s.loc)
        return np.stack(r,1),l
def lees(pad=ARCH):
    b=open(pad,"rb").read(); assert b[:3]==b"DNA"; r=R(b,3); d={"versie":(r.u2(),r.u2())}
    idx={}
    for _ in range(r.u4()): k=b[r.p:r.p+4].decode(); r.p+=4; ver=r.u4(); idx[k]=(r.u4(),r.u4())
    d["index"]=idx; r.p=idx["defn"][0]
    lm=lambda:(r.h(),r.lst(r.h)); d["lod_gewricht"],d["lod_bs"],d["lod_am"],d["lod_mesh"]=lm(),lm(),lm(),lm()
    for k in("gui","raw","gewricht","bskanaal","amap","mesh"): d[k]=r.lst(r.st)
    d["mesh_bs"]=(r.h(),r.h()); d["ouder"]=r.h(); d["T"],d["T_loc"]=r.v3(); d["Ro"],d["Ro_loc"]=r.v3(); assert r.p==sum(idx["defn"]),("defn",r.p,idx["defn"])
    r.p=idx["bhvr"][0]; ct=lambda:dict(inn=r.h(),uit=r.h(),van=r.f(),tot=r.f(),helling=r.f(),snij=r.f())
    d["psd_n"]=r.u2(); d["cond"]=ct(); d["psd"]=(r.h(),r.h(),r.f()); d["rij"],d["kol"]=r.u2(),r.u2()
    d["groepen"]=r.lst(lambda:dict(lods=r.h(),inn=r.h(),uit=r.h(),w=r.f(),gew=r.h()))
    d["bsk"]=(r.h(),r.h(),r.h()); d["am"]=(r.h(),ct()); assert r.p==sum(idx["bhvr"]),("bhvr",r.p,idx["bhvr"])
    r.p=idx["geom"][0]; M=[]
    for _ in range(r.u4()):
        n=r.u4(); q=r.p; m={}; m["V"],m["V_loc"]=r.v3(); m["uv"]=np.stack([r.f(),r.f()],1); m["N"],m["N_loc"]=r.v3(); m["lay"]=np.stack([r.i(),r.i(),r.i()],1); m["vl"]=r.lst(r.i); m["maxinv"]=r.u2()
        m["w"]=r.lst(lambda:(r.f(),r.h())); m["bs"]=r.lst(lambda:(r.v3()[0],r.i(),r.u2())); assert r.p==q+n,("mesh",r.p,q+n); M.append(m)
    d["M"]=M; return d
if __name__=="__main__":
    d=lees(); print(d["versie"],d["index"]); print("gui",len(d["gui"]),"raw",len(d["raw"]),"gewrichten",len(d["gewricht"]),"bs",len(d["bskanaal"]),"psd",d["psd_n"],"rij/kol",d["rij"],d["kol"],"groepen",len(d["groepen"]))
    for n,m in zip(d["mesh"],d["M"]): print(n,len(m["V"]),"min",m["V"].min(0).round(1),"max",m["V"].max(0).round(1),"bs",len(m["bs"]))
    print([x for x in d["raw"]]); print(d["gewricht"][:30]); print(d["T"][:5],d["Ro"][:5])
