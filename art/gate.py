"""ZIRI / Art milestone 01: a fortified gate in the eastern Maghreb.
Run from repository root with Blender 4.5: blender -b --python art/gate.py
No game export: the editable source and rendered frame are the review deliverables.
"""
import bpy, math, random, json, os, urllib.request, pathlib
from mathutils import Vector
from mathutils.noise import fractal
random.seed(177)
ROOT=pathlib.Path.cwd()
OUT=ROOT/'art-output'; OUT.mkdir(exist_ok=True)
CACHE=ROOT/'build'/'art-cache'; CACHE.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def fetch(url, dest):
    dest=pathlib.Path(dest); dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():
        req=urllib.request.Request(url,headers={'User-Agent':'ZiriGameStudio/1.0 (Blender art study)'})
        with urllib.request.urlopen(req,timeout=40) as f, open(str(dest)+'.part','wb') as o:o.write(f.read())
        os.replace(str(dest)+'.part',dest)
    return dest
def info(asset):
    req=urllib.request.Request('https://api.polyhaven.com/files/'+asset,headers={'User-Agent':'ZiriGameStudio/1.0'})
    with urllib.request.urlopen(req,timeout=25) as f:return json.load(f)
sources=[]
def material(name,col,asset=None,scale=1,rough=.85):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
    nd=m.node_tree.nodes; lk=m.node_tree.links; p=nd.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=rough
    if asset:
        try:
            data=info(asset)
            for key,port in [('diff','Base Color'),('nor_gl','Normal'),('rough','Roughness')]:
                if key not in data:continue
                sizes=data[key]; fmts=sizes.get('2k',sizes.get('1k',{}))
                fmt=next((k for k in ('jpg','png') if k in fmts),None)
                if not fmt:continue
                image=bpy.data.images.load(str(fetch(fmts[fmt]['url'],CACHE/(asset+'_'+key+'.'+fmt))),check_existing=True)
                if key!='diff':image.colorspace_settings.name='Non-Color'
                tex=nd.new('ShaderNodeTexImage');tex.image=image
                if key=='nor_gl':
                    nor=nd.new('ShaderNodeNormalMap');nor.inputs['Strength'].default_value=1.0
                    lk.new(tex.outputs['Color'],nor.inputs['Color']);lk.new(nor.outputs[0],p.inputs['Normal'])
                else:lk.new(tex.outputs['Color'],p.inputs[port])
            sources.append({'type':'texture','asset':asset,'status':'loaded'})
        except Exception as e:
            sources.append({'type':'texture','asset':asset,'status':'failed','error':str(e)})
    if not p.inputs['Base Color'].is_linked:
        # Editable shader for artistic preview; it is not intended as glTF yet.
        noise=nd.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=scale*6
        noise.inputs['Detail'].default_value=5
        ramp=nd.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position=.2;ramp.color_ramp.elements[0].color=(*(c*.66 for c in col),1)
        ramp.color_ramp.elements[1].position=.8;ramp.color_ramp.elements[1].color=(*(min(1,c*1.25) for c in col),1)
        lk.new(noise.outputs['Fac'],ramp.inputs[0]);lk.new(ramp.outputs[0],p.inputs['Base Color'])
        bump=nd.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.28;bump.inputs['Distance'].default_value=.08
        lk.new(noise.outputs['Fac'],bump.inputs['Height']);lk.new(bump.outputs[0],p.inputs['Normal'])
    return m
