"""ZIRI / Art milestone 02. Anatomical character, native MakeHuman rig and original wardrobe.
Run after art/gate.py, which creates the environment source file.
"""
import bpy, math, random, json, pathlib, urllib.request, os
from mathutils import Vector, Quaternion
from mathutils.kdtree import KDTree
random.seed(994)
OUT=pathlib.Path.cwd()/'art-output'
CACHE=pathlib.Path.cwd()/'build'/'art-cache'/'makehuman';CACHE.mkdir(parents=True,exist_ok=True)
BASE='https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data/'
def fetch(rel):
    p=CACHE/pathlib.Path(rel).name
    if not p.exists():
        req=urllib.request.Request(BASE+rel,headers={'User-Agent':'ZiriGameStudio/1.0'})
        with urllib.request.urlopen(req,timeout=60) as f:p.write_bytes(f.read())
    return p
bpy.ops.wm.open_mainfile(filepath=str(OUT/'gate-study.blend'))
scene=bpy.context.scene
hero=bpy.data.collections.new('ZIRI | character master');scene.collection.children.link(hero)
def link(o):
    hero.objects.link(o);return o
def shader(name,color,rough=.75,metal=0,weave=False,skin=False):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    nd=m.node_tree.nodes;lk=m.node_tree.links;p=nd.get('Principled BSDF')
    p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    p.inputs['Base Color'].default_value=(*color,1)
    if skin:p.inputs['Subsurface Weight'].default_value=.075
    noise=nd.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=140 if weave else 55;noise.inputs['Detail'].default_value=3
    coords=nd.new('ShaderNodeTexCoord');lk.new(coords.outputs['Generated'],noise.inputs['Vector'])
    ramp=nd.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(*(c*.7 for c in color),1);ramp.color_ramp.elements[1].color=(*(min(1,c*1.25) for c in color),1)
    lk.new(noise.outputs['Fac'],ramp.inputs[0]);lk.new(ramp.outputs[0],p.inputs['Base Color'])
    bump=nd.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.24 if weave else .12;bump.inputs['Distance'].default_value=.012 if weave else .008
    lk.new(noise.outputs['Fac'],bump.inputs['Height']);lk.new(bump.outputs[0],p.inputs['Normal'])
    return m
skin=shader('Ziri | warm olive skin',(.40,.235,.145),.57,skin=True)
indigo=shader('Ziri | indigo dyed wool',(.035,.075,.105),.88,weave=True)
linen=shader('Ziri | natural linen',(.51,.39,.24),.88,weave=True)
leather=shader('Ziri | tanned leather',(.12,.06,.025),.72)
dark=shader('Ziri | hair',(.026,.015,.009),.78)
iron=shader('Ziri | forged steel',(.23,.24,.23),.37,.78)
bronze=shader('Ziri | bronze',(.39,.21,.066),.42,.65)
ivory=shader('Ziri | eye sclera',(.66,.62,.51),.32)
iris=shader('Ziri | brown iris',(.10,.055,.022),.38)
pupil=shader('Ziri | pupil',(.006,.004,.003),.26)
trim=shader('Ziri | warm woven embroidery',(.46,.29,.12),.86,weave=True)
# Parse original body OBJ and preserve vertex IDs for official weights.
verts=[];uvs=[];faces=[];group=''
for line in fetch('3dobjs/base.obj').read_text().splitlines():
    p=line.split()
    if not p:continue
    if p[0]=='v':verts.append(tuple(map(float,p[1:4])))
    elif p[0]=='vt':uvs.append(tuple(map(float,p[1:3])))
    elif p[0]=='g':group=p[1]
    elif p[0]=='f' and group=='body':
        refs=[v.split('/') for v in p[1:]]
        faces.append((tuple(int(v[0])-1 for v in refs),tuple(int(v[1])-1 if len(v)>1 and v[1] else -1 for v in refs)))
if len(faces)<1000:raise RuntimeError('Expected complete MakeHuman body topology')
# Apply authored MakeHuman male morph before computing anatomical joints and skin weights.
# This is a fictional character shape, not a reconstruction of a historical person's face.
morph=fetch('targets/macrodetails/caucasian-male-young.target')
mv=[list(v) for v in verts]
for line in morph.read_text().splitlines():
    p=line.split()
    if len(p)==4 and p[0].isdigit():
        i=int(p[0])
        if i<len(mv):
            for k in range(3):mv[i][k]+=float(p[k+1])*.92
