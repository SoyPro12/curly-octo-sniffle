"""Maakt MHC_tripo_v1_v7 (kopie van _v2) en zet v7/doel_mond_hals_v3.txt erin, dezelfde weg als v5_ue_hals.py. Vraagt geen rig aan. Alles in een editorstart:
teruglezen na het zetten (a_direct.obj, alle 33.845 punten, m, Blender-assen; v7_eind.py maakt daar de huid-OBJ van), bewaren, daarna het personage opnieuw openen en nog eens lezen (a_heropend.obj)."""
import unreal, traceback
B=r"C:\Users\Gebruiker\Claude projects\LV01-personage\metahuman\tripo_v1\v7"; T=B+r"\tussenstappen"; N="/Game/Proef/MHC_tripo_v1_v7"; SC=r"C:\Users\Gebruiker\Claude projects\LV01-personage\scripts\metahuman"
Lf=open(T+r"\uit_v7_hals.txt","w",buffering=1); L=lambda *a:Lf.write(" ".join(map(str,a))+"\n")
def schrijf(pad):
    g=[m for m in unreal.ObjectIterator(unreal.SkeletalMesh) if "MetaHumanCharacterEditorSubsystem" in m.get_path_name() and "Face" in m.get_name()]; v,i,*_=s.get_mesh_data_for_conforming(g[-1])
    with open(pad,"w") as f: f.writelines("v %.9f %.9f %.9f\n"%(q.x/100,-q.y/100,q.z/100) for q in v); f.writelines("f %d %d %d\n"%(i[k]+1,i[k+2]+1,i[k+1]+1) for k in range(0,len(i),3))
    L("geschreven",pad,len(v),"punten uit",g[-1].get_name(),"van",len(g))
try:
    exec(open(SC+r"\v5_privacy.py",encoding="utf8").read()); E=unreal.EditorAssetLibrary; s=unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
    if E.does_asset_exist(N): raise RuntimeError(N+" bestaat al")
    D=[unreal.Vector(float(a),-float(b),float(c)) for a,b,c in (l.split() for l in open(B+r"\doel_mond_hals_v3.txt"))]; assert len(D)==33845; deel=lambda a,n:D[a:a+n]
    ch=E.duplicate_asset("/Game/Proef/MHC_tripo_v1_v2",N); L("kopie",ch); L("bewerken",s.try_add_object_to_edit(ch))
    p=unreal.MetaHumanCharacterFitToVerticesParams(); o=unreal.FitToTargetOptions(); o.alignment_options=unreal.MetaHumanAlignmentOptions.NONE; o.disable_high_frequency_delta=True; o.adapt_neck=False
    p.options=o; p.head_vertices=deel(0,24049); p.teeth_vertices=deel(24049,4246); p.left_eye_vertices=deel(28955,770); p.right_eye_vertices=deel(29725,770)
    ok=s.fit_state_to_target_vertices(ch,p); L("gelukt:",ok)
    if not ok: raise RuntimeError("terugzetten mislukt")
    s.commit_face_state(ch); schrijf(T+r"\a_direct.obj"); L("bewaard",E.save_loaded_asset(ch,False)); s.remove_object_to_edit(ch); L("HOOFDTAAK KLAAR")
    try:
        L("opnieuw openen",s.try_add_object_to_edit(ch)); schrijf(T+r"\a_heropend.obj"); L("rigstatus",s.get_rigging_state(ch) if hasattr(s,"get_rigging_state") else "-"); s.remove_object_to_edit(ch)
    except Exception: L("FOUT bij opnieuw openen",traceback.format_exc())
    L("KLAAR")
except Exception: L("FOUT",traceback.format_exc())
Lf.close()