stone=material('Sandstone | weathered masonry',(.49,.34,.19),'stone_wall',2)
earth=material('Dry ochre gravel',(.37,.26,.15),'dry_ground_rocks',2)
plaster=material('Warm lime and clay',(.51,.32,.17),None,2)
cedar=material('Dark cedar',(.15,.077,.034),'medieval_wood',2)
mortar=material('Recessed lime mortar',(.29,.21,.13),None,2)
iron=material('Oxidized iron',(.09,.065,.045),None,4,.43)
fabric=material('Faded indigo textile',(.04,.10,.14),None,6)
linen=material('Undyed canvas',(.51,.40,.25),None,6)
terracotta=material('Handmade terracotta',(.35,.14,.065),None,3)
def uv(o,scale=1.6):
    if not o.data.uv_layers:o.data.uv_layers.new()
    data=o.data.uv_layers.active.data
    for p in o.data.polygons:
        a=max(range(3),key=lambda i:abs(p.normal[i]));axes=[i for i in range(3) if i!=a]
        for j in p.loop_indices:
            v=o.data.vertices[o.data.loops[j].vertex_index].co;data[j].uv=(v[axes[0]]/scale,v[axes[1]]/scale)
def mesh(name,vs,fs,mat,scale=1.6):
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
    o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);o.data.materials.append(mat);uv(o,scale);return o
def cube(name,loc,dim,mat,b=.025):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);uv(o)
    if b:
        bevel=o.modifiers.new('Worn edges','BEVEL');bevel.width=b;bevel.segments=2
    return o
def beam(name,a,b,r1,r2,mat,n=12):
    a,b=Vector(a),Vector(b);d=b-a
    bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=r1,radius2=r2,depth=d.length,location=(a+b)*.5)
    o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(mat);uv(o)
    return o
def batch_blocks(name,blocks,mat):
    vs=[];fs=[]
    for x,y,z,w,d,h in blocks:
        k=len(vs)
        for dx,dy,dz in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]:
            vs.append((x+dx*w/2+random.uniform(-.015,.015),y+dy*d/2+random.uniform(-.012,.012),z+dz*h/2+random.uniform(-.018,.018)))
        fs.extend(tuple(k+i for i in f) for f in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    o=mesh(name,vs,fs,mat,1.8);b=o.modifiers.new('Chipped stone edges','BEVEL');b.width=.022;b.segments=2
    return o
def masonry(name,x0,x1,y,z0,z1,depth=.24):
    blocks=[];z=z0
    while z<z1-.08:
        h=min(random.uniform(.23,.39),z1-z)
        x=x0
        while x<x1-.07:
            w=min(random.uniform(.32,.68),x1-x)
            blocks.append((x+w/2,y+random.uniform(-.028,.028),z+h/2,w-.025,depth,h-.027))
            x+=w
        z+=h
    return batch_blocks(name,blocks,stone)
def arch(x,y,base,r,thick,depth):
    # Visible true masonry voussoirs around a vaulted passage.
    for i in range(25):
        a=i*math.pi/25+.009;b=(i+1)*math.pi/25-.009
        v=[(x+rr*math.cos(t),y+dy,base+rr*math.sin(t)) for dy in [-depth/2,depth/2] for rr,t in [(r,a),(r+thick,a),(r+thick,b),(r,b)]]
        o=mesh('Cut sandstone voussoir',v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],stone)
        mod=o.modifiers.new('Rounded arris','BEVEL');mod.width=.018;mod.segments=2
def jar(x,y,z,s):
    rings=[(0,.15),(.10,.24),(.22,.34),(.42,.36),(.61,.29),(.72,.15),(.82,.13),(.85,.18),(.90,.17),(.90,.11),(.80,.10),(.68,.11),(.40,.26),(.12,.12)]
    n=48;v=[];f=[]
    for zz,rr in rings:
        for i in range(n):
            a=i*math.tau/n;r=rr*s*(1+.012*math.sin(5*a))
            v.append((x+r*math.cos(a),y+r*math.sin(a),z+zz*s))
    for j in range(len(rings)-1):
        for i in range(n):f.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    o=mesh('Thrown earthenware amphora',v,f,terracotta)
    for p in o.data.polygons:p.use_smooth=True