verts=[tuple(v) for v in mv]
ids=sorted({i for f,_ in faces for i in f});bottom=min(verts[i][1] for i in ids);top=max(verts[i][1] for i in ids);scale=1.79/(top-bottom)
coords=[Vector((x*scale,-z*scale,(y-bottom)*scale)) for x,y,z in verts]
rigdata=json.loads(fetch('rigs/default.mhskel').read_text())
weights=json.loads(fetch('rigs/default_weights.mhw').read_text())['weights']
def center(indices):
    return sum((coords[i] for i in indices),Vector())/len(indices)
joints={k:center(v) for k,v in rigdata['joints'].items()}
arm=bpy.data.armatures.new('Ziri | anatomical skeleton');rig=link(bpy.data.objects.new('Ziri | rig',arm))
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for name,defn in rigdata['bones'].items():
    b=arm.edit_bones.new(name);b.head=joints[defn['head']];b.tail=joints[defn['tail']]
    if b.length<.0005:b.tail=b.head+Vector((0,0,.001))
for name,defn in rigdata['bones'].items():
    parent=defn.get('parent')
    if isinstance(parent,str) and arm.edit_bones.get(parent) is not None:
        arm.edit_bones[name].parent=arm.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')
rig.show_in_front=True
by_vertex={}
for bone,entries in weights.items():
    if bone not in arm.bones:continue
    for i,w in entries:
        if w>0:by_vertex.setdefault(i,[]).append((bone,w))
def mesh_obj(name,vs,fs,material):
    m=bpy.data.meshes.new(name);m.from_pydata(vs,[],fs);m.update()
    o=link(bpy.data.objects.new(name,m));m.materials.append(material)
    for p in m.polygons:p.use_smooth=True
    return o
