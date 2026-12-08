import bpy, math, random, os, urllib.request, json
import numpy as np
from mathutils import Vector
from mathutils.noise import fractal
random.seed(641)
OUT=os.path.abspath("game/assets/generated")
os.makedirs(OUT,exist_ok=True)
CACHE=os.path.abspath("build/source_assets")
os.makedirs(CACHE,exist_ok=True)
def clear():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
def fetch(url, dest):
    if not os.path.exists(dest):
        req=urllib.request.Request(url,headers={'User-Agent':'ZiriGameStudio/0.1 (asset build)'})
        with urllib.request.urlopen(req,timeout=25) as f, open(dest+'.tmp','wb') as out:out.write(f.read())
        os.replace(dest+'.tmp',dest)
    return dest
def pbr(name,col,asset=None,rough=.85,metal=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    if asset:
        try:
            req=urllib.request.Request('https://api.polyhaven.com/files/'+asset,headers={'User-Agent':'ZiriGameStudio/0.1'})
            with urllib.request.urlopen(req,timeout=15) as f: data=json.load(f)
            for key,port in [('diff','Base Color'),('nor_gl','Normal'),('rough','Roughness')]:
                if key not in data:continue
                formats=data[key]['1k']; fmt=next((k for k in ['jpg','png'] if k in formats),None)
                if not fmt:continue
                url=formats[fmt]['url']; im=bpy.data.images.load(fetch(url,os.path.join(CACHE,asset+'_'+key+'.'+fmt)),check_existing=True)
                if key!='diff':im.colorspace_settings.name='Non-Color'
                n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=im
                if key=='nor_gl':
                    normal=m.node_tree.nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.85
                    m.node_tree.links.new(n.outputs['Color'],normal.inputs['Color']);m.node_tree.links.new(normal.outputs['Normal'],p.inputs['Normal'])
                else:m.node_tree.links.new(n.outputs['Color'],p.inputs[port])
        except Exception as e: print('PBR fallback',asset,e)
    if not p.inputs['Base Color'].is_linked and asset:
        # Deterministic baked grain, exported even when external source is unavailable.
        rng=np.random.default_rng(sum(ord(c) for c in name)); n=512
        grain=rng.normal(0,.045,(n,n))
        yy,xx=np.mgrid[0:n,0:n]; grain+=.055*np.sin(xx*.045+np.sin(yy*.04)*2)+.035*np.cos(yy*.13+xx*.035)
        pix=np.ones((n,n,4),dtype=np.float32)
        for k in range(3):pix[:,:,k]=np.clip(col[k]+grain,0,1)
        im=bpy.data.images.new(name+' grain',width=n,height=n);im.pixels.foreach_set(pix.ravel());im.pack()
        node=m.node_tree.nodes.new('ShaderNodeTexImage');node.image=im;m.node_tree.links.new(node.outputs['Color'],p.inputs['Base Color'])
    return m
earth=pbr('Ochre earth',(.42,.30,.19),'dry_ground_rocks')
stone=pbr('Weathered sandstone',(.53,.40,.26),'sandstone_blocks_04')
plaster=pbr('Earthen plaster',(.58,.42,.27),'rough_plaster_02')
wood=pbr('Aged cedar',(.19,.105,.05),'medieval_wood')
leaf=pbr('Olive foliage',(.20,.25,.085));leaf2=pbr('Dry foliage',(.29,.30,.12))
grass=pbr('Esparto grass',(.43,.40,.19)); cloth=pbr('Indigo wool',(.035,.095,.15),'fabric_pattern_07')
linen=pbr('Natural linen',(.61,.48,.30)); leather=pbr('Worn leather',(.12,.06,.025)); skin=pbr('Skin',(.39,.21,.115),rough=.56)
iron=pbr('Forged iron',(.25,.24,.21),rough=.37,metal=.8);brass=pbr('Brass',(.50,.29,.08),rough=.38,metal=.7);hair=pbr('Dark hair',(.035,.021,.015));red=pbr('Madder dyed textile',(.27,.055,.033))
def uv_world(o,scale=1.5):
    if not o.data.uv_layers: o.data.uv_layers.new()
    uv=o.data.uv_layers.active.data
    for p in o.data.polygons:
        a=max(range(3),key=lambda i:abs(p.normal[i])); inds=[i for i in range(3) if i!=a]
        for j in p.loop_indices:
            v=o.data.vertices[o.data.loops[j].vertex_index].co
            uv[j].uv=(v[inds[0]]/scale,v[inds[1]]/scale)
def cube(name,loc,dim,m,b=.045):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);uv_world(o)
    if b: mod=o.modifiers.new('Soft worn edges','BEVEL');mod.width=b;mod.segments=2
    return o
