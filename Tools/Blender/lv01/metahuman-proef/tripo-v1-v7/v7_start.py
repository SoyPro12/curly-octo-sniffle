"""python v7_start.py v7_ue_hals.py: de ENE toegestane editorstart van v7, zonder venster, zonder zen.exe. Weigert een tweede keer (slotbestand v7/tussenstappen/start_gebruikt.txt).
Zen uit: [Zen] AutoLaunch=False via -ini (ZenServerInterface.cpp 1471 en 2895), cache in het werkgeheugen via -DDC. Fab-plugin, foutrapporten en gebruiksgegevens uit, alleen voor deze start.
Bewaking: leest ongeveer 20 keer per seconde de TCP-tabellen (IPv4 en IPv6) van Windows voor de editor en al zijn nakomelingen. Stopt alles bij verkeer naar buiten, bij de start van zen/zenserver, of bij een verdachte logregel.
Uitvoer: v7/tussenstappen/log_<script>.txt, verbindingen.txt en verbindingen_ruw.txt. Met --proef <opdracht>: test de bewaking op een ander programma, zonder slot."""
import subprocess, os, sys, re, time, socket, ipaddress, ctypes as C
from ctypes import wintypes as WT
W="C:/Users/Gebruiker/Claude projects/LV01-personage"; X="D:/Programma's/Unreal Engine/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe"; TU=W+"/metahuman/tripo_v1/v7/tussenstappen"; PROEF=sys.argv[1]=="--proef"; MAX=1200
S="proef.py" if PROEF else sys.argv[1]; TU=os.path.join(os.environ["TEMP"],"v7_proef") if PROEF else TU; os.makedirs(TU,exist_ok=True); LOG=TU+"/log_%s.txt"%S[:-3]; SLOT=TU+"/start_gebruikt.txt"
class PE(C.Structure): _fields_=[("dwSize",WT.DWORD),("u",WT.DWORD),("pid",WT.DWORD),("h",C.c_size_t),("m",WT.DWORD),("t",WT.DWORD),("ouder",WT.DWORD),("b",C.c_long),("f",WT.DWORD),("naam",C.c_char*260)]
K=C.windll.kernel32; K.CreateToolhelp32Snapshot.restype=C.c_void_p; IP=C.windll.iphlpapi
def processen():
    h=C.c_void_p(K.CreateToolhelp32Snapshot(2,0)); e=PE(); e.dwSize=C.sizeof(PE); u={}; ok=K.Process32First(h,C.byref(e))
    while ok: u[e.pid]=(e.ouder,e.naam.decode(errors="ignore")); ok=K.Process32Next(h,C.byref(e))
    K.CloseHandle(h); return u
def tabel(fam):
    n=WT.DWORD(0); IP.GetExtendedTcpTable(None,C.byref(n),False,fam,5,0)
    for _ in range(5):
        n=WT.DWORD(n.value+8192); b=C.create_string_buffer(n.value)
        if IP.GetExtendedTcpTable(b,C.byref(n),False,fam,5,0)==0: break
    else: raise OSError("TCP-tabel niet leesbaar")
    r=b.raw; k=int.from_bytes(r[:4],"little"); g=24 if fam==2 else 56; i32=lambda q:int.from_bytes(q,"little"); poort=lambda q:int.from_bytes(q[:2],"big")
    for j in range(k):
        q=r[4+j*g:4+(j+1)*g]
        if fam==2: yield i32(q[20:24]),ipaddress.ip_address(q[4:8]),poort(q[8:12]),ipaddress.ip_address(q[12:16]),poort(q[16:20]),i32(q[0:4])
        else: yield i32(q[52:56]),ipaddress.ip_address(q[0:16]),poort(q[20:24]),ipaddress.ip_address(q[24:40]),poort(q[44:48]),i32(q[48:52])