def bind(o,source_ids):
    groups={}
    for i,src in enumerate(source_ids):
        ws=by_vertex.get(src,[])
        if not ws:ws=[('root',1)]
        total=sum(w for _,w in ws)
        for bone,w in ws:
            if bone not in groups:groups[bone]=o.vertex_groups.new(name=bone)
            groups[bone].add([i],w/total,'REPLACE')
    mod=o.modifiers.new('Anatomical deformation','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True;o.parent=rig
def subset(name,selected,material,offset=0):
    idx=sorted({i for f,_ in selected for i in f});mp={i:j for j,i in enumerate(idx)}
    o=mesh_obj(name,[coords[i] for i in idx],[tuple(mp[i] for i in f) for f,_ in selected],material)
    layer=o.data.uv_layers.new(name='Source UV')
    for p,(_,uv) in zip(o.data.polygons,selected):
        for j,k in zip(p.loop_indices,uv):
            if k>=0:layer.data[j].uv=uvs[k]
    if offset:
        normals=[v.normal.copy() for v in o.data.vertices]
        for v,n in zip(o.data.vertices,normals):v.co+=n*offset
    bind(o,idx)
    sub=o.modifiers.new('Smooth anatomical surface','SUBSURF');sub.levels=1;sub.render_levels=2
    return o
# Garments follow original anatomical topology and original rig weights.
# Covered skin faces are omitted rather than relying on overlapping meshes.
shoulder=joints[rigdata['bones']['upperarm01.L']['head']]
wrist=joints[rigdata['bones']['wrist.L']['head']]
sleeve_end=abs(wrist.x)*.91
def region(f):
    v=sum((coords[i] for i in f),Vector())/len(f);x,y,z=v
    if z>1.50:return 'skin'
    if abs(x)>sleeve_end and z>1.00:return 'skin'
    if z<.28:return 'boot'
    if z<.88:return 'pants'
    return 'shirt'
parts={k:[] for k in ['skin','boot','pants','shirt']}
for f,uv in faces:parts[region(f)].append((f,uv))
body=subset('Ziri | exposed face and hands',parts['skin'],skin)
subset('Ziri | fitted linen trousers',parts['pants'],linen,.018)
subset('Ziri | leather boots',parts['boot'],leather,.019)
subset('Ziri | fitted wool tunic and sleeves',parts['shirt'],indigo,.023)
# Weighted draped geometry, including the longer tunic skirt, scarf and belts.
kd=KDTree(len(ids))
for i in ids:kd.insert(coords[i],i)
kd.balance()
def deform(o,nearest=True,bone=None):
    if nearest:bind(o,[kd.find(v.co)[1] for v in o.data.vertices])
    else:
        g=o.vertex_groups.new(name=bone);g.add(list(range(len(o.data.vertices))),1,'REPLACE')
        mod=o.modifiers.new('Character rig','ARMATURE');mod.object=rig;o.parent=rig
    return o
def ringcloth(name,rings,mat,fold=.025,n=96,bone=None):
    vs=[];fs=[]
    for z,rx,ry,cx,cy in rings:
        for i in range(n):
            t=i*math.tau/n;k=1+fold*math.sin(9*t+z*13)+fold*.5*math.cos(15*t-z*8)
            vs.append((cx+rx*k*math.cos(t),cy+ry*k*math.sin(t),z))
    for j in range(len(rings)-1):
        for i in range(n):fs.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    o=mesh_obj(name,vs,fs,mat)
    solid=o.modifiers.new('Fabric thickness','SOLIDIFY');solid.thickness=.006
    deform(o,bone is None,bone)
    return o
# Body measurements around torso to fit custom layered tunic.
def extent(z):
    a=[coords[i] for i in ids if abs(coords[i].z-z)<.025 and abs(coords[i].x)<.27]
    return (max(abs(v.x) for v in a),max(abs(v.y) for v in a)) if a else (.18,.12)
skirt=[]
for j in range(22):
    t=j/21;z=.68+t*.37;rx,ry=extent(max(z,.89))
    skirt.append((z,max(.23-t*.035,rx+.035),max(.15-t*.025,ry+.025),0,0))
ringcloth('Ziri | folded knee-length tunic',skirt,indigo,.07)
ringcloth('Ziri | embroidered lower hem',[(.681,.238,.16,0,0),(.705,.235,.159,0,0)],trim,.07)
rx,ry=extent(1.035)
ringcloth('Ziri | leather belt',[(1.00,rx+.035,ry+.035,0,0),(1.075,rx+.035,ry+.035,0,0)],leather,.005)
# Head wrap uses actual head bounds rather than a generic sphere.
head=[coords[i] for i in ids if coords[i].z>1.64 and abs(coords[i].x)<.22]
hx=max(abs(v.x) for v in head);hy=(max(v.y for v in head)-min(v.y for v in head))/2
cy=(max(v.y for v in head)+min(v.y for v in head))/2
for j in range(7):
    z=1.675+j*.021;factor=1-.18*(j/6)**2
    ringcloth('Ziri | wrapped linen fold %02d'%j,[(z-.009,(hx+.018)*factor,(hy+.020)*factor,0,cy),(z+.008,(hx+.027)*factor,(hy+.030)*factor,0,cy),(z+.022,(hx+.018)*factor,(hy+.022)*factor,0,cy)],linen,.017,bone='head')
# Add close-fitting crown and under-wrap; no open top.
ringcloth('Ziri | turban crown',[(1.78,hx*.98,hy*.99,0,cy),(1.81,hx*.79,hy*.79,0,cy),(1.835,.003,.003,0,cy)],linen,.035,bone='head')
def sphere(name,loc,dimensions,mat,bone):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=loc);o=bpy.context.object;o.name=name
    o.scale=dimensions;bpy.ops.object.transform_apply(location=True,rotation=False,scale=True)
    for c in list(o.users_collection):c.objects.unlink(o)
    hero.objects.link(o);o.data.materials.append(mat)
    for p in o.data.polygons:p.use_smooth=True
    deform(o,False,bone);return o
for side in ['L','R']:
    b=rigdata['bones']['eye.'+side];c=joints[b['head']]
    sphere('Eye globe '+side,c,(.012,.012,.012),ivory,'eye.'+side)
    sphere('Iris '+side,(c.x,c.y-.0105,c.z),(.006,.002,.006),iris,'eye.'+side)
    sphere('Pupil '+side,(c.x,c.y-.012,c.z),(.0027,.001,.0027),pupil,'eye.'+side)
# Fine beard hairs laid directly onto the jaw surface, not a solid beard blob.
curves=bpy.data.curves.new('Ziri beard strands','CURVE');curves.dimensions='3D';curves.bevel_depth=.00046;curves.bevel_resolution=1
for f,_ in parts['skin']:
    if len(f)<3:continue
    p=[coords[i] for i in f];c=sum(p,Vector())/len(p);n=(p[1]-p[0]).cross(p[2]-p[0]).normalized()
    if c.z<1.515 or c.z>1.655 or abs(c.x)>.092 or c.y>cy+.015 or n.y>-.18:continue
    if c.z>1.59 and abs(c.x)<.024:continue
    for j in range(24):
        a,b=random.random(),random.random()
        if a+b>1:a,b=1-a,1-b
        pos=p[0]+a*(p[1]-p[0])+b*(p[2]-p[0])+n*.002
        sp=curves.splines.new('POLY');sp.points.add(2)
        for pt,v in zip(sp.points,[pos,pos+n*.003+Vector((0,0,-.004)),pos+n*.008+Vector((0,0,-.013))]):pt.co=(*v,1)