def cloth(name,x,y,z,w,d,mat):
    v=[];f=[];n=30
    for j in range(n+1):
        for i in range(n+1):
            u=i/n;t=j/n;v.append((x+(u-.5)*w,y+(t-.5)*d,z-.35*math.sin(math.pi*u)*math.sin(math.pi*t)+.06*math.sin(u*math.pi*10)*math.sin(math.pi*t)))
    for j in range(n):
        for i in range(n):
            k=j*(n+1)+i;f.append((k,k+1,k+n+2,k+n+1))
    o=mesh(name,v,f,mat);s=o.modifiers.new('Canvas thickness','SOLIDIFY');s.thickness=.025
    for p in o.data.polygons:p.use_smooth=True
# Curated real 3D scan, preserving authored UVs and textures. No primitive replacement.
def scan(asset,location,width,rotation=0):
    try:
        data=info(asset)['gltf'];res=data.get('1k',data.get('2k'));entry=res['gltf']
        folder=CACHE/asset;folder.mkdir(exist_ok=True)
        file=fetch(entry['url'],folder/(asset+'.gltf'))
        for rel,meta in entry.get('include',{}).items():
            if isinstance(meta,dict) and 'url' in meta:fetch(meta['url'],folder/rel)
        before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(file));objects=set(bpy.data.objects)-before
        meshes=[o for o in objects if o.type=='MESH']
        if not meshes:raise RuntimeError('No meshes')
        bpy.context.view_layer.update()
        points=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
        lo=Vector(tuple(min(v[i] for v in points) for i in range(3)));hi=Vector(tuple(max(v[i] for v in points) for i in range(3)))
        pivot=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
        factor=width/max(hi.x-lo.x,hi.y-lo.y,.01)
        root=bpy.data.objects.new(asset+' | scan instance',None);bpy.context.collection.objects.link(root)
        for o in objects:
            if o.parent not in objects:o.parent=root
        root.location=Vector(location)-pivot*factor;root.scale=(factor,)*3
        # Rotate around the asset's own ground center, not world origin.
        root.rotation_euler.z=rotation
        from mathutils import Matrix
        root.location=Vector(location)-Matrix.Rotation(rotation,3,'Z')@(pivot*factor)
        sources.append({'type':'model','asset':asset,'status':'loaded','vertices':sum(len(o.data.vertices) for o in meshes)})
    except Exception as e:sources.append({'type':'model','asset':asset,'status':'failed','error':str(e)})
# Composition: camera on the outer approach, warm side light, shadow in passage.
n=100;step=1.2
v=[];f=[]
for j in range(n+1):
    for i in range(n+1):
        x=(i-n/2)*step;y=(j-n/2)*step
        edge=max(0,min(1,(abs(x)-12)/27))
        z=.09*math.sin(x*.65)*math.sin(y*.47)+edge*(2+3.1*fractal(Vector((x*.075,y*.075,1)),1,2,4))
        v.append((x,y,z))
for j in range(n):
    for i in range(n):k=j*(n+1)+i;f.append((k,k+1,k+n+2,k+n+1))
o=mesh('Undulating gravel approach',v,f,earth,3)
for p in o.data.polygons:p.use_smooth=True
# Central gate. Recessed mortar base and hundreds of individual chipped stones.
for side in [-1,1]:
    x=side*4.25
    cube('Tower core',(x,0,3.8),(4.5,4.7,7.6),plaster,.09)
    masonry('Tower facade masonry',x-2.25,x+2.25,-2.36,0,7.6)
    cube('Tower stone band',(x,0,7.35),(4.72,4.94,.28),stone,.05)
    for i in range(5):cube('Tower battlement',(x-1.85+i*.92,-2.28,7.93),(.66,.65,.92),stone,.055)
    cube('Arrow slit shadow',(x,-2.51,4.8),(.20,.025,1.13),iron,.01)
    cube('Slit sill',(x,-2.57,4.25),(.48,.35,.12),stone)
    # Flanking curtain walls with stone base, rough earthen upper wall.
    cx=side*13
    cube('Curtain wall',(cx,.4,2.4),(13.2,1.6,4.8),plaster,.08)
    masonry('Lower curtain wall',cx-6.6,cx+6.6,-.42,0,1.65)
    cube('Coping',(cx,.4,4.78),(13.4,1.8,.26),stone)
    for i in range(12):cube('Merlon',(cx-6.1+i*1.1,-.28,5.25),(.7,.74,.85),stone,.06)
