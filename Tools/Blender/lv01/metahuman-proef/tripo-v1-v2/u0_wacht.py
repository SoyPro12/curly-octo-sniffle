"""Houdt één commandlet open: voert scripts uit die als regel in opdracht.txt staan, stopt bij 'stop' of na 60 minuten."""
import os, time, traceback, gc
W=r"C:\Users\Gebruiker\Claude projects\LV01-personage"; Q=W+r"\metahuman\tripo_v1\v2\tussenstappen\opdracht.txt"; t0=time.time()
while time.time()-t0<3600:
    if os.path.exists(Q):
        time.sleep(.2); n=open(Q).read().strip(); os.remove(Q)
        if n=="stop": break
        try: exec(compile(open(W+"\\scripts\\metahuman\\"+n,encoding="utf8").read(),n,"exec"),{"__name__":"__main__"})
        except Exception: open(Q+".fout","w").write(traceback.format_exc())
        open(Q+".klaar","w").write(n); gc.collect()
    time.sleep(.5)
