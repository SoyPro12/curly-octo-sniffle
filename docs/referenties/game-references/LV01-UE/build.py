import bpy,sys,numpy as np
from pathlib import Path
k=sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(next(Path(k).glob('*.fbx')).resolve()),ignore_leaf_bones=False)
a=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
m=max((o for o in bpy.context.scene.objects if o.type=='MESH'),key=lambda o:len(o.data.vertices))
v=np.empty(len(m.data.vertices)*3,np.float32)
m.data.vertices.foreach_get('co',v)
p=v.reshape(-1,3)
x,y,z=p.T
f=np.empty(len(m.data.loops),dtype=np.int32)
m.data.loops.foreach_get("vertex_index",f)
np.savez(k+'.npz',p=p,f=f.reshape(-1,3))
out=(Path('Level1')/k).resolve()
m.name='SK_LV01_'+k
a.name='Armature'
mat=bpy.data.materials.new('M_Level1_'+k)
mat.use_nodes=True
m.data.materials.clear()
m.data.materials.append(mat)
nt=mat.node_tree
bs=nt.nodes.get('Principled BSDF')
for i,(t,socket) in enumerate(zip(['basecolor','metallic','roughness','normal'],['Base Color','Metallic','Roughness','Normal'])):
 n=nt.nodes.new('ShaderNodeTexImage')
 n.location=(-850,400-320*i)
 n.image=bpy.data.images.load(str(out/(t+('.png' if i==3 else '.jpg'))))
 if i:n.image.colorspace_settings.name='Non-Color'
 if i==3:
  nm=nt.nodes.new('ShaderNodeNormalMap')
  nm.location=(-470,-450)
  nt.links.new(n.outputs[0],nm.inputs['Color'])
  n=nm
 nt.links.new(n.outputs[0],bs.inputs[socket])
m.shape_key_add(name='Basis')
def morph(name,w,d):
 w=np.where(w>.008,w,0)
 assert (w>0).sum()>2,name
 key=m.shape_key_add(name=name,from_mix=False)
 key.data.foreach_set('co',(p+w[:,None]*np.array(d,np.float32)).astype('f').ravel())
def zone(c,h,u,v):
 return np.exp(-((y-c)/u)**2-((z-h)/v)**2)*np.clip((x-.036)/.02,0,1)
for s,side in [(-1,'Right'),(1,'Left')]:
 c=.011+.016*s
 morph('browUp'+side,zone(c,.932,.012,.008),(.001,0,.004))
 morph('browDown'+side,zone(c,.932,.012,.008),(0,-s*.001,-.002))
 morph('eyeSquint'+side,zone(c,.919,.011,.006),(.001,0,.002))
 morph('mouthSmile'+side,zone(.011+s*.012,.887,.011,.011),(0,s*.003,.003))
 morph('mouthFrown'+side,zone(.011+s*.012,.887,.011,.011),(0,0,-.003))
morph('jawDrop',zone(.011,.872,.034,.017),(-.003,0,-.006))
morph('mouthPurse',zone(.011,.888,.014,.008),(.003,0,0))
morph('PistonRetract_R',np.exp(-((z-.572)/.057)**2)*np.clip((-y-.121)/.025,0,1),(0,.002,.009))
morph('ShoulderPlateLift_R',np.exp(-((z-.807)/.038)**2)*np.clip((-y-.085)/.029,0,1),(0,-.004,.006))
from mathutils import Vector
for prop,bone,axis,angle in [('ShoulderLift','upperarm_r',(1,0,0),-0.65),('ElbowHinge','lowerarm_r',(0,1,0),-1.25),('WristFlex','hand_r',(0,1,0),-.4),('WristRoll','hand_r',(0,0,1),.6)]:
 pb=a.pose.bones[bone]
 pb.rotation_mode='XYZ'
 a[prop]=0.
 a.id_properties_ui(prop).update(min=0.,max=1.)
 vec=pb.bone.matrix_local.to_3x3().inverted()@Vector(axis)
 for j,val in enumerate(vec):
  fc=a.animation_data.drivers.find(pb.path_from_id('rotation_euler'),index=j) if prop=='WristRoll' else pb.driver_add('rotation_euler',j)
  dr=fc.driver
  var=dr.variables.new()
  var.name=prop
  var.targets[0].id=a
  var.targets[0].data_path='["'+prop+'"]'
  if prop=='WristRoll':
   dr.expression=dr.expression+'+'+prop+'*'+str(angle*val)
  else:dr.expression=prop+'*'+str(angle*val)
bpy.context.view_layer.update()
for prop in ['ShoulderLift','ElbowHinge','WristFlex','WristRoll']:
 a[prop]=.5
 a.update_tag()
 bpy.context.view_layer.update()
 assert max(abs(v) for b in a.pose.bones for v in b.rotation_euler)>.04,prop
 a[prop]=0.
 a.update_tag()
 bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
for o in [a,m]:o.select_set(True)
bpy.context.view_layer.objects.active=a
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'LV01.blend'),relative_remap=True)
bpy.ops.export_scene.fbx(filepath=str(out/(m.name+'.fbx')),use_selection=True,add_leaf_bones=False,bake_anim=False,use_mesh_modifiers=False,path_mode='RELATIVE',global_scale=1.8)
print('PASS',len(m.data.polygons),len(a.data.bones),len(m.data.shape_keys.key_blocks)-1)
