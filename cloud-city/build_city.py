"""ZIRI: actual 3D city composition, not an image projection.
Reuse the gate art study and compose textured Maghrebi building assets.
Run with Blender 4.5 from the repository root.
"""
import pathlib, re, struct
# Reuse tested geometry/material/scan helpers and the existing vaulted gate.
root=pathlib.Path.cwd()
source=(root/'art/gate.py').read_text()
exec(compile(source.split('# Camera and sky.')[0], 'art/gate.py', 'exec'), globals())
OUT=ROOT/'city-output';OUT.mkdir(exist_ok=True)
from mathutils import Matrix
from mathutils.noise import noise_vector
random.seed(290)
scene=bpy.context.scene
assets=[]
def mint(slug):
    page='https://mint.gg/free-3d-models/'+slug
    folder=CACHE/'mint';folder.mkdir(exist_ok=True)
    file=folder/(slug+'.glb')
    if not file.exists():
        req=urllib.request.Request(page,headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req,timeout=40) as response:html=response.read().decode('utf-8','replace')
        found=re.search(r'<model-viewer[^>]*\bsrc=["\x27](https://cdn\.mint\.gg/owned-artifacts/[a-f0-9]+)["\x27]',html,re.I)
        if not found:
            found=re.search(r'https://cdn\.mint\.gg/owned-artifacts/[a-f0-9]{64}',html)
            if not found:raise RuntimeError('No published GLB URL on '+page)
            url=found.group(0)
        else:url=found.group(1)
        fetch(url,file)
    data=file.read_bytes()
    if data[:4]!=b'glTF' or struct.unpack_from('<I',data,8)[0]!=len(data):raise RuntimeError('Invalid GLB: '+slug)
    before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(file))
    imported=set(bpy.data.objects)-before
    meshes=[o for o in imported if o.type=='MESH']
    if not meshes:raise RuntimeError('No mesh: '+slug)
    bpy.context.view_layer.update()
    pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
    lo=Vector(tuple(min(v[i] for v in pts) for i in range(3)))
    hi=Vector(tuple(max(v[i] for v in pts) for i in range(3)))
    extent=hi-lo
    if extent.z<=0:raise RuntimeError('Invalid bounds')
    collection=bpy.data.collections.new('SOURCE | '+slug)
    pivot=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
    for o in imported:
        if o.parent not in imported:o.location-=pivot
        for c in list(o.users_collection):c.objects.unlink(o)
        collection.objects.link(o)
    assets.append({'asset':slug,'url':page,'license':'CC0 per published source page','meshes':len(meshes),'triangles':sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes)})
    return collection,extent
def place(template,name,x,y,z,width,rot=0):
    col,extent=template
    ob=bpy.data.objects.new(name,None);scene.collection.objects.link(ob)
    ob.instance_type='COLLECTION';ob.instance_collection=col
    ob.location=(x,y,z);ob.scale=(width/max(extent.x,extent.y),)*3;ob.rotation_euler.z=rot
    return ob
# At least two external textured building types must actually be imported.
kasbah=mint('moroccan-kasbah-fortress')
house=mint('desert-adobe-house')
try:house2=mint('traditional-arabic-house')
except Exception as e:print('Optional house variant unavailable:',e);house2=house
# Wide hillside geometry. Smooth natural grades and a valley on the left.
old=bpy.data.objects.get('Undulating gravel approach')
if old:bpy.data.objects.remove(old,do_unlink=True)
def ground(x,y):
    # Existing gate/market zone remains level, with rising terrain north of it.
    rise=max(0,min(1,(y-6)/62))
    hill=rise*(14+8*math.exp(-((x-17)/34)**2))
    road=math.exp(-((x+1.5*math.sin(y*.08))/7)**2)*max(0,min(1,(15-y)/20))
    rough=fractal(Vector((x*.046,y*.046,4.7)),1,2.1,5)
    rough*=min(1,max(0,(abs(x)-19)/13)+max(0,(y-11)/30))
    z=hill+rough*2.7
    if y<5:z*=1-road
    return z
verts=[];faces=[];nx=220;ny=210
for j in range(ny+1):
    y=-95+j*1.6
    for i in range(nx+1):
        x=-176+i*1.6
        verts.append((x,y,ground(x,y)))
for j in range(ny):
    for i in range(nx):
        k=j*(nx+1)+i;faces.append((k,k+1,k+nx+2,k+nx+1))
terrain=mesh('Continuous hillside and valley',verts,faces,earth,5)
for p in terrain.data.polygons:p.use_smooth=True
# Layer the settlement around real alleys. Keep central access to the existing gate.
positions=[]
for row,y in enumerate([13,23,34,45,56]):
    for i,x0 in enumerate([-25,-17,-9,9,17,25,34]):
        if row==0 and abs(x0)<13:continue
        x=x0+random.uniform(-1,1);yy=y+random.uniform(-1,1)
        w=random.uniform(4.8,6.6)
        z=ground(x,yy)-.35
        template=house if (row+i)%3 else house2
        place(template,'Terrace dwelling %02d-%02d'%(row,i),x,yy,z,w,random.choice([0,math.pi/2,math.pi,-math.pi/2]))
        positions.append((x,yy,z))
# Citadel dominates the skyline; separate smaller strongholds on the ridge.
place(kasbah,'Upper citadel | imported kasbah',19,67,ground(19,67)-.6,22,-.20)
place(kasbah,'Western fortified quarter',-19,51,ground(-19,51)-.6,12,.3)
# Retaining walls, paths, and irregular steps link the levels.
for y in [17.6,28.6,39.6,50.6]:
    for side in [-1,1]:
        a,b=(5.2,36) if side>0 else (-30,-5.2)
        blocks=[]
        for i in range(int((b-a)/.65)):
            x=a+i*.65
            top=ground(x,y+1.5)+.2
            bottom=ground(x,y)-.65
            for z in range(int((top-bottom)/.32)+1):
                blocks.append((x,y,bottom+z*.32,.64,.65,.31))
        if blocks:batch_blocks('Terrace retaining masonry',blocks,stone)