# Opening radius 1.65, vertical spring line 2.45, stone band .40.
for side in [-1,1]:
    cube('Gate jamb',(side*1.85,-.7,1.225),(.4,2.9,2.45),mortar)
    masonry('Gate jamb cut blocks',side*1.85-.2,side*1.85+.2,-2.20,0,2.45,.42)
arch(0,-2.13,2.45,1.65,.42,.68)
arch(0,.82,2.45,1.65,.42,.56)
# Barrel-vaulted ceiling and actual filling above the arch, not a blocking cube.
v=[];f=[]
for y in [-1.8,.6]:
    for k in range(33):
        a=k*math.pi/32;v.append((1.65*math.cos(a),y,2.45+1.65*math.sin(a)))
for k in range(32):f.append((k,k+1,k+34,k+33))
o=mesh('Passage stone barrel vault',v,f,stone);s=o.modifiers.new('Vault thickness','SOLIDIFY');s.thickness=.2
for i in range(20):
    x=-1.98+(i+.5)*3.96/20
    h=2.45+math.sqrt(max(0,2.07**2-x*x));height=max(.06,5.55-h)
    cube('Spandrel infill',(x,-.65,h+height/2),(3.96/20+.012,3.0,height),plaster,.01)
cube('Gate lintel band',(0,-.7,5.6),(4.3,3.12,.32),stone)
for i in range(5):cube('Gate parapet',(i*.83-1.66,-2.1,6.12),(.6,.65,.72),stone)
# Open timber door leaves, boards, wrought iron hinges and rivets.
for side in [-1,1]:
    for j in range(9):cube('Cedar gate board',(side*1.57,.1+j*.16,1.31),(.13,.15,2.62+(.12 if j>3 else 0)),cedar,.018)
    for z in [.48,1.5,2.35]:
        cube('Forged strap',(side*1.48,.77,z),(.045,1.5,.10),iron,.008)
        for j in range(5):beam('Rivet',(side*1.45,.17+j*.29,z),(side*1.42,.17+j*.29,z),.023,.022,iron,10)
# Street paving and handmade objects provide human scale.
blocks=[]
for j in range(38):
    y=-15+j*.56
    for i in range(7):
        x=(i-3)*.51+random.uniform(-.07,.07)
        blocks.append((x,y+random.uniform(-.045,.045),.03,random.uniform(.39,.49),random.uniform(.44,.55),.10))
batch_blocks('Worn irregular paving',blocks,stone)
for side in [-1,1]:
    x=side*7.7;y=-6.1
    for dx in [-1.8,1.8]:
        for dy in [-1.3,1.3]:beam('Cedar awning post',(x+dx,y+dy,0),(x+dx,y+dy,2.65),.075,.060,cedar)
    cloth('Draped market awning',x,y,2.7,4.1,3.1,fabric if side<0 else linen)
    cube('Merchant counter',(x,y,.82),(2.8,.9,.13),cedar)
    for dx in [-1.1,1.1]:
        for dy in [-.30,.30]:beam('Counter legs',(x+dx,y+dy,0),(x+dx,y+dy,.8),.07,.06,cedar)
    for dx in [-.9,0,.8]:jar(x+dx,y,.89,random.uniform(.5,.8))
    for j in range(5):jar(x+random.uniform(-1.3,1.3),y+1.65+random.uniform(-.15,.2),0,random.uniform(.55,1.15))
