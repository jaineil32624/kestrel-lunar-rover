import bpy, json, math
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
w=Path(__file__).parent
s=bpy.context.scene
o=bpy.data.objects
l=o['Port / rocker pivot']
r=o['Starboard / rocker pivot']
driver=r.driver_add('rotation_euler',1).driver
var=driver.variables.new();var.name='port_angle';var.type='SINGLE_PROP'
var.targets[0].id=l;var.targets[0].data_path='rotation_euler[1]'
driver.expression='-port_angle'
bs=[o[k+' / bogie pivot'] for k in ('Port','Starboard')]
def tree(obj):
    obj=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=obj.to_mesh()
    result=BVHTree.FromPolygons([obj.matrix_world@v.co for v in m.vertices],[f.vertices[:] for f in m.polygons])
    obj.to_mesh_clear()
    return result
obstacles=[tree(o[n]) for n in ['Chamfered thermal shell','Sealed avionics tub']]
members=[ob for ob in o if ob.name.startswith(('Rocker / forward','Bogie / middle leg','Bogie / rear leg')) or ob.name.endswith('spring wheel barrel')]
hits=[]
for rocker in (-20,-10,0,10,20):
    l.rotation_euler.y=math.radians(rocker)
    for bogie in (-25,-12,0,12,25):
        for ob in bs: ob.rotation_euler.y=math.radians(bogie)
        bpy.context.view_layer.update()
        for ob in members:
            moving=tree(ob)
            if any(moving.overlap(b) for b in obstacles):hits.append([rocker,bogie,ob.name])
l.rotation_euler.y=0
for ob in bs:ob.rotation_euler.y=0
bolts=[b for b in o if b.name.startswith('Lock / retracting bolt')]
violations=[]
for t in range(1,181):
    s.frame_set(t)
    lift=o['Cargo cassette | exploded view control'].matrix_world.translation.z-1.006
    if lift>.0001 and any(abs(b.matrix_world.translation.y)-.045 < .367 for b in bolts):violations.append(t)
assert not violations
s.frame_set(1)
(w/'motion.json').write_text(json.dumps(dict(frames=180,pose_count=25,collision_objects=len(members),hits=hits)))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True)
# Orthographic drawing plates from the actual model at the assembled pose.
terrain=bpy.data.collections['LUNAR STAGE | optional'];terrain.hide_render=True
s.render.engine='BLENDER_WORKBENCH'
shade=s.display.shading
shade.light='STUDIO';shade.color_type='MATERIAL';shade.show_cavity=True;shade.cavity_type='BOTH'
shade.show_object_outline=True;s.render.film_transparent=True
s.render.image_settings.color_mode='RGBA'
s.render.resolution_x=1350;s.render.resolution_y=1000;s.render.resolution_percentage=100
for label,eye,up in [('plan',(0,0,6),(0,1,0)),('side',(0,-6,.8),(0,0,1))]:
    cam=s.camera;cam.location=eye;focus=Vector((0,0,0 if label=='plan' else .8))
    if label=='plan':cam.rotation_euler=(0,0,0)
    else: cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=3.05
    s.render.filepath=str(w/(label+'.png'))
    bpy.ops.render.render(write_still=True)
