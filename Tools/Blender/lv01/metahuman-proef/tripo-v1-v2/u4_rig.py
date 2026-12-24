"""Proef: neemt MetaHuman onze lokaal gemaakte DNA als volledige gezichtsrig aan? Op een aparte kopie, MHC_tripo_v1_v2 blijft zoals het is."""
import unreal, traceback
T=r"C:\Users\Gebruiker\Claude projects\LV01-personage\metahuman\tripo_v1\v2\tussenstappen"; Lf=open(T+r"\uit_u4.txt","w",buffering=1); L=lambda *a:Lf.write(" ".join(map(str,a))+"\n"); N="/Game/Proef/MHC_tripo_v1_v2_proefrig"
try:
    E=unreal.EditorAssetLibrary; s=unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
    if E.does_asset_exist(N): raise RuntimeError(N+" bestaat al")
    ch=E.duplicate_asset("/Game/Proef/MHC_tripo_v1_v2",N); L("bewerken",s.try_add_object_to_edit(ch))
    p=unreal.ImportFromDNAParams(); p.set_editor_property("import_whole_rig",True); L("import:",s.import_from_face_dna(ch,T+r"\proefrig.dna",p))
    for f in("has_face_dna","has_face_dna_blendshapes"):
        if hasattr(ch,f): L(f,getattr(ch,f)())
    L("can_build",s.can_build_meta_human(ch,True))
    g=[m for m in unreal.ObjectIterator(unreal.SkeletalMesh) if "MetaHumanCharacterEditorSubsystem" in m.get_path_name() and "Face" in m.get_name()]; L([m.get_name() for m in g]); v,i,*_=s.get_mesh_data_for_conforming(g[-1])
    with open(T+r"\e_proefrig.obj","w") as f: f.writelines("v %.6f %.6f %.6f\n"%(q.x/100,-q.y/100,q.z/100) for q in v)
    o=unreal.MetaHumanDNAExportParams(); o.external_path=T; o.dna_head=True; o.dna_body=False
    try: unreal.MetaHumanCharacterExportBlueprintLibrary.export_dna(ch,o); L("DNA terug geschreven")
    except Exception as e: L("export dna:",e)
    L("bewaard",E.save_loaded_asset(ch,False)); s.remove_object_to_edit(ch); L("KLAAR")
except Exception: L("FOUT",traceback.format_exc())
Lf.close()
