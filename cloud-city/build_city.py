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
        x=x0+random.uniform(-1.4,1.4)+(row%2)*1.15;yy=y+random.uniform(-1.2,1.2)
        w=random.uniform(4.8,6.6)
        z=ground(x,yy)-.35
        template=house if (row+i)%3 else house2
        place(template,'Terrace dwelling %02d-%02d'%(row,i),x,yy,z,w,random.choice([-.16,.08,.19,math.pi/2]))
        positions.append((x,yy,z))
# Citadel dominates the skyline; separate smaller strongholds on the ridge.
place(kasbah,'Upper citadel | imported kasbah',19,67,ground(19,67)-.6,22,-.20)
place(kasbah,'Western fortified quarter',-19,51,ground(-19,51)-.6,12,.3)
# Urban design: the entrance route, market terrace and upper street are modeled
# as continuous surfaces with explicit elevations, borders and individual stones.
for ob in list(scene.objects):
    if ob.name.startswith(('Worn irregular paving','Draped market awning','Cedar awning post','Merchant counter','Counter legs')):
        bpy.data.objects.remove(ob,do_unlink=True)
stone_variants=[]
for i,tint in enumerate([(0.78,.65,.52,1),(.89,.80,.69,1),(.69,.66,.59,1),(1,.92,.79,1),(.81,.75,.66,1)]):
    mat=stone.copy();mat.name='Paving limestone %02d'%i
    ns=mat.node_tree.nodes;ls=mat.node_tree.links;bs=ns.get('Principled BSDF');bc=bs.inputs['Base Color']
    if bc.is_linked:
        src=bc.links[0].from_socket;m=ns.new('ShaderNodeMixRGB');m.blend_type='MULTIPLY';m.inputs[0].default_value=1;m.inputs[2].default_value=tint;ls.new(src,m.inputs[1]);ls.new(m.outputs[0],bc)
    stone_variants.append(mat)
def road_x(y):
    # Smooth turn into the actual gate; 3.3 m gate throat, 5 m approach.
    t=max(0,min(1,(-y-3.0)/34.0));return 8*(t*t*(3-2*t))
def road_width(y):
    return 3.10+2.25*min(1,max(0,(-y-3)/12))
