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
def maghrebi_materials(meshes, variant='indigo'):
    # Retain original authored mesh, UVs and relief. Region masks in normalized world
    # coordinates restrict dye and embroidery to clothing, not the face or hands.
    used={m for o in meshes for m in o.data.materials if m}
    results=[]
    for m in used:
        if not m.use_nodes:continue
        n=m.node_tree.nodes;l=m.node_tree.links
        p=next((x for x in n if x.type=='BSDF_PRINCIPLED'),None)
        if not p or not p.inputs['Base Color'].is_linked:continue
        src=p.inputs['Base Color'].links[0].from_socket
        def put(socket,value):
            if isinstance(value,(int,float)):socket.default_value=value
            else:l.new(value,socket)
        def op(kind,a,b=0):
            q=n.new('ShaderNodeMath');q.operation=kind;put(q.inputs[0],a);put(q.inputs[1],b);return q.outputs[0]
        def ramp(v,a,b):
            q=n.new('ShaderNodeMapRange');q.clamp=True;q.inputs['From Min'].default_value=a;q.inputs['From Max'].default_value=b;put(q.inputs['Value'],v);return q.outputs[0]
        def mul(*args):
            v=args[0]
            for a in args[1:]:v=op('MULTIPLY',v,a)
            return v
        def mix(a,b,mask,mode='MIX'):
            q=n.new('ShaderNodeMixRGB');q.blend_type=mode;put(q.inputs[0],mask)
            for s,v in [(q.inputs[1],a),(q.inputs[2],b)]:
                if isinstance(v,tuple):s.default_value=v
                else:l.new(v,s)
            return q.outputs[0]
        geo=n.new('ShaderNodeNewGeometry');xyz=n.new('ShaderNodeSeparateXYZ');l.new(geo.outputs['Position'],xyz.inputs[0])
        x,y,z=xyz.outputs;ax=op('ABSOLUTE',x)
        hsv=n.new('ShaderNodeSeparateColor');hsv.mode='HSV';l.new(src,hsv.inputs[0])
        h,s,v=hsv.outputs[0],hsv.outputs[1],hsv.outputs[2]
        # Conservative skin exclusion, plus explicit height and torso boundaries.
        warm=mul(op('LESS_THAN',h,.13),op('GREATER_THAN',s,.24),op('GREATER_THAN',v,.24))
        notskin=op('SUBTRACT',1,warm)
        torso=mul(ramp(z,.50,.66),op('SUBTRACT',1,ramp(z,1.39,1.47)),op('SUBTRACT',1,ramp(ax,.22,.33)),op('SUBTRACT',1,ramp(v,.63,.85)),notskin)
        # Reconstruct a dye from source luminance, keeping folds and fabric detail.
        palette=(.030,.055,.15,1) if variant=='indigo' else (.15,.029,.052,1)
        dye=mix((.009,.013,.024,1),palette,ramp(v,.035,.68))
        color=mix(src,dye,mul(torso,.82))
        # Cream wrapping at crown; deliberately leave eyes, cheeks and beard alone.
        head=mul(ramp(z,1.65,1.72),op('SUBTRACT',1,ramp(ax,.125,.18)),notskin,op('GREATER_THAN',v,.17))
        linen=mix((.14,.095,.068,1),(.83,.71,.53,1),ramp(v,.045,.78))
        color=mix(color,linen,mul(head,.85))
        # Two woven vertical bands and fine edging, inspired by the uploaded robe.
        center=op('ABSOLUTE',op('SUBTRACT',ax,.105))
        band=mul(op('SUBTRACT',1,ramp(center,.023,.032)),ramp(z,.68,.73),op('SUBTRACT',1,ramp(z,1.35,1.40)),notskin,op('LESS_THAN',y,-.025))
        local=op('DIVIDE',op('SUBTRACT',ax,.105),.024)
        row=op('SUBTRACT',op('MULTIPLY',z,32),op('FLOOR',op('MULTIPLY',z,32)))
        diamond=op('ABSOLUTE',op('SUBTRACT',op('ADD',op('ABSOLUTE',local),op('ABSOLUTE',op('SUBTRACT',op('MULTIPLY',row,2),1))),.91))
        lines=op('SUBTRACT',1,ramp(diamond,.065,.17))
        edges=ramp(op('ABSOLUTE',local),.81,.94)
        motif=op('MAXIMUM',lines,edges)
        gold=mix((.16,.071,.019,1),(.64,.36,.10,1),ramp(v,.045,.65))
        border=mix((.065,.024,.021,1),gold,motif)
        color=mix(color,border,mul(band,.96))
        l.new(color,p.inputs['Base Color'])
        results.append((m,p,color,src))
    return results

