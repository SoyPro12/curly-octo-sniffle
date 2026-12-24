"""Vraagt Epics gezichtsrig aan voor MHC_tripo_v1_v3 (alleen dat hoofd), bewaart het personage en schrijft de DNA weg. Wacht tot de dienst klaar is."""
import unreal, traceback, os, time
B=r"C:\Users\Gebruiker\Claude projects\LV01-personage\metahuman\tripo_v1\v3"; T=B+r"\tussenstappen"; Lf=open(T+r"\uit_v3_rig.txt","a",buffering=1); L=lambda *a:Lf.write(time.strftime("%H:%M:%S ")+" ".join(map(str,a))+"\n")
try:
    E=unreal.EditorAssetLibrary; s=unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem); unreal.SystemLibrary.execute_console_command(None,"mh.Character.SaveAutoRiggedDNA 1")
    ch=unreal.load_asset("/Game/Proef/MHC_tripo_v1_v3"); L("bewerken",s.try_add_object_to_edit(ch))
    p=unreal.MetaHumanCharacterAutoRiggingRequestParams(); p.blocking=True; p.report_progress=False; p.rig_type=unreal.MetaHumanRigType.JOINTS_AND_BLEND_SHAPES
    L("aanvraag"); t0=time.time(); s.request_auto_rigging(ch,p); L("terug na %.0f s"%(time.time()-t0))
    o=unreal.MetaHumanDNAExportParams(); o.external_path=B; o.dna_head=True; o.dna_body=False; unreal.MetaHumanCharacterExportBlueprintLibrary.export_dna(ch,o); f=B+r"\MHC_tripo_v1_v3_Head.dna"; ok=os.path.exists(f); L("DNA geschreven",ok)
    if ok: L("bewaard",E.save_loaded_asset(ch,False))
    s.remove_object_to_edit(ch); L("KLAAR")
except Exception: L("FOUT",traceback.format_exc())
Lf.close()