def paved_ribbon(name,y0,y1,xf,wf,zf,step=.39):
    v=[];faces=[];materials=[]
    n=int(math.ceil((y1-y0)/step))
    for j in range(n):
        ya=y0+(y1-y0)*j/n;yb=y0+(y1-y0)*(j+1)/n
        count=max(5,int(wf((ya+yb)/2)/.39))
        offsets=[0]+[max(0,min(1,(i+random.uniform(-.24,.24))/count)) for i in range(1,count)]+[1]
        for i in range(count):
            u0,u1=offsets[i]+.006,offsets[i+1]-.006
            if u0>=u1:continue
            k=len(v)
            coords=[(ya+.012,u0),(ya+.012,u1),(yb-.012,u1),(yb-.012,u0)]
            top=[]
            for y,u in coords:
                x=xf(y)+(u-.5)*wf(y);top.append((x,y,zf(x,y)+random.uniform(-.007,.007)))
            v.extend([(x,y,z-.11) for x,y,z in top]+top)
            faces.extend(tuple(k+i for i in ff) for ff in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
            materials.extend([random.randrange(len(stone_variants))]*6)
    ob=mesh(name,v,faces,stone_variants[0],1.7)
    for m in stone_variants[1:]:ob.data.materials.append(m)
    for p,idx in zip(ob.data.polygons,materials):p.material_index=idx
    bevel=ob.modifiers.new('Hand-worn paving arrises','BEVEL');bevel.width=.018;bevel.segments=2
    return ob
def ribbon_bed(name,y0,y1,xf,wf,zf):
    v=[];f=[];n=int((y1-y0)*4)+1
    for i in range(n+1):
        y=y0+(y1-y0)*i/n
        for u in [-.5,.5]:
            x=xf(y)+u*wf(y);v.append((x,y,zf(x,y)-.095))
    for i in range(n):f.append((2*i,2*i+1,2*i+3,2*i+2))
    return mesh(name,v,f,mortar,2)
def road_z(x,y):
    # Ground is flat through the gate. Ramp follows natural grade inside.
    return ground(x,y)+.13
ribbon_bed('Approach | continuous road foundation',-40,8,road_x,road_width,road_z)
paved_ribbon('Approach | curved hand-laid limestone paving',-40,8,road_x,road_width,road_z)
ribbon_bed('Medina | central graded street foundation',8,63,lambda y:0,lambda y:3.3,road_z)
paved_ribbon('Medina | upper graded street',8,63,lambda y:0,lambda y:3.3,road_z,.49)
# Proper continuous stone curbs, interrupted at the gate and market access.
for side in [-1,1]:
    blocks=[]
    for j in range(58):
        y=-39+j*.60
        if side<0 and -15.5<y<-10:continue
        x=road_x(y)+side*(road_width(y)/2+.14)
        blocks.append((x,y,road_z(x,y)+.06,.28,.59,.22))
    batch_blocks('Approach curb | '+str(side),blocks,stone)
# Defined market terrace left of the caravan route, raised 0.6 m.
px=-13.6;py=-10.3;pw=12.4;pd=10.4;pz=.63
cube('Market terrace | masonry podium',(px,py,.24),(pw,pd,.64),mortar,.06)
paved_ribbon('Market plaza | limestone flags',py-pd/2,py+pd/2,lambda y:px,lambda y:pw,lambda x,y:pz,.58)
for side in [-1,1]:
    yy=py+side*(pd/2)
    masonry('Terrace exposed stone base',px-pw/2,px+pw/2,yy,0,pz,.26)
# Entrance stairs and a separate gently sloping accessible cart ramp.
for j in range(4):
    x=px+pw/2+.24+j*.42;z=pz-(j+1)*.14
    cube('Market entrance | broad stone tread',(x,py,z-.09),(.45,3.8,.18),stone,.025)
def cross_ramp():
    v=[(-7.45,-14.5,.63),(-7.45,-12.3,.63),(-3.65,-12.3,.15),(-3.65,-14.5,.15)]
    mesh('Market | cart access ramp',v,[(0,1,2,3)],stone)
cross_ramp()
# Terrace side alleys use retaining stone on the uphill side and open connections.
for y in [17.6,28.6,39.6,50.6]:
    for side in [-1,1]:
        a,b=(5.2,36) if side>0 else (-30,-5.2)
        blocks=[]
        for i in range(int((b-a)/.65)):
            x=a+i*.65;top=ground(x,y+1.5)+.2;bottom=ground(x,y)-.65
            for z in range(int((top-bottom)/.32)+1):
                blocks.append((x,y,bottom+z*.32,.64,.65,.31))
        if blocks:batch_blocks('Terrace retaining masonry',blocks,stone)
        v=[];ff=[]
        for i in range(50):
            x=a+(b-a)*i/49
            for yy in [y-2.7,y-.9]:v.append((x,yy,ground(x,yy)+.14))
        for i in range(49):ff.append((i*2,i*2+1,i*2+3,i*2+2))
        mesh('Terrace lateral lane',v,ff,stone,1.8)
# True arcade geometry: open bays with stone voussoirs and an actual covered gallery.
cream=material('Limewashed carved limestone',(.74,.59,.41),None,3)
blue=material('Glazed cobalt ceramic',(.028,.075,.19),None,5,.36)
ochre=material('Glazed ochre ceramic',(.53,.29,.075),None,5,.38)
def ring_arch(name,x,y,spring,r,thick,depth,mat):
    vs=[];fs=[]
    for i in range(24):
        a=math.pi*i/24+.009;b=math.pi*(i+1)/24-.009;k=len(vs)
        vs.extend((x+rr*math.cos(t),y+dy,spring+rr*math.sin(t)) for dy in [-depth/2,depth/2] for rr,t in [(r,a),(r+thick,a),(r+thick,b),(r,b)])
        fs.extend(tuple(k+j for j in f) for f in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    o=mesh(name,vs,fs,mat,.9);m=o.modifiers.new('Carved edges','BEVEL');m.width=.012;m.segments=2
    return o
def mosaic_band(name,x0,x1,y,z0,height):
    # Inlaid ceramic diamond/triangle geometry in a continuous plaster frame.
    vs=[];fs=[];mi=[];n=max(1,int((x1-x0)/height))
    for j in range(n):
        l=x0+(x1-x0)*j/n;r=x0+(x1-x0)*(j+1)/n;c=(l+r)/2;mid=z0+height*.5
        pts=[(l,y,z0),(r,y,z0),(r,y,z0+height),(l,y,z0+height),(c,y,z0),(r,y,mid),(c,y,z0+height),(l,y,mid),(c,y,mid)]
        k=len(vs);vs.extend(pts)
        for tri,idx in [((0,4,7),0),((4,1,5),0),((5,2,6),0),((7,6,3),0),((4,5,8),1),((5,6,8),2),((6,7,8),1),((7,4,8),2)]:
            fs.append(tuple(k+a for a in tri));mi.append(idx)
    o=mesh(name,vs,fs,cream,1);o.data.materials.append(blue);o.data.materials.append(ochre)
    for p,i in zip(o.data.polygons,mi):p.material_index=i
    return o
ay=-5.15
for i in range(4):
    x=-18.05+i*2.85;spring=pz+1.95
    ring_arch('Market arcade | cut voussoirs',x,ay,spring,1.05,.23,.48,cream)
    # Fill around arch without closing its opening.
    for j in range(16):
        xx=-1.24+(j+.5)*2.48/16
        bottom=spring+math.sqrt(max(0,1.28**2-xx*xx));top=pz+3.68
        if top>bottom:cube('Arcade spandrel',(x+xx,ay,bottom+(top-bottom)/2),(.16,.48,top-bottom),plaster,.012)
for i in range(5):
    x=-19.475+i*2.85
    cube('Arcade pier',(x,ay,pz+.975),(.48,.65,1.95),cream,.035)
    cube('Pier base',(x,ay,pz+.14),(.66,.79,.28),stone,.025)
    cube('Carved capital',(x,ay,pz+1.93),(.68,.77,.24),cream,.025)
cube('Arcade rear wall',(-13.775,-2.62,pz+1.84),(11.9,.45,3.68),plaster,.06)
cube('Gallery roof',(-13.775,-3.87,pz+3.78),(12.2,3.05,.28),stone,.045)
cube('Arcade fascia',(-13.775,ay-.33,pz+3.54),(12.2,.12,.34),cream,.02)
mosaic_band('Market gallery | geometric ceramic frieze',-19.75,-7.8,ay-.405,pz+3.42,.24)
# Gate carved alfiz and tiled frieze. Original opening and barrel vault remain unobstructed.
ring_arch('Gate | second carved arch surround',0,-2.58,2.45,2.08,.14,.12,cream)
for side in [-1,1]:
    x=side*2.25
    cube('Gate alfiz vertical border',(x,-2.68,2.72),(.13,.14,5.25),cream,.018)
cube('Gate alfiz crown',(0,-2.68,5.35),(4.65,.14,.16),cream,.02)
mosaic_band('Gate lintel | ceramic geometric inlay',-2.19,2.19,-2.766,5.03,.22)
for x in [-4.25,4.25]:
    mosaic_band('Tower | indigo geometric cornice',x-2.08,x+2.08,-2.56,6.98,.22)
# Woven textile image is generated as an actual tiled UV material, not scene imagery.
import numpy as np
def rugmat(name,base,accent):
    n=512;yy,xx=np.mgrid[0:n,0:n]/(n-1)
    edge=np.minimum.reduce([xx,1-xx,yy,1-yy])
    ux=np.abs((xx*5)%1-.5)*2;uy=np.abs((yy*8)%1-.5)*2
    diamond=(np.abs(ux+uy-.83)<.095)|(np.abs(ux+uy-.50)<.060)
    border=(edge<.035)|((edge>.065)&(edge<.083))
    pattern=diamond|border
    rgb=np.where(pattern[:,:,None],np.array(accent),np.array(base))
    weave=1+.09*np.sin(xx*math.pi*360)*np.cos(yy*math.pi*400)
    rgb=np.clip(rgb*weave[:,:,None],0,1)
    rgba=np.ones((n,n,4),dtype=np.float32);rgba[:,:,:3]=rgb
    im=bpy.data.images.new(name+' | woven albedo',width=n,height=n,alpha=False);im.pixels.foreach_set(rgba.ravel());im.update();im.pack()
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*base,1)
    ns=m.node_tree.nodes;ls=m.node_tree.links;bs=ns.get('Principled BSDF');bs.inputs['Roughness'].default_value=.92
    tx=ns.new('ShaderNodeTexImage');tx.image=im;ls.new(tx.outputs['Color'],bs.inputs['Base Color'])
    return m
rug1=rugmat('Indigo woven kilim',(.035,.065,.16),(.72,.39,.12))
rug2=rugmat('Madder woven kilim',(.24,.055,.035),(.85,.65,.32))
def hanging_rug(x,y,z,w,h,mat):
    v=[];ff=[];nx=20;ny=32
    for j in range(ny+1):
        for i in range(nx+1):
            u=i/nx;t=j/ny;v.append((x+(u-.5)*w,y+.055*math.sin(u*math.pi*6)*math.sin(t*math.pi*.8),z-t*h))
    for j in range(ny):
        for i in range(nx):
            k=j*(nx+1)+i;ff.append((k,k+1,k+nx+2,k+nx+1))
    o=mesh('Handwoven market hanging',v,ff,mat)
    for p in o.data.polygons:
        p.use_smooth=True
        for k in p.loop_indices:
            i=o.data.loops[k].vertex_index;o.data.uv_layers.active.data[k].uv=((i%(nx+1))/nx,1-(i//(nx+1))/ny)
    m=o.modifiers.new('Textile thickness','SOLIDIFY');m.thickness=.012
for i,x in enumerate([-18,-15.15,-12.3,-9.45]):
    y=-7.65
    for dx in [-1.12,1.12]:
        beam('Market slender cedar post',(x+dx,y-1,pz),(x+dx,y-1,pz+2.35),.055,.046,cedar)
        beam('Market canopy tie',(x+dx,y-1,pz+2.35),(x+dx,ay-.30,pz+2.7),.033,.033,cedar)
    cloth('Market canopy',x,y,pz+2.45,2.65,2.7,linen if i%2 else fabric)
    cube('Merchant counter',(x,y,pz+.83),(2.20,.75,.15),cedar,.035)
    for dx in [-.86,.86]:
        for dy in [-.28,.28]:beam('Counter leg',(x+dx,y+dy,pz),(x+dx,y+dy,pz+.78),.065,.055,cedar)
    for j in range(5):jar(x-.86+j*.42,y,pz+.91,random.uniform(.32,.54))
    hanging_rug(x+.25,ay-.42,pz+2.54,.87,1.66,rug1 if i%2 else rug2)
# Octagonal fountain: solid basin with inner water surface and tiled rim.
fx,fy=-15.3,-12.4
water=bpy.data.materials.new('Fountain water');water.use_nodes=True;bs=water.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.045,.18,.19,1);bs.inputs['Roughness'].default_value=.13;bs.inputs['Transmission Weight'].default_value=.7
def lathe(name,x,y,z,profile,mat,n=48):
    v=[];f=[]
    for radius,h in profile:
        for i in range(n):
            a=i*math.tau/n;v.append((x+radius*math.cos(a),y+radius*math.sin(a),z+h))
    for j in range(len(profile)-1):
        for i in range(n):f.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    o=mesh(name,v,f,mat)
    for p in o.data.polygons:p.use_smooth=(n>12)
    return o
lathe('Fountain | carved octagonal basin',fx,fy,pz,[(0,0),(1.22,0),(1.27,.1),(1.23,.43),(1.31,.48),(1.31,.58),(1.09,.58),(1.05,.14),(0,.14)],cream,8)
lathe('Fountain | water',fx,fy,pz,[(0,.43),(1.12,.43)],water,8)
lathe('Fountain | carved central stem',fx,fy,pz,[(.42,.12),(.42,.25),(.25,.36),(.18,.70),(.37,.84),(.42,.93),(.35,.99),(0,.99)],cream)
for i in range(8):
    a=math.tau*i/8;jar(fx+1.75*math.cos(a),fy+1.75*math.sin(a),pz,.45)
# Foreground pottery and rugs on a low display wall, outside the road.
cube('Caravan rest | low display bench',(-4.3,-22,.37),(3.1,.75,.73),stone,.06)
hanging_rug(-4.5,-22.40,.73,1.24,.68,rug2)
hanging_rug(-3.2,-22.40,.73,1.10,.68,rug1)
for x in [-5.4,-4.7,-3.8]:jar(x,-21.95,.74,random.uniform(.55,.85))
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
hero=camera('01 | Caravan approach',(-13,-31,5.4),(0,8,5.4),32)
street=camera('02 | Gate and market',(-20,-18,2.8),(-7,-3,3.0),32)
overview=camera('03 | City overview',(78,-73,62),(4,30,8),43)
scene.camera=hero;scene.render.engine='CYCLES';scene.cycles.samples=64;scene.cycles.use_denoising=True
scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX'
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'ziri-city.blend'))
(OUT/'asset-report.json').write_text(json.dumps({'external_buildings':assets,'scan_assets':sources,'dwelling_instances':len(positions),'mesh_objects':sum(o.type=='MESH' for o in scene.objects),'note':'Detailed entrance art candidate: graded paved streets, market terrace, vaulted arcade, ceramic inlay and woven UV textiles. Building shells may not have navigable interiors. No NPCs, animation or collisions yet.'},indent=2))
for c,label in [(hero,'01-approach'),(street,'02-market'),(overview,'03-overview')]:
    scene.camera=c;scene.render.filepath=str(OUT/(label+'.png'));bpy.ops.render.render(write_still=True)