for j in range(48):
    y=4+j*1.12;z=ground(0,y)
    cube('Central stepped access',(0,y,z-.025),(3.1,1.20,.17),stone,.035)
# Existing gate market expanded with cloth, pottery and timber.
for x,y in [(-12,-5),(-15,-9),(13,-7),(-10,6),(10,6)]:
    z=ground(x,y)
    for dx in [-1.6,1.6]:
        for dy in [-1.2,1.2]:
            beam('Market cedar post',(x+dx,y+dy,z),(x+dx,y+dy,z+2.55),.075,.055,cedar)
    cloth('Market canopy',x,y,z+2.6,3.8,2.8,fabric if x<0 else linen)
    cube('Market table',(x,y,z+.75),(2.6,.8,.15),cedar)
    for dx in [-.8,0,.8]:jar(x+dx,y,z+.85,random.uniform(.45,.7))
# Reuse existing scanned tree/rock objects through linked copies, keeping texture and topology.
def duplicate_scan(prefix,x,y,width_factor=1):
    src=next((o for o in scene.objects if o.type=='EMPTY' and o.name.startswith(prefix+' | scan instance')),None)
    if src is None:return
    # Deep-copy hierarchy while sharing original meshes, using world matrices.
    objs=[src]+list(src.children_recursive)
    mapping={}
    delta=Vector((x,y,ground(x,y)))-src.location
    for a in objs:
        b=a.copy();scene.collection.objects.link(b);mapping[a]=b
    for a,b in mapping.items():
        b.parent=mapping.get(a.parent)
        b.matrix_world=Matrix.Translation(delta)@a.matrix_world
    mapping[src].name=prefix+' | city landscape'
for x,y in [(-12,-18),(-21,-9),(-26,18),(14,18),(-22,32),(30,47),(-12,57)]:
    duplicate_scan('island_tree_03',x,y)
for x,y in [(-9,-17),(11,-18),(-19,-24),(19,12),(37,23)]:
    duplicate_scan('namaqualand_boulder_02',x,y)
# Texture banners have explicit woven geometry, not painted-on camera imagery.
gold=material('Ochre woven trim',(.43,.23,.06),None,6)
for x in [-4.25,4.25]:
    v=[];f=[];nu=12;nv=36
    for j in range(nv+1):
        t=j/nv
        for i in range(nu+1):
            u=i/nu;v.append((x+(u-.5)*1.12,-2.62-.11*math.sin(u*math.pi*3)*math.sin(t*math.pi),6.95-3.1*t))
    for j in range(nv):
        for i in range(nu):
            k=j*(nu+1)+i;f.append((k,k+1,k+nu+2,k+nu+1))
    banner=mesh('Indigo gate standard',v,f,fabric);m=banner.modifiers.new('Woven cloth','SOLIDIFY');m.thickness=.018
    # Restrained diamond and border embroidery.
    for off in [-.47,.47]:beam('Gold border',(x+off,-2.79,4.01),(x+off,-2.79,6.88),.017,.017,gold)
    for z in [4.6,5.45,6.3]:
        corners=[(x,-2.80,z+.29),(x+.27,-2.80,z),(x,-2.80,z-.29),(x-.27,-2.80,z)]
        for a,b in zip(corners,corners[1:]+corners[:1]):beam('Woven diamond',a,b,.019,.019,gold)
# Golden-hour light and atmospheric depth.
world=bpy.data.worlds.new('Maghreb golden hour');world.use_nodes=True;scene.world=world
nd=world.node_tree.nodes;lk=world.node_tree.links
sky=nd.new('ShaderNodeTexSky');sky.sky_type='NISHITA';sky.sun_elevation=math.radians(18);sky.sun_rotation=math.radians(135);sky.sun_disc=False
lk.new(sky.outputs['Color'],nd.get('Background').inputs[0]);nd.get('Background').inputs[1].default_value=.28
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.name='Warm western sunlight';sun.rotation_euler=Vector((.85,.45,-.48)).to_track_quat('-Z','Y').to_euler();sun.data.energy=2.9;sun.data.color=(1,.79,.55);sun.data.angle=math.radians(2.5)
# Separate distant layers built from actual terrain; no flat concept image.
for k,(x,y,z,w) in enumerate([(-73,145,5,85),(25,165,11,100),(102,140,8,90)]):
    scan('namaqualand_cliff_02',(x,y,z),w,.3*k)
def camera(name,loc,target,lens):
    d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);scene.collection.objects.link(o)
    o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.clip_end=1200
    return o
hero=camera('01 | Caravan approach',(-23,-35,7.8),(9,20,8.0),37)
street=camera('02 | Gate and market',(-9,-15,2.1),(1,3,3.4),30)
overview=camera('03 | City overview',(78,-73,62),(4,30,8),43)
scene.camera=hero;scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
scene.render.resolution_x=1440;scene.render.resolution_y=810;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX'
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'ziri-city.blend'))
(OUT/'asset-report.json').write_text(json.dumps({'external_buildings':assets,'scan_assets':sources,'dwelling_instances':len(positions),'mesh_objects':sum(o.type=='MESH' for o in scene.objects),'note':'Art candidate only. Building shells may not have navigable interiors. No NPCs, animation or collisions yet.'},indent=2))
for c,label in [(hero,'01-approach'),(street,'02-market'),(overview,'03-overview')]:
    scene.camera=c;scene.render.filepath=str(OUT/(label+'.png'));bpy.ops.render.render(write_still=True)
