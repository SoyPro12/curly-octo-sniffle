import bpy
from pathlib import Path
rigs=[]
for k in ['lo','hi']:
 out=Path('Level1')/k
 bpy.ops.wm.open_mainfile(filepath=str((out/'LV01.blend').resolve()))
 for node in next(o for o in bpy.context.scene.objects if o.type=='MESH').active_material.node_tree.nodes:
  if node.type=='TEX_IMAGE':assert tuple(node.image.size)==(4096,4096),node.image.filepath
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.fbx(filepath=str(next(out.glob('*.fbx')).resolve()))
 a=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
 m=next(o for o in bpy.context.scene.objects if o.type=='MESH')
 rigs.append({b.name:b.parent.name if b.parent else '' for b in a.data.bones})
 print(k,len(m.data.polygons),len(rigs[-1]),len(m.data.shape_keys.key_blocks)-1,m.dimensions.z,flush=True)
 assert len(rigs[-1])==87 and len(m.data.shape_keys.key_blocks)==15 and m.find_armature()==a and 1.79<m.dimensions.z<1.81
assert rigs[0]==rigs[1]
print('PASS matching hierarchies and rigged FBX round trips')
