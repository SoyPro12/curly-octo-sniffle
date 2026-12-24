"""Leest MHC_tripo_v1_v3 vers van schijf en schrijft de neutrale mesh weg (stand van het personage, m, Blender-assen)."""
import unreal, traceback
T=r"C:\Users\Gebruiker\Claude projects\LV01-personage\metahuman\tripo_v1\v3\tussenstappen"; Lf=open(T+r"\uit_v3_herladen.txt","w",buffering=1); L=lambda *a:Lf.write(" ".join(map(str,a))+"\n")
try:
    s=unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem); ch=unreal.load_asset("/Game/Proef/MHC_tripo_v1_v3"); L("bewerken",s.try_add_object_to_edit(ch))
    g=[m for m in unreal.ObjectIterator(unreal.SkeletalMesh) if "MetaHumanCharacterEditorSubsystem" in m.get_path_name() and "Face" in m.get_name()]; L([m.get_name() for m in g]); v,i,*_=s.get_mesh_data_for_conforming(g[-1])
    with open(T+r"\a_herladen.obj","w") as f:
        f.writelines("v %.6f %.6f %.6f\n"%(q.x/100,-q.y/100,q.z/100) for q in v); f.writelines("f %d %d %d\n"%(i[k]+1,i[k+2]+1,i[k+1]+1) for k in range(0,len(i),3))
    s.remove_object_to_edit(ch); L("KLAAR",len(v))
except Exception: L("FOUT",traceback.format_exc())
Lf.close()
