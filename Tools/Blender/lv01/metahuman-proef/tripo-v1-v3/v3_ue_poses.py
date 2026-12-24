# opdracht voor v3_ue_los.py: negen standen door Unreals eigen RigLogic (ABP_Face_PostProcess) op het gezicht van MHC_tripo_v1_v3
LR=lambda **k:{a+z:w for a,w in k.items() for z in "LR"}; VIER=lambda n,w:{n+z:w for z in("UL","UR","DL","DR")}
P={"neutraal":{},"ogen_dicht_alleen_blink":LR(eyeBlink=1),"ogen_dicht":LR(eyeBlink=1,eyeLowerLidUp=1),"mond_open_aa":{"jawOpen":.6},"wenkbrauwen_omlaag":LR(browDown=1),"rustuitdrukking":LR(eyeBlink=.38,browDown=.3),"glimlach":LR(mouthCornerPull=1,mouthStretch=.2,eyeCheekRaise=.5),"oo":dict(list(VIER("mouthFunnel",.5).items())+list(VIER("mouthLipsPurse",.8).items())+[("jawOpen",.12)]),"kijkt_links":LR(eyeLookLeft=1)}
s=unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem); ch=unreal.load_asset("/Game/Proef/MHC_tripo_v1_v3"); L("bewerken",s.is_object_added_for_editing(ch) or s.try_add_object_to_edit(ch))
g=[m for m in unreal.ObjectIterator(unreal.SkeletalMesh) if m.get_name().startswith("FaceMesh")]; L([(x.get_path_name()) for x in g]); m=g[-1]; L([x.get_name() for x in g],"blendshapes",len(m.get_editor_property("morph_targets")) if hasattr(m,"morph_targets") else "?")
A=unreal.AssetToolsHelpers.get_asset_tools(); fa=unreal.AnimSequenceFactory(); fa.set_editor_property("target_skeleton",m.get_editor_property("skeleton")); an=A.create_asset("A_v3_standen","/Game/Proef_tijdelijk",unreal.AnimSequence,fa); L("animatie",an)
c=an.get_editor_property("controller") if hasattr(an,"controller") else an.controller; c.set_frame_rate(unreal.FrameRate(30,1)); c.set_number_of_frames(unreal.FrameNumber(30))
AL=unreal.AnimationLibrary; nm=sorted({k for q in P.values() for k in q}); ts=[i/30 for i in range(31)]; st=list(P)
for k in nm:
    n="CTRL_expressions_"+k; AL.add_curve(an,n,unreal.RawCurveTrackTypes.RCT_FLOAT,False); AL.add_float_curve_keys(an,n,ts,[float(P[st[i//3]].get(k,0)) if i//3<len(st) else 0. for i in range(31)])
L("curven",len(nm),AL.get_animation_curve_names(an,unreal.RawCurveTrackTypes.RCT_FLOAT)[:3])
ac=unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.SkeletalMeshActor,unreal.Vector(0,0,0)); co=ac.skeletal_mesh_component; co.set_skeletal_mesh_asset(m); co.set_forced_lod(1)
co.set_editor_property("visibility_based_anim_tick_option",unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES); co.set_update_animation_in_editor(True)
pp=unreal.load_object(None,"/MetaHumanCharacter/Face/ABP_Face_PostProcess.ABP_Face_PostProcess_C"); L("postprocess",pp); co.set_override_post_process_anim_bp(pp)
co.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE); co.play_animation(an,False); co.set_play_rate(0.0)
W={"i":0,"n":0,"t":time.time()}
def stap(dt):
    i=W["i"]
    if i>=len(st): S["fn"]=None; ac.destroy_actor(); L("STANDEN KLAAR"); return
    if W["n"]==0: co.set_position((3*i+1)/30,False)
    W["n"]+=1
    if W["n"]<12 or time.time()-W["t"]<3: return
    d=unreal.DynamicMesh(); o=unreal.GeometryScriptCopyMeshFromComponentOptions(); l=unreal.GeometryScriptMeshReadLOD(); l.lod_type=unreal.GeometryScriptLODType.RENDER_DATA; l.lod_index=0; o.requested_lod=l
    unreal.GeometryScript_SceneUtils.copy_mesh_from_component(co,d,o,False); r=unreal.GeometryScript_MeshQueries.get_all_vertex_positions(d,False); r=[x for x in r if isinstance(x,unreal.GeometryScriptVectorList)][0] if isinstance(r,tuple) else r
    v=unreal.GeometryScript_List.convert_vector_list_to_array(r); open(T+"\\unreal_%s.txt"%st[i],"w").write("".join("%.6f %.6f %.6f\n"%(q.x,q.y,q.z) for q in v)); L(st[i],len(v),"punten, tijd",co.get_position()); W.update(i=i+1,n=0,t=time.time())
S["fn"]=stap
