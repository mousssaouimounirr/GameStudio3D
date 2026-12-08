import bpy, math, random, os
from mathutils import Vector
random.seed(43)
OUT=os.path.abspath("game/assets/generated")
os.makedirs(OUT,exist_ok=True)
def clear():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
def mat(name,c):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=.85
    return m
grass=mat('Meadow',(.18,.32,.12)); stone=mat('Limestone',(.46,.43,.36)); wood=mat('Oak',(.19,.10,.045));leaf=mat('Pine',(.065,.19,.11));roof=mat('Terracotta',(.43,.13,.07));path=mat('Gravel',(.48,.38,.26));cloth=mat('Blue linen',(.06,.19,.30));skin=mat('Skin',(.55,.32,.19));metal=mat('Steel',(.32,.35,.37))
def cube(name,loc,scale,m,bevel=.04):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
    if bevel:
        b=o.modifiers.new('Edges','BEVEL');b.width=bevel;b.segments=2
    return o
def cone(name,loc,r1,r2,depth,m,n=10):
    bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=r1,radius2=r2,depth=depth,location=loc);o=bpy.context.object;o.name=name;o.data.materials.append(m);return o
def sphere(name,loc,scale,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,location=loc);o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(m)
    for p in o.data.polygons:p.use_smooth=True
    return o
def export(name):
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,name+'.glb'),export_format='GLB',export_apply=True)
clear()
cube('Ground',(0,0,-.3),(80,80,.6),grass)
cube('Path',(0,0,.015),(4,65,.03),path,0)
for side in [-1,1]:
    for y in [-12,-3,9,20]:
        x=side*random.uniform(6,9)
        cube('House',(x,y,1.5),(4,5,3),stone)
        o=cube('Roof left',(x-.99,y,3.55),(2.65,5.5,.22),roof);o.rotation_euler.y=-.55
        o=cube('Roof right',(x+.99,y,3.55),(2.65,5.5,.22),roof);o.rotation_euler.y=.55
        cube('Door',(x,y-2.52,1),(1,.12,2),wood)
        for dx in [-1.25,1.25]:cube('Window',(x+dx,y-2.53,1.8),(.65,.12,.8),wood)
for i in range(75):
    x=random.uniform(-37,37);y=random.uniform(-37,37)
    if abs(x)<13:continue
    h=random.uniform(3,6)
    cone('Trunk',(x,y,h*.35),.22,.13,h*.7,wood)
    for j in range(3):cone('Pine crown',(x,y,h*(.45+j*.19)),h*(.29-j*.06),0,h*.53,leaf)
for i in range(30):
    x=random.choice([-1,1])*random.uniform(15,35);y=random.uniform(-35,35)
    sphere('Boulder',(x,y,.3),(random.uniform(.4,1.4),.8,.65),stone)
export('world')
clear()
# Placeholder sculpted mannequin: replace with licensed rigged hero in art pass.
sphere('Torso',(0,0,1.18),(.27,.16,.37),cloth)
sphere('Head',(0,0,1.73),(.15,.14,.19),skin)
sphere('Hair',(0,.015,1.82),(.16,.15,.12),wood)
cube('Belt',(0,0,.91),(.48,.31,.09),wood)
for s in [-1,1]:
    sphere('Leg',(s*.115,0,.55),(.12,.12,.35),cloth)
    sphere('Boot',(s*.115,-.04,.17),(.13,.21,.17),wood)
    sphere('Arm',(s*.32,0,1.15),(.105,.105,.29),cloth)
    sphere('Hand',(s*.32,0,.85),(.085,.08,.105),skin)
    sphere('Shoulder',(s*.27,0,1.41),(.16,.16,.12),metal)
export('avatar')
