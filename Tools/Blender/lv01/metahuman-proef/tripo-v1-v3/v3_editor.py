"""Draait in de editor met venster (py import v3_editor). Vraagt één keer de rig aan voor MHC_tripo_v1_v3; Epics aanmeldpagina opent in de browser.
Regel in v3/tussenstappen/opdracht.txt: 'opnieuw' = nieuwe aanvraag, 'stop' = editor sluiten. Vult zelf nooit iets in."""
import unreal, os, time, traceback
B=r"C:\Users\Gebruiker\Claude projects\LV01-personage\metahuman\tripo_v1\v3"; T=B+r"\tussenstappen"; OPD=T+r"\opdracht.txt"; SAVED=unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()); KLAAR=os.path.join(SAVED,"MetaHumanCharacterAutorigApplied.dna")
def L(*a): open(T+r"\uit_v3_rig.txt","a").write(time.strftime("%H:%M:%S ")+" ".join(map(str,a))+"\n")
S={"fase":"start","t":time.time(),"vraag":0}; s=unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
def vraag():
    p=unreal.MetaHumanCharacterAutoRiggingRequestParams(); p.blocking=False; p.report_progress=True; p.rig_type=unreal.MetaHumanRigType.JOINTS_AND_BLEND_SHAPES; S["vraag"]=time.time(); S["fase"]="wacht"; L("aanvraag in editor met venster"); s.request_auto_rigging(S["ch"],p)
def tik(dt):
    if time.time()-S["t"]<2: return
    S["t"]=time.time()
    try:
        if S["fase"]=="start":
            if unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets(): return
            unreal.SystemLibrary.execute_console_command(None,"mh.Character.SaveAutoRiggedDNA 1"); L("dna bewaren aan:",unreal.SystemLibrary.get_console_variable_bool_value("mh.Character.SaveAutoRiggedDNA"))
            S["ch"]=unreal.load_asset("/Game/Proef/MHC_tripo_v1_v3"); ok=s.try_add_object_to_edit(S["ch"]); L("editor: bewerken",ok); vraag() if ok else S.update(fase="fout"); return
        if S["fase"]=="wacht" and os.path.exists(KLAAR) and os.path.getmtime(KLAAR)>S["vraag"] and time.time()-os.path.getmtime(KLAAR)>3:
            S["fase"]="klaar"; L("rig terug na %.0f s"%(os.path.getmtime(KLAAR)-S["vraag"])); o=unreal.MetaHumanDNAExportParams(); o.external_path=B; o.dna_head=True; o.dna_body=False
            unreal.MetaHumanCharacterExportBlueprintLibrary.export_dna(S["ch"],o); L("DNA geschreven",os.path.exists(B+r"\MHC_tripo_v1_v3_Head.dna")); L("bewaard",unreal.EditorAssetLibrary.save_loaded_asset(S["ch"],False)); s.remove_object_to_edit(S["ch"]); L("KLAAR")
        if os.path.exists(OPD):
            n=open(OPD).read().strip(); os.remove(OPD); L("opdracht",n)
            if n=="opnieuw" and S["fase"]=="wacht": vraag()
            if n=="stop": unreal.unregister_slate_post_tick_callback(H); unreal.SystemLibrary.quit_editor()
    except Exception: S["fase"]="fout"; L("FOUT",traceback.format_exc())
H=unreal.register_slate_post_tick_callback(tik)