def ball(name,loc,dim,m,seg=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=12,location=loc);o=bpy.context.object;o.name=name;o.scale=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m);uv_world(o)
    for p in o.data.polygons:p.use_smooth=True
    return o
def beam(name,a,b,r1,r2,m,n=12):
    a,b=Vector(a),Vector(b);d=b-a
    bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=r1,radius2=r2,depth=d.length,location=(a+b)*.5)
    o=bpy.context.object;o.name=name;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.data.materials.append(m);uv_world(o)
    for p in o.data.polygons:p.use_smooth=True
    return o
def mesh(name,v,f,m):
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o);o.data.materials.append(m);uv_world(o);return o
def height(x,y):
    # A level settlement merges into foothills, ravines and distant ridges.
    edge=min(1,max(0,(math.hypot(x*.9,y*.72)-29)/24))
    return .15*math.sin(x*.15)*math.sin(y*.19)+edge*(3.0+4.0*fractal(Vector((x*.032,y*.032,.8)),1.0,2.1,4)+3.0*math.sin(x*.035+y*.04)**2)
def terrain():
    n=160; step=1.5
    v=[((i-n/2)*step,(j-n/2)*step,height((i-n/2)*step,(j-n/2)*step)) for j in range(n+1) for i in range(n+1)]
    f=[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)]
    o=mesh('COL_Terrain',v,f,earth)
    for p in o.data.polygons:p.use_smooth=True
def arch(name,x,y,z,w,h,depth,m):
    # Horseshoe-inspired masonry arch built as individual wedge stones.
    radius=w/2; center=z+h-radius
    for k in range(18):
        a=k*math.pi/18; b=(k+1)*math.pi/18-.012
        verts=[(x+r*math.cos(t),y+d,center+r*math.sin(t)) for d in [-depth/2,depth/2] for r,t in [(radius,a),(radius+.28,a),(radius+.28,b),(radius,b)]]
        mesh(name,verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    for s in [-1,1]:cube(name,(x+s*(radius+.14),y,(z+center)/2),(.28,depth,center-z),m)
def house(x,y,w,d,h):
    z=height(x,y);front=y-d/2
    cube('COL_house',(x,y,z+h/2),(w,d,h),plaster)
    cube('Stone plinth',(x,y,z+.32),(w+.12,d+.12,.64),stone)
    cube('Roof coping',(x,y,z+h),(w+.24,d+.24,.22),stone)
    for s in [-1,1]:
        cube('Parapet',(x+s*(w/2-.12),y,z+h+.33),(.24,d,.6),plaster)
        cube('Parapet',(x,y+s*(d/2-.12),z+h+.33),(w,.24,.6),plaster)
    cube('Door recess',(x,front-.035,z+1.02),(1.05,.08,2.04),leather)
    for j in range(6):cube('Door planks',(x-.46+j*.185,front-.09,z+.98),(.17,.08,1.94),wood,.012)
    arch('Door voussoir',x,front-.14,z,1.12,2.1,.22,stone)
    for xx in [x-w*.29,x+w*.29]:
        cube('Window recess',(xx,front-.055,z+h*.66),(.58,.10,.7),leather,.015)
        for i in [-1,0,1]:cube('Window grille',(xx+i*.17,front-.14,z+h*.66),(.032,.06,.66),wood,.003)
    for i in range(5):cube('Roof timber',(x-w*.4+i*w*.2,front-.16,z+h-.3),(.14,.46,.17),wood,.02)
def wall(x,y,w,d,h):
    cube('COL_Rampart',(x,y,h/2),(w,d,h),stone,.08)
    cube('Wall coping',(x,y,h),(w+.14,d+.14,.22),plaster)
    count=int(max(w,d)/1.4)
    for i in range(count):
        t=(i+.5)/count-.5
        cube('Merlon',(x+t*w if w>d else x,y+t*d if d>w else y,h+.5),(.8 if w>d else d,.8 if d>w else d,.9),stone,.04)
def tree(x,y):
    z=height(x,y);h=random.uniform(2.4,4.2)
    a=(x,y,z);b=(x+.18,y,z+h*.54)
    beam('Gnarled trunk',a,b,.18,.09,wood)
    for i in range(5):
        ang=i*math.tau/5+random.random()*.6;r=random.uniform(.7,1.5);c=(x+r*math.cos(ang),y+r*math.sin(ang),z+h*random.uniform(.72,.95))
        beam('Branch',b,c,.075,.025,wood)
        for j in range(3):
            o=ball('Olive canopy',(c[0]+random.uniform(-.45,.45),c[1]+random.uniform(-.45,.45),c[2]+random.uniform(-.2,.3)),(.72,.65,.53),random.choice([leaf,leaf2]),12)
            for q in o.data.vertices:q.co*=random.uniform(.88,1.12)
def jar(x,y,z):
    beam('Terracotta amphora',(x,y,z),(x,y,z+.16),.14,.24,red)
    ball('Amphora belly',(x,y,z+.32),(.25,.25,.29),red)
    beam('Amphora neck',(x,y,z+.51),(x,y,z+.65),.11,.15,red)
def canopy(x,y):
    for dx in [-1.6,1.6]:
        for dy in [-1.1,1.1]:beam('Market post',(x+dx,y+dy,0),(x+dx,y+dy,2.7),.055,.055,wood)
    v=[];f=[]
    for j in range(13):
        for i in range(17):
            u=i/16; t=j/12;v.append((x+(u-.5)*3.5,y+(t-.5)*2.5,2.72-.24*math.sin(math.pi*u)*math.sin(math.pi*t)+.035*math.cos(t*math.pi*8)))
    for j in range(12):
        for i in range(16):k=j*17+i;f.append((k,k+1,k+18,k+17))
    o=mesh('Woven awning',v,f,linen);sol=o.modifiers.new('Cloth thickness','SOLIDIFY');sol.thickness=.025
    cube('Market table',(x,y,.85),(2.6,.85,.13),wood)
    for dx in [-1,1]:
        for dy in [-.3,.3]:cube('Table leg',(x+dx,y+dy,.4),(.12,.12,.8),wood)
    for dx in [-.8,0,.8]:jar(x+dx,y,.92)
def export(name):
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,name+'.glb'),export_format='GLB',export_apply=True)
clear();terrain()
for side in [-1,1]:
    for y in [-12,-3,7,17]:
        house(side*random.uniform(7,10),y,random.uniform(4.5,6),random.uniform(4,5.8),random.uniform(3.2,4.6))