STAAT={1:"CLOSED",2:"LISTENING",3:"SYN_SENT",4:"SYN_RCVD",5:"ESTABLISHED",6:"FIN_WAIT1",7:"FIN_WAIT2",8:"CLOSE_WAIT",9:"CLOSING",10:"LAST_ACK",11:"TIME_WAIT",12:"DELETE_TCB"}
def eigenadressen():
    try: return {ipaddress.ip_address(a[4][0].split("%")[0]) for a in socket.getaddrinfo(socket.gethostname(),None)}
    except OSError: return set()
def binnen(a,eig): m=getattr(a,"ipv4_mapped",None) or a; return m.is_loopback or m.is_unspecified or m in eig
ZEN=re.compile(r"^zen(server)?\.exe$",re.I); FOUT=re.compile(r"Launching zen utility|Launching executable '.*zenserver|LogEOSSDK|LogEOSAnalytics|generate_204|HTTP request|LogMetaHumanAuth|Auto-?Rig|https?://(?!\[::1\]|localhost|127\.)",re.I)
c=('"%s" "%s/unreal/MHProef/MHProef.uproject" -run=pythonscript -script="%s/scripts/metahuman/%s" -DisablePlugins=Fab -NoMetaHumanAccountPortalLoginFallback -ini:EditorSettings:[/Script/UnrealEd.CrashReportsPrivacySettings]:bSendUnattendedBugReports=False,[/Script/UnrealEd.AnalyticsPrivacySettings]:bSendUsageData=False'
   ' -ini:Engine:[Zen]:AutoLaunch=False -NoZenAutoLaunch -DDC=(EnginePak=InstalledEnginePak,Geheugen=(Type=Memory)) -nosplash -nosound -stdout')%(X,W,W,S)
