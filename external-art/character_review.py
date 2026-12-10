"""Import complete textured external characters; never substitute primitive geometry.
Art review only: static candidate meshes, not a playable or rigged hero.
"""
import bpy, math, json, pathlib, urllib.request, struct
from mathutils import Vector
ROOT=pathlib.Path.cwd()
OUT=ROOT/'candidate-output';OUT.mkdir(exist_ok=True)
CACHE=ROOT/'build'/'character-candidates';CACHE.mkdir(parents=True,exist_ok=True)
ASSETS=[
 ('arabian-warrior','https://mint.gg/free-3d-models/arabian-warrior-character','https://cdn.mint.gg/owned-artifacts/e9be6bde3cc4e77778e42e2e60a0615dd11b614bf30598486e25611bf0415993'),
 ('medieval-turkish-warrior','https://mint.gg/free-3d-models/medieval-turkish-warrior','https://cdn.mint.gg/owned-artifacts/aa48497f8175a9e16e94e7380820590f6e451a30e5f129ac7e151a37029a056e'),
]
def download(name,url):
    p=CACHE/(name+'.glb')
    if not p.exists():
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'model/gltf-binary,application/octet-stream,*/*'})
        with urllib.request.urlopen(req,timeout=60) as f:data=f.read(40*1024*1024)
        if len(data)<20 or data[:4]!=b'glTF' or struct.unpack_from('<I',data,8)[0]!=len(data):raise ValueError('Invalid GLB response')
        p.write_bytes(data)
    return p
def look(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,loc,energy,size,color):
    d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.shape='DISK';d.size=size;d.color=color
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);o.location=loc;look(o,(0,0,.92))
def render(scene,cam,angle,filename,portrait=False):
    a=math.radians(angle)
    if portrait:
        cam.location=(math.sin(a)*1.3,-math.cos(a)*1.3,1.66);look(cam,(0,0,1.57));cam.data.lens=72
        scene.render.resolution_x=850;scene.render.resolution_y=1000
    else:
        cam.location=(math.sin(a)*4.7,-math.cos(a)*4.7,1.55);look(cam,(0,0,.96));cam.data.lens=60
        scene.render.resolution_x=1000;scene.render.resolution_y=1300
    scene.render.filepath=str(OUT/filename)
    bpy.ops.render.render(write_still=True)
def tint_head(meshes):
    # Recolor only pale fabric in the upper part of the figure, retaining original texture detail.
    # This is an editable Cycles shader variant, not a baked game material.
    used={m for o in meshes for m in o.data.materials if m}
    count=0
    for m in used:
        if not m.use_nodes:continue
        n=m.node_tree.nodes;l=m.node_tree.links
        p=next((x for x in n if x.type=='BSDF_PRINCIPLED'),None)
        if not p:continue
        bc=p.inputs['Base Color']
        if not bc.is_linked:continue
        src=bc.links[0].from_socket
        geo=n.new('ShaderNodeNewGeometry');sep=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Position'],sep.inputs[0])
        height=n.new('ShaderNodeMapRange');height.clamp=True;height.inputs['From Min'].default_value=1.56;height.inputs['From Max'].default_value=1.68;l.new(sep.outputs['Z'],height.inputs['Value'])
        hsv=n.new('ShaderNodeSeparateColor');hsv.mode='HSV';l.new(src,hsv.inputs[0])
        pale=n.new('ShaderNodeMath');pale.operation='LESS_THAN';pale.inputs[1].default_value=.30;l.new(hsv.outputs[1],pale.inputs[0])
        bright=n.new('ShaderNodeMath');bright.operation='GREATER_THAN';bright.inputs[1].default_value=.32;l.new(hsv.outputs[2],bright.inputs[0])
        mask=n.new('ShaderNodeMath');mask.operation='MULTIPLY';l.new(pale.outputs[0],mask.inputs[0]);l.new(bright.outputs[0],mask.inputs[1])
        final=n.new('ShaderNodeMath');final.operation='MULTIPLY';l.new(mask.outputs[0],final.inputs[0]);l.new(height.outputs[0],final.inputs[1])
        mix=n.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[2].default_value=(.09,.16,.29,1);l.new(final.outputs[0],mix.inputs[0]);l.new(src,mix.inputs[1]);l.new(mix.outputs[0],bc);count+=1
    return count