wall(-12,-22,19,1.25,4.2);wall(12,-22,19,1.25,4.2)
wall(-21,0,1.25,44,4.2);wall(21,0,1.25,44,4.2);wall(0,22,42,1.25,4.2)
for x in [-19,19,-3.3,3.3]:
    cube('COL_gate_tower',(x,-22,3.1),(3.8,4,6.2),stone)
    cube('Tower coping',(x,-22,6.25),(4.1,4.3,.28),plaster)
    for dx in [-1.6,0,1.6]:
        for dy in [-1.85,1.85]:cube('Tower merlon',(x+dx,-22+dy,6.65),(.7,.5,.75),stone)
arch('Gate arch',0,-22,0,3.3,4.5,.9,stone)
cube('Gate lintel',(0,-22,4.85),(4.5,1.1,.55),stone)
for x in [-3.5,3.5]:
    for y in [-8,3,13]:canopy(x,y)
for i in range(55):
    x=random.uniform(-87,87);y=random.uniform(-87,87)
    if abs(x)<25 and abs(y)<27:continue
    tree(x,y)
for i in range(120):
    x=random.uniform(-104,104);y=random.uniform(-104,104)
    if abs(x)<23 and abs(y)<25:continue
    z=height(x,y)
    o=ball('Weathered rock',(x,y,z+.18),(random.uniform(.25,1.3),random.uniform(.3,.8),random.uniform(.2,.7)),stone,12)
    for q in o.data.vertices:q.co*=random.uniform(.77,1.23)
# Clustered dry grass: one batch instead of hundreds of separate draw calls.
v=[];f=[]
for i in range(1600):
    x=random.uniform(-82,82);y=random.uniform(-82,82)
    if abs(x)<23 and abs(y)<25:continue
    z=height(x,y)
    for j in range(5):
        a=random.uniform(0,math.tau);h=random.uniform(.12,.42);w=.035;k=len(v)
        v.extend([(x-w*math.cos(a),y-w*math.sin(a),z),(x+w*math.cos(a),y+w*math.sin(a),z),(x+.12*math.sin(a),y+.12*math.cos(a),z+h)])
        f.append((k,k+1,k+2));f.append((k+2,k+1,k))
