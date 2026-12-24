"""Maakt MHC_tripo_v1_v3 (kopie van _v2) en zet v3/doel_ogen.txt erin: huid, tanden en beide oogbollen. Bewaart en leest nog niets terug (zie v3_herladen.py)."""
import unreal, traceback
B=r"C:\Users\Gebruiker\Claude projects\LV01-personage\metahuman\tripo_v1\v3"; T=B+r"\tussenstappen"; N="/Game/Proef/MHC_tripo_v1_v3"
Lf=open(T+r"\uit_v3_ogen.txt","w",buffering=1); L=lambda *a:Lf.write(" ".join(map(str,a))+"\n")
try:
    E=unreal.EditorAssetLibrary; s=unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
    if E.does_asset_exist(N): raise RuntimeError(N+" bestaat al")
    D=[unreal.Vector(float(a),-float(b),float(c)) for a,b,c in (l.split() for l in open(B+r"\doel_ogen.txt"))]; assert len(D)==33845; deel=lambda a,n:D[a:a+n]
    ch=E.duplicate_asset("/Game/Proef/MHC_tripo_v1_v2",N); L("kopie",ch); L("bewerken",s.try_add_object_to_edit(ch))
    p=unreal.MetaHumanCharacterFitToVerticesParams(); o=unreal.FitToTargetOptions(); o.alignment_options=unreal.MetaHumanAlignmentOptions.NONE; o.disable_high_frequency_delta=True; o.adapt_neck=False
    p.options=o; p.head_vertices=deel(0,24049); p.teeth_vertices=deel(24049,4246); p.left_eye_vertices=deel(28955,770); p.right_eye_vertices=deel(29725,770)
    ok=s.fit_state_to_target_vertices(ch,p); L("gelukt:",ok)
    if not ok: raise RuntimeError("terugzetten mislukt")
    s.commit_face_state(ch); L("bewaard",E.save_loaded_asset(ch,False)); s.remove_object_to_edit(ch); L("KLAAR")
except Exception: L("FOUT",traceback.format_exc())
Lf.close()