def bake_export(scene,root,meshes,materials,name):
    # Bake new dye/pattern into real UV texture maps instead of exporting unsupported
    # world-space shader nodes. Keep original UVs, normal and roughness textures.
    baked=0
    scene.render.engine='CYCLES';scene.cycles.samples=4
    scene.render.bake.margin=8
    for o in meshes:
        if not o.data.uv_layers:raise RuntimeError('No UV atlas on '+o.name)
        # Unique materials per mesh: each atlas can be baked independently.
        mapping={}
        for slot in o.material_slots:
            original=slot.material
            if original not in mapping:
                mapping[original]=original.copy() if original else None
            if original:slot.material=mapping[original]
        image=bpy.data.images.new(name+'_'+str(baked)+'_albedo',width=2048,height=2048,alpha=False)
        states=[]
        for m in set(mapping.values()):
            if not m or not m.use_nodes:continue
            n=m.node_tree.nodes;l=m.node_tree.links
            bs=next((x for x in n if x.type=='BSDF_PRINCIPLED'),None)
            out=next((x for x in n if x.type=='OUTPUT_MATERIAL' and x.is_active_output),None)
            if not bs or not out:continue
            em=n.new('ShaderNodeEmission')
            bc=bs.inputs['Base Color']
            if bc.is_linked:l.new(bc.links[0].from_socket,em.inputs['Color'])
            else:em.inputs['Color'].default_value=bc.default_value
            l.new(em.outputs[0],out.inputs['Surface'])
            target=n.new('ShaderNodeTexImage');target.image=image
            for node in n:node.select=False
            target.select=True;n.active=target
            states.append((m,bs,out,em,target))
        if not states:raise RuntimeError('No bake materials on '+o.name)
        bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
        bpy.ops.object.bake(type='EMIT')
        image.pack()
        for m,bs,out,em,target in states:
            n=m.node_tree.nodes;l=m.node_tree.links;l.new(bs.outputs[0],out.inputs['Surface'])
            l.new(target.outputs['Color'],bs.inputs['Base Color']);n.remove(em)
        baked+=1
    bpy.ops.object.select_all(action='DESELECT');root.select_set(True)
    for o in meshes:o.select_set(True)
    bpy.context.view_layer.objects.active=meshes[0]
    bpy.ops.export_scene.gltf(filepath=str(OUT/(name+'-maroc.glb')),export_format='GLB',use_selection=True)
    return baked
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
        render(scene,cam,0,name+'-original-front.png')
        # Preserve the source GLB exactly for later rigging and topology work.
        (OUT/(name+'-original.glb')).write_bytes(p.read_bytes())
        changed=maghrebi_materials(meshes,'indigo' if name=='arabian-warrior' else 'burgundy')
        render(scene,cam,0,name+'-maroc-front.png')
        render(scene,cam,35,name+'-maroc-three-quarter.png')
        render(scene,cam,180,name+'-maroc-back.png')
        render(scene,cam,10,name+'-maroc-portrait.png',True)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(name+'-maroc-editable.blend')))
        baked=0
        try:
            baked=bake_export(scene,root,meshes,changed,name)
        except Exception as e:
            print('BAKE FAILED',name,repr(e),flush=True)
        reports.append({'name':name,'source':source,'license':'CC0 per source page','triangles':tris,'textures':images,'armatures':sum(o.type=='ARMATURE' for o in imported),'modified_materials':len(changed),'baked_atlases':baked,'status':'rendered','note':'Static asset; not yet rigged. Moroccan-inspired dye and geometric trim, original silhouette retained. GLB only if texture bake succeeds.'})
    except Exception as e:
        reports.append({'name':name,'source':source,'status':'failed','error':repr(e)})
        print(name,repr(e),flush=True)
(OUT/'report.json').write_text(json.dumps(reports,indent=2))
if not any(x['status']=='rendered' for x in reports):raise RuntimeError('No external character was rendered')