beard=link(bpy.data.objects.new('Ziri | short individual beard hairs',curves));curves.materials.append(dark)
# Convert curves to mesh for skinned export.
bpy.ops.object.select_all(action='DESELECT');beard.select_set(True);bpy.context.view_layer.objects.active=beard;bpy.ops.object.convert(target='MESH');beard=bpy.context.object;deform(beard,False,'head')
# Equipment built as editable polygon meshes, bound to the torso.
def box(name,loc,dim,mat,bone):
    x,y,z=loc;w,d,h=dim
    v=[(x+a*w/2,y+b*d/2,z+c*h/2) for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    o=mesh_obj(name,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat);be=o.modifiers.new('Forged edges','BEVEL');be.width=.006;be.segments=3;deform(o,False,bone);return o
box('Ziri | bronze buckle',(0,-ry-.041,1.04),(.073,.021,.063),bronze,'spine04')
# Round wooden shield with curved profile, metal rim and center boss.
def disc(name,radii,mat,bone,n=96):
    vs=[];fs=[]
    for rad,y in radii:
        for i in range(n):
            a=i*math.tau/n;vs.append((rad*math.cos(a),y,1.16+rad*math.sin(a)))
    for j in range(len(radii)-1):
        for i in range(n):fs.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    o=mesh_obj(name,vs,fs,mat);deform(o,False,bone);return o
disc('Ziri | wooden round shield',[(.001,.245),(.12,.238),(.24,.205),(.315,.18),(.315,.16),(.001,.17)],leather,'spine02')
disc('Ziri | shield iron edging',[(.30,.185),(.318,.185),(.326,.175),(.32,.155),(.30,.155)],iron,'spine02')
disc('Ziri | raised iron umbo',[(.001,.30),(.035,.29),(.06,.27),(.082,.245)],iron,'spine02')
for i in range(12):
    a=i*math.tau/12;sphere('Shield rivet',(math.cos(a)*.285,.199,1.16+math.sin(a)*.285),(.009,.005,.009),bronze,'spine02')
# Reference-inspired costume is a separate editable source module.
exec(compile((pathlib.Path.cwd()/'art'/'warrior_costume.py').read_text(),'warrior_costume.py','exec'))
# Articulate original rig using world-axis rotations mapped into each bone's rest local frame.
def rotation(name,q):
    b=rig.pose.bones[name];rest=b.bone.matrix_local.to_quaternion();b.rotation_mode='QUATERNION';b.rotation_quaternion=rest.inverted()@q@rest
def pose(phase,walk=False):
    for b in rig.pose.bones:
        b.rotation_mode='QUATERNION';b.rotation_quaternion=Quaternion()
        b.location=(0,0,0)
    for side in ['L','R']:
        name='upperarm01.'+side;b=rig.pose.bones[name];direction=(b.bone.tail_local-b.bone.head_local).normalized()
        target=Vector((.32 if direction.x>0 else -.32,-.13,-.94)).normalized()
        q=direction.rotation_difference(target)
        swing=(.22*math.sin(phase)*(1 if side=='L' else -1)) if walk else (.07 if side=='L' else -.04)
        rotation(name,Quaternion(Vector((1,0,0)),swing)@q)
        rotation('lowerarm01.'+side,Quaternion(Vector((0,0,1)),(-1 if direction.x>0 else 1)*(.46 if side=='R' else .64)))
        if walk:
            phase2=phase+(0 if side=='L' else math.pi)
            rotation('upperleg01.'+side,Quaternion(Vector((1,0,0)),.36*math.sin(phase2)))
            rotation('lowerleg01.'+side,Quaternion(Vector((1,0,0)),.55*max(0,-math.sin(phase2))))
    rotation('head',Quaternion(Vector((0,0,1)),.055 if not walk else .025*math.sin(phase)))
def action(name,walk,frames):
    rig.animation_data_clear()
    for f in frames:
        phase=(f-1)*math.tau/(frames[-1]-1)
        pose(phase,walk)
        for b in rig.pose.bones:
            b.keyframe_insert(data_path='rotation_quaternion',frame=f,group=b.name)
    a=rig.animation_data.action;a.name=name;a.use_fake_user=True
    return a
idle=action('Ziri_Idle',False,[1,24,48])
walk=action('Ziri_Walk_Prototype',True,[1,7,13,19,25,31,37,43,49])
rig.animation_data.action=idle
if len(idle.slots):rig.animation_data.action_slot=idle.slots[0]
scene.frame_set(1)
add_pose_equipment()
# Standalone character studio shares the original editable character collection.
studio=bpy.data.scenes.new('ZIRI | character studio');studio.collection.children.link(hero)
studio.render.engine='CYCLES';studio.cycles.samples=48;studio.cycles.use_denoising=True
studio.render.resolution_x=1000;studio.render.resolution_y=1400;studio.render.resolution_percentage=100
studio.view_settings.view_transform='AgX';studio.world=bpy.data.worlds.new('Studio fill');studio.world.use_nodes=True
studio.world.node_tree.nodes.get('Background').inputs[0].default_value=(.16,.19,.24,1);studio.world.node_tree.nodes.get('Background').inputs[1].default_value=.55
def cam(name,loc,target,lens):
    data=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,data);studio.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();data.lens=lens;return o