mesh('Esparto clusters',v,f,grass)
export('world');clear()
# Anatomical face from CC0 MakeHuman mesh, with original modeled garments.
def face():
    try:
        src=fetch('https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data/3dobjs/base.obj',os.path.join(CACHE,'makehuman.obj'))
        vs=[];fs=[];group=''
        for line in open(src):
            p=line.split()
            if not p:continue
            if p[0]=='v':vs.append(tuple(map(float,p[1:4])))
            elif p[0]=='g':group=p[1]
            elif p[0]=='f' and group=='body':fs.append(tuple(int(a.split('/')[0])-1 for a in p[1:]))
        ids=set(i for f in fs for i in f); ymin=min(vs[i][1] for i in ids); ymax=max(vs[i][1] for i in ids);s=1.78/(ymax-ymin)
        fs=[f for f in fs if min((vs[i][1]-ymin)*s for i in f)>1.49]
        ids=sorted(set(i for f in fs for i in f)); mp={i:j for j,i in enumerate(ids)}
        o=mesh('Anatomical face',[(vs[i][0]*s,-vs[i][2]*s,(vs[i][1]-ymin)*s) for i in ids],[tuple(mp[i] for i in f) for f in fs],skin)
        for p in o.data.polygons:p.use_smooth=True
        sub=o.modifiers.new('Facial surface','SUBSURF');sub.levels=1
    except Exception as e:
        print('Face fallback',e);ball('Head',(0,0,1.66),(.105,.10,.135),skin)
def garment(name,rings,m,n=40):
    v=[]
    for z,rx,ry in rings:
        for i in range(n):
            t=i*math.tau/n;fold=1+.035*math.cos(9*t+z*13)+.022*math.sin(5*t-z*8)
            v.append((rx*math.cos(t)*fold,ry*math.sin(t)*fold,z))
    f=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(rings)-1) for i in range(n)]
    f.extend([tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))])
    o=mesh(name,v,f,m)
    for p in o.data.polygons:p.use_smooth=True
    return o
face()
garment('Indigo tunic',[(.67,.31,.20),(.83,.27,.18),(1.03,.185,.135),(1.22,.21,.15),(1.42,.25,.14),(1.50,.11,.09)],cloth)
garment('Leather waist belt',[(.99,.20,.15),(1.06,.20,.15)],leather)
cube('Buckle',(0,-.153,1.025),(.075,.025,.06),brass,.012)
garment('Wrapped turban',[(1.72,.109,.115),(1.77,.122,.125),(1.82,.106,.106),(1.855,.055,.06)],linen)
for i in range(4):garment('Turban fold',[(1.735+i*.024,.116,.118),(1.75+i*.024,.123,.123)],linen)
ball('Beard',(0,-.075,1.55),(.072,.048,.045),hair)
for side,tag in [(-1,'L'),(1,'R')]:
    a=(side*.25,0,1.40);b=(side*.32,0,1.14);c=(side*.34,-.025,.94)
    beam('Sleeve_'+tag,a,b,.115,.087,cloth,24);beam('Bracer_'+tag,b,c,.08,.058,leather,24)
    ball('Hand_'+tag,(side*.34,-.025,.91),(.052,.04,.075),skin)
    beam('Leg_'+tag,(side*.13,0,.82),(side*.125,0,.42),.095,.075,linen,24)
    beam('Boot_'+tag,(side*.125,0,.46),(side*.13,0,.12),.078,.065,leather,24)
    ball('Foot_'+tag,(side*.13,-.055,.085),(.078,.145,.085),leather)
# Back-mounted round shield and diagonal sword in scabbard.
o=beam('Shield',(0,.17,1.21),(0,.23,1.21),.31,.31,wood,48)
beam('Shield rim',(0,.23,1.21),(0,.245,1.21),.31,.30,iron,48)
ball('Shield boss',(0,.25,1.21),(.075,.055,.075),iron)
beam('Sword scabbard',(-.25,.12,.93),(-.39,.18,.35),.034,.022,leather)
beam('Sword grip',(-.25,.12,.93),(-.21,.105,1.08),.023,.023,wood)
beam('Sword guard',(-.31,.12,.96),(-.18,.12,.96),.018,.018,brass)
export('avatar')
