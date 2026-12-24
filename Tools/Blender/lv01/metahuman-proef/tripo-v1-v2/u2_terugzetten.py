"""Maakt MHC_tripo_v1_v2 opnieuw en zet v2 erin, star verplaatst naar de stand van het personage (m0_stand.py)."""
import unreal, traceback
T=r"C:\Users\Gebruiker\Claude projects\LV01-personage\metahuman\tripo_v1\v2\tussenstappen"; NIEUW="/Game/Proef/MHC_tripo_v1_v2"
Lf=open(T+r"\uit_u2.txt","w",buffering=1); L=lambda *a:Lf.write(" ".join(map(str,a))+"\n")
def lees_uit(s,naam):
    g=[m for m in unreal.ObjectIterator(unreal.SkeletalMesh) if "MetaHumanCharacterEditorSubsystem" in m.get_path_name() and "Face" in m.get_name()]
    b=None
    for m in g:
        v,i,*_=s.get_mesh_data_for_conforming(m); L(naam,m.get_name(),len(v),v[0]); b=(v,i)
    v,i=b
    with open(T+"\\"+naam+".obj","w") as f:
        f.writelines("v %.6f %.6f %.6f\n"%(q.x/100,-q.y/100,q.z/100) for q in v); f.writelines("f %d %d %d\n"%(i[k]+1,i[k+2]+1,i[k+1]+1) for k in range(0,len(i),3))
try:
    E=unreal.EditorAssetLibrary; s=unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
    if E.does_asset_exist(NIEUW): L("mijn eerste versie weg:",E.delete_asset(NIEUW))
    unreal.SystemLibrary.collect_garbage()
    ch=E.duplicate_asset("/Game/Proef/MHC_tripo_v1",NIEUW); L("kopie",ch); L("bewerken",s.try_add_object_to_edit(ch))
    def fit(doel):
        D=[unreal.Vector(float(a),-float(b),float(c)) for a,b,c in (l.split() for l in open(T+"\\"+doel))]; deel=lambda a,n:D[a:a+n]
        p=unreal.MetaHumanCharacterFitToVerticesParams(); o=unreal.FitToTargetOptions(); o.alignment_options=unreal.MetaHumanAlignmentOptions.NONE; o.disable_high_frequency_delta=True; o.adapt_neck=False
        p.options=o; p.head_vertices=deel(0,24049); p.teeth_vertices=deel(24049,4246); p.left_eye_vertices=deel(28955,770); p.right_eye_vertices=deel(29725,770); L(doel,"gelukt:",s.fit_state_to_target_vertices(ch,p))
    fit("doel_y.txt"); lees_uit(s,"y_hals_in_lichaamsstand"); fit("doel_x.txt"); lees_uit(s,"x_star")
    s.commit_face_state(ch); L("bewaard",E.save_loaded_asset(ch,False)); s.remove_object_to_edit(ch); L("KLAAR")
except Exception: L("FOUT",traceback.format_exc())
Lf.close()