# Add a glimpse of a lived-in settlement behind the gate, retaining the approved composition.
for side in [-1,1]:
    for j in range(2):
        x=side*(4.6+j*5.2);y=8+j*4.2;w=4.8;d=5.1;h=3.0+j*.45
        cube('Interior adobe dwelling',(x,y,h/2),(w,d,h),plaster,.065)
        masonry('Dwelling stone foundation',x-w/2,x+w/2,y-d/2-.04,0,.7,.14)
        cube('Flat roof cornice',(x,y,h),(w+.22,d+.22,.22),stone)
        for t in [-1,1]:
            cube('Roof parapet',(x+t*(w/2-.1),y,h+.28),(.2,d,.52),plaster)
        cube('Roof parapet',(x,y-d/2,h+.28),(w,.22,.52),plaster)
        cube('Cedar door',(x,y-d/2-.06,1.0),(.9,.15,2),cedar)
        for k in range(5):cube('Projecting roof beam',(x-1.6+k*.8,y-d/2-.13,h-.25),(.13,.5,.16),cedar)
        cube('Deep window recess',(x+1.4,y-d/2-.07,2.1),(.48,.12,.66),iron)
        for k in range(3):cube('Cedar lattice',(x+1.23+k*.17,y-d/2-.16,2.1),(.035,.045,.66),cedar,.004)
# Low stone edging, baskets represented by coiled terracotta vessels, and timber details.
for side in [-1,1]:
    for j in range(4):
        x=side*(6.1+j*.68);y=-3.85
        jar(x,y,0,random.uniform(.45,.85))
    for k in range(3):
        x=side*(2.5+k*.37)
        cube('Threshold weathered masonry',(x,-3.0,.07),(.32,.44,.17),stone,.035)

# Scan assets enrich foreground and mountain silhouettes.
scan('namaqualand_boulder_02',(-7,-12,0),3.7,.3)
scan('namaqualand_boulder_03',(7,-10,0),3.1,-.3)
scan('namaqualand_cliff_02',(-25,13,0),18,.15)
scan('mountainside',(28,25,0),26,-.5)
scan('island_tree_03',(-10,6,0),6.5,.8)
# Camera and sky. Render actual Blender geometry, not an AI concept image.
scene=bpy.context.scene
world=bpy.data.worlds.new('Dry afternoon sky');scene.world=world;world.use_nodes=True
nodes=world.node_tree.nodes;links=world.node_tree.links
sky=nodes.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_elevation=math.radians(29);sky.sun_rotation=math.radians(142);sky.sun_disc=False
links.new(sky.outputs['Color'],nodes.get('Background').inputs[0]);nodes.get('Background').inputs[1].default_value=.32
bpy.ops.object.light_add(type='SUN',location=(-8,-12,14));sun=bpy.context.object;sun.name='Late afternoon sun';sun.rotation_euler=Vector((.65,.52,-.72)).to_track_quat('-Z','Y').to_euler();sun.data.energy=3.0;sun.data.color=(1,.86,.69);sun.data.angle=math.radians(4)
bpy.ops.object.camera_add(location=(9,-19,3.3));cam=bpy.context.object;cam.rotation_euler=(Vector((0,-.4,3.1))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=34;scene.camera=cam
scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.resolution_x=1440;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.render.image_settings.file_format='PNG';scene.render.filepath=str(OUT/'gate-study.png')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'gate-study.blend'))
report={'models':[s for s in sources if s['type']=='model'],'textures':[s for s in sources if s['type']=='texture'],'mesh_objects':sum(o.type=='MESH' for o in scene.objects),'vertices':sum(len(o.data.vertices) for o in scene.objects if o.type=='MESH'),'note':'Architectural art study, fictional reconstruction. Not a game release.'}
(OUT/'asset-report.json').write_text(json.dumps(report,indent=2))
bpy.ops.render.render(write_still=True)
if not any(s['type']=='model' and s['status']=='loaded' for s in sources):
    raise RuntimeError('No real scanned model was imported; reject this art candidate.')