def light(name,loc,target,power,size,col):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=col
    o=bpy.data.objects.new(name,d);studio.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
light('Warm key',(-2,-3,3),(0,0,1.1),450,2.1,(1,.82,.64));light('Soft fill',(2,-2,2),(0,0,1.2),180,2.3,(.72,.84,1));light('Rim',(1,2,3),(0,0,1.2),500,1.5,(1,.77,.48))
bpy.context.window.scene=studio
studio.camera=cam('Full body camera',(2.4,-5.8,1.85),(0,0,1.19),60)
studio.render.filepath=str(OUT/'ziri-character.png');studio.frame_set(1)
bpy.ops.render.render(scene=studio.name,write_still=True)
studio.camera=cam('Portrait camera',(.47,-1.48,1.71),(0,0,1.59),85)
studio.render.resolution_x=1000;studio.render.resolution_y=1200
studio.render.filepath=str(OUT/'ziri-portrait.png');bpy.ops.render.render(scene=studio.name,write_still=True)
# Animation contact sheet rendered at three points to expose deformation problems.
rig.animation_data.action=walk
if len(walk.slots):rig.animation_data.action_slot=walk.slots[0]
studio.camera=cam('Walk study camera',(3.5,-4.8,1.5),(0,0,1.15),55)
studio.render.resolution_x=640;studio.render.resolution_y=900;studio.cycles.samples=24
for frame in [1,13,25,37]:
    studio.frame_set(frame);studio.render.filepath=str(OUT/('walk-%02d.png'%frame));bpy.ops.render.render(scene=studio.name,write_still=True)
rig.animation_data.action=idle
if len(idle.slots):rig.animation_data.action_slot=idle.slots[0]
studio.frame_set(1)
# Save standalone source before positioning the character in the environment.
bpy.context.window.scene=studio
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'ziri-character.blend'))
# Export the selected rig and clothing to glTF. Procedural shader baking is a separate task.
bpy.ops.object.select_all(action='DESELECT')
for o in hero.objects:
    if o.type in {'MESH','ARMATURE'}:o.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.export_scene.gltf(filepath=str(OUT/'ziri-character.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='ACTIONS')
# Return to the fortress and create a composed in-world character render.
bpy.context.window.scene=scene
rig.location=(.55,-6.8,.12);rig.rotation_euler.z=math.radians(155)
scene.camera.location=(4.4,-12.5,2.35);scene.camera.rotation_euler=(Vector((.5,-2.5,2.7))-scene.camera.location).to_track_quat('-Z','Y').to_euler();scene.camera.data.lens=34
scene.render.resolution_x=1600;scene.render.resolution_y=1000;scene.cycles.samples=48
scene.render.filepath=str(OUT/'ziri-at-the-gate.png');scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'ziri-world.blend'))
bpy.ops.render.render(scene=scene.name,write_still=True)
report={'source':'MakeHuman HM08 CC0 body, original CC0 default skeleton and default_weights.mhw','body_faces':len(faces),'bones':len(arm.bones),'mesh_objects':sum(o.type=='MESH' for o in hero.objects),'actions':[idle.name,walk.name],'limitations':['Reference-inspired original costume; face, cloth and equipment require visual review','Walk is hand-authored procedural keyframes, not motion capture','GLB procedural textures require baking before engine integration']}
(OUT/'character-report.json').write_text(json.dumps(report,indent=2))