reports=[]
for name,source,url in ASSETS:
    try:
        p=download(name,url)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene=bpy.context.scene
        bpy.ops.import_scene.gltf(filepath=str(p))
        imported=list(scene.objects);meshes=[o for o in imported if o.type=='MESH']
        if not meshes:raise RuntimeError('No mesh')
        bpy.context.view_layer.update()
        points=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
        lo=Vector(tuple(min(v[i] for v in points) for i in range(3)));hi=Vector(tuple(max(v[i] for v in points) for i in range(3)))
        height=hi.z-lo.z
        if height<.001:raise RuntimeError('Invalid character dimensions')
        center=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
        root=bpy.data.objects.new('Original imported character | normalized',None);scene.collection.objects.link(root)
        for o in imported:
            if o.parent is None:
                mat=o.matrix_world.copy();o.parent=root;o.matrix_world=mat
        root.scale=(1.79/height,)*3;root.location=-center*(1.79/height)
        bpy.context.view_layer.update()
        tris=sum(sum(max(0,len(f.vertices)-2) for f in o.data.polygons) for o in meshes)
        images=[i.name for i in bpy.data.images if i.size[0]>0 and i.size[1]>0]
        if tris<8000 or not images:raise RuntimeError('Source lacks expected detailed textured mesh')
        scene.render.engine='CYCLES';scene.cycles.samples=48;scene.cycles.use_denoising=True
        scene.view_settings.view_transform='AgX';scene.render.image_settings.file_format='PNG'
        world=bpy.data.worlds.new('Studio');world.use_nodes=True;scene.world=world
        world.node_tree.nodes.get('Background').inputs[0].default_value=(.19,.20,.23,1)
        world.node_tree.nodes.get('Background').inputs[1].default_value=.5
        bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.015))
        floor=bpy.context.object;m=bpy.data.materials.new('Neutral floor');m.diffuse_color=(.09,.085,.075,1);floor.data.materials.append(m)
        light('Key',(-2,-3,3.8),500,2.4,(1,.85,.7));light('Fill',(2,-2,2.6),210,2.4,(.77,.86,1));light('Rim',(1,2,3.1),600,1.8,(1,.8,.55))
        d=bpy.data.cameras.new('Studio camera');cam=bpy.data.objects.new('Studio camera',d);scene.collection.objects.link(cam);scene.camera=cam
        for a,label in [(0,'front'),(45,'three-quarter'),(180,'back')]:render(scene,cam,a,name+'-'+label+'.png')
        # Preserve the source GLB exactly for later rigging and topology work.
        (OUT/(name+'-original.glb')).write_bytes(p.read_bytes())
        changed=tint_head(meshes)
        render(scene,cam,25,name+'-indigo-variant.png')
        render(scene,cam,10,name+'-portrait.png',True)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(name+'-editable.blend')))
        reports.append({'name':name,'source':source,'license':'CC0 per source page','triangles':tris,'textures':images,'armatures':sum(o.type=='ARMATURE' for o in imported),'modified_materials':changed,'status':'rendered','note':'Static asset; not a rigged game character. Indigo is a Blender shader study only.'})
    except Exception as e:
        reports.append({'name':name,'source':source,'status':'failed','error':repr(e)})
        print(name,repr(e),flush=True)
(OUT/'report.json').write_text(json.dumps(reports,indent=2))
if not any(x['status']=='rendered' for x in reports):raise RuntimeError('No external character was rendered')