if PROEF: c=sys.argv[2]
def main():
    pr0=processen(); zen0={i for i,(o,n) in pr0.items() if ZEN.match(n)}
    if any(n.lower().startswith("unrealeditor") for _,n in pr0.values()): sys.exit("er draait al een Unreal-editor; niets gestart")
    if zen0: sys.exit("er draait al een zen-proces %s; niets gestart"%sorted(zen0))
    if not PROEF:
        if os.path.exists(SLOT): sys.exit("de ene toegestane start is al gebruikt: "+open(SLOT).read())
        open(SLOT,"w").write(time.strftime("%Y-%m-%d %H:%M:%S ")+S+"\n"+c+"\n")
    M=os.path.expandvars(r"%ProgramData%\Epic\NotAllowedUnattendedBugReports"); was=os.path.exists(M); CR=W+"/unreal/MHProef/Saved/Crashes"; voor=set(os.listdir(CR)); eig=eigenadressen(); t0=time.time(); nu=lambda:time.strftime("%H:%M:%S",time.localtime())+".%03d"%(time.time()%1*1000)
    ruw=open(TU+"/verbindingen_ruw.txt","a",encoding="utf8",buffering=1); ruw.write("== %s %s\n"%(nu(),c)); lf=open(LOG,"wb"); p=subprocess.Popen(c,stdout=lf,stderr=subprocess.STDOUT); print("pid",p.pid,flush=True)
    eigen={p.pid:pr0.get(p.pid,(0,os.path.basename(c.split('"')[1] if '"' in c else c.split()[0])))[1]}; bekend=set(pr0); alle={}; buiten=set(); stop=None; n=0; pos=0; gat=0; vorig=time.time(); rest=""; ruw.write("%s start pid %d\n"%(nu(),p.pid))
    def kijk():
        nonlocal stop
        pr=processen()
        for _ in range(3):
            for i,(o,nm) in pr.items():
                if i not in eigen and i not in bekend and (o in eigen or ZEN.match(nm)): eigen[i]=nm; ruw.write("%s proces %d %s (ouder %d %s)\n"%(nu(),i,nm,o,eigen.get(o,"?")))
        for i,nm in eigen.items():
            if ZEN.match(nm) and i in pr: stop=stop or "%s %s gestart (pid %d)"%(nu(),nm,i)
        for fam in(2,23):
            for pid,la,lp,ra,rp,st in tabel(fam):
                if pid in eigen:
                    k=(eigen[pid],str(la),str(ra),rp if st!=2 else lp,STAAT.get(st,st)); uit=not binnen(ra,eig)
                    if k not in alle: alle[k]=nu(); ruw.write("%s %s pid %d %s:%d -> %s:%d %s%s\n"%(nu(),eigen[pid],pid,la,lp,ra,rp,k[4]," NAAR BUITEN" if uit else ""))
                    if uit: buiten.add((eigen[pid],str(ra),rp)); stop=stop or "%s %s (pid %d) naar [%s]:%d %s"%(nu(),eigen[pid],pid,ra,rp,k[4])
        return pr
    while p.poll() is None:
        try: kijk()
        except Exception as e: stop=stop or "bewaking werkte niet: %r"%e
        n+=1; t=time.time(); gat=max(gat,t-vorig); vorig=t
        with open(LOG,"rb") as f: f.seek(pos); d=f.read(); pos+=len(d)
        if d:
            r=(rest+d.decode("utf8","ignore")).split("\n"); rest=r.pop()
            for l in r:
                if FOUT.search(l): stop=stop or "%s logboek: %s"%(nu(),l.strip()[:250])
        if t-t0>MAX: stop=stop or "%s langer dan %d s"%(nu(),MAX)
        if stop:
            pr=processen()
            for i in [p.pid]+[i for i in eigen if i!=p.pid and pr.get(i,(0,""))[1]==eigen[i]]: subprocess.run(["taskkill","/F","/PID",str(i)],capture_output=True)
            break
        time.sleep(.02)
    ex=p.wait(); duur=time.time()-t0
    if buiten:   # naam van het adres opzoeken in de naamcache van Windows (leest alleen)
        dns=subprocess.run(["powershell","-NoProfile","-Command","Get-DnsClientCache | ForEach-Object { $_.Data + ' ' + $_.Entry }"],capture_output=True,text=True).stdout
        for _,a,_p in sorted(buiten): h=[l for l in dns.splitlines() if l.startswith(a+" ")]; ruw.write("naamcache %s: %s\n"%(a,h)); print("naamcache",a,h)
    time.sleep(0 if PROEF else 5); pr=processen(); over={i:nm for i,nm in eigen.items() if pr.get(i,(0,""))[1]==nm}; nieuw=sorted(set(os.listdir(CR))-voor)
    print("exit",ex,"na %.0f s; %d controles, langste gat %.2f s"%(duur,n,gat)); print("gestopt:",stop or "nee"); print("naar buiten:",sorted(buiten) or "niets gezien"); print("lokaal:",sorted({k for k in alle if (k[0],k[2],k[3]) not in buiten})); print("gevolgde processen:",sorted(set(eigen.values()))); print("draait nog:",over or "niets"); print("nieuwe foutrapporten op schijf:",nieuw)
    open(TU+"/verbindingen.txt","a",encoding="utf8").write("%s %s: exit %s, %.0f s, %d controles, langste gat %.2f s, gestopt: %s | naar buiten: %s | lokaal: %s | processen: %s | draait nog: %s | nieuwe foutrapporten: %s\n"%(time.strftime("%H:%M:%S",time.localtime(t0)),S,ex,duur,n,gat,stop or "nee",sorted(buiten) or "niets gezien",sorted(k for k in alle if (k[0],k[2],k[3]) not in buiten),sorted(set(eigen.values())),over or "niets",nieuw))
    if not was and os.path.exists(M) and os.path.getsize(M)==0: os.remove(M); print("markeerbestand opgeruimd")
    for l in open(LOG,encoding="utf8",errors="ignore"):
        if re.search(r"Traceback|LogPython: Error|Error:|Fatal|Assertion|Ensure|LogCrashReport",l): print(l.strip()[:300])
if __name__=="__main__": main()
