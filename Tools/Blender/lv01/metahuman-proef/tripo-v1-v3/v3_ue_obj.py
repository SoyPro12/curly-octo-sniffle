# opdracht voor v3_ue_los.py: neutrale mesh van het vers van schijf geladen personage met Epics rig
g=[m for m in unreal.ObjectIterator(unreal.SkeletalMesh) if m.get_name().startswith("FaceMesh")]; v,i,*_=s.get_mesh_data_for_conforming(g[-1])
with open(T+r"\b_epic_herladen.obj","w") as f:
    f.writelines("v %.6f %.6f %.6f\n"%(q.x/100,-q.y/100,q.z/100) for q in v); f.writelines("f %d %d %d\n"%(i[k]+1,i[k+2]+1,i[k+1]+1) for k in range(0,len(i),3))
L("OBJ",len(v),"dna",[(n,getattr(ch,n)()) for n in("has_face_dna","has_face_dna_blendshapes") if hasattr(ch,n)],"can_build",s.can_build_meta_human(ch,True)); L("OBJ KLAAR")
