"""Draait in de editor: voert tussenstappen/opdracht.py uit zodra dat bestand er is (alleen lokaal rekenwerk), en sluit bij 'stop' in opdracht.txt. Vraagt niets aan bij Epic en bewaart niets."""
import unreal, os, time, traceback
B=r"C:\Users\Gebruiker\Claude projects\LV01-personage\metahuman\tripo_v1\v3"; T=B+r"\tussenstappen"
def L(*a): open(T+r"\uit_v3_unreal.txt","a").write(time.strftime("%H:%M:%S ")+" ".join(map(str,a))+"\n")
S={"t":0,"fn":None}
def tik(dt):
    try:
        if S["fn"]: S["fn"](dt)
        if time.time()-S["t"]<1: return
        S["t"]=time.time()
        if unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets(): return
        if not S.get("klaar"): S["klaar"]=1; L("editor klaar")
        p=T+r"\opdracht.py"
        if os.path.exists(p): c=open(p).read(); os.remove(p); exec(compile(c,"opdracht","exec"),globals())
        p=T+r"\opdracht.txt"
        if os.path.exists(p) and open(p).read().strip()=="stop": os.remove(p); L("stop"); unreal.unregister_slate_post_tick_callback(H); unreal.SystemLibrary.quit_editor()
    except Exception: S["fn"]=None; L("FOUT",traceback.format_exc())
H=unreal.register_slate_post_tick_callback(tik)
