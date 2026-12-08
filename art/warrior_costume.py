# Original costume geometry for Ziri, based on the supplied warrior reference.
# Executed inside character.py after the anatomical rig and before animation.
ochre=shader('Mantle | golden ochre woven wool',(.32,.155,.045),.89,weave=True)
undyed=shader('Surcoat | thick unbleached linen',(.53,.43,.30),.9,weave=True)
madder=shader('Border | faded madder dye',(.30,.078,.04),.87,weave=True)
mail=shader('Armor | dark wrought mail',(.105,.11,.105),.52,.68)
hide=shader('Shield | aged embossed hide',(.22,.098,.045),.75)
# Actual interwoven links, one batched mesh with smooth normals.
def mail_band(name,z0,z1,rx0,ry0,rx1,ry1,rows,cols,center_y=0):
    v=[];f=[];major=.0067;minor=.0015;seg=10;cross=5
    for j in range(rows):
        t=j/max(1,rows-1);z=z0+(z1-z0)*t
        rx=rx0+(rx1-rx0)*t;ry=ry0+(ry1-ry0)*t
        for i in range(cols):
            a=(i+.5*(j%2))*math.tau/cols
            c=Vector((rx*math.cos(a),center_y+ry*math.sin(a),z))
            tang=Vector((-rx*math.sin(a),ry*math.cos(a),0)).normalized()
            normal=Vector((math.cos(a)/rx,math.sin(a)/ry,0)).normalized()
            vertical=Vector((0,0,1));tilt=.40*(-1 if j%2 else 1)
            u=tang;w=vertical*math.cos(tilt)+normal*math.sin(tilt);n=u.cross(w).normalized()
            start=len(v)
            for k in range(seg):
                b=k*math.tau/seg;rad=u*math.cos(b)+w*math.sin(b)
                for q in range(cross):
                    d=q*math.tau/cross;v.append(c+rad*(major+minor*math.cos(d))+n*minor*math.sin(d))
            for k in range(seg):
                for q in range(cross):
                    f.append((start+k*cross+q,start+((k+1)%seg)*cross+q,start+((k+1)%seg)*cross+(q+1)%cross,start+k*cross+(q+1)%cross))
    o=mesh_obj(name,v,f,mail);deform(o);return o
# Fitted mail underlayer and long layered surcoat: front opens below the belt.
def panel(name,z0,z1,start,end,rings,mat,fold=.035):
    v=[];f=[];n=72
    for j,(rx,ry) in enumerate(rings):
        t=j/(len(rings)-1);z=z0+(z1-z0)*t
        for i in range(n+1):
            a=start+(end-start)*i/n;k=1+fold*math.sin(a*13+z*13)+fold*.5*math.sin(a*23-z*8)
            v.append((rx*k*math.cos(a),ry*k*math.sin(a),z))
    for j in range(len(rings)-1):
        for i in range(n):
            k=j*(n+1)+i;f.append((k,k+1,k+n+2,k+n+1))
    o=mesh_obj(name,v,f,mat);sol=o.modifiers.new('Wool thickness','SOLIDIFY');sol.thickness=.006;deform(o);return o
# Base shirt remains underneath armor; make it a dark mail-like textile rather than blue.
for o in hero.objects:
    if 'fitted wool tunic' in o.name:
        o.data.materials[0]=mail
    if 'fitted linen trousers' in o.name:o.data.materials[0]=leather
    if 'folded knee-length tunic' in o.name or 'embroidered lower hem' in o.name:
        o.hide_render=True
        # remove obsolete garment from source and GLB
        o.hide_set(True)
# Full chain skirt with rust-red underlayer, separated from trousers.
ringcloth('Layered madder under-tunic',[(.63,.244,.157,0,0),(.72,.23,.15,0,0),(.88,.205,.135,0,0),(1.02,.185,.126,0,0)],madder,.05)
ringcloth('Mail skirt backing',[(.70,.242,.16,0,0),(.78,.228,.151,0,0),(.95,.205,.142,0,0),(1.02,.192,.132,0,0)],mail,.025)
mail_band('Interlinked chainmail | skirt',.715,.96,.248,.166,.207,.147,22,82)
mail_band('Interlinked chainmail | chest',1.14,1.39,.19,.132,.222,.145,21,80)
for side,a,b in [('right',-math.pi/2+.10,math.pi/2-.06),('left',math.pi/2+.06,3*math.pi/2-.10)]:
    panel('Split beige surcoat '+side,.80,1.43,a,b,[(.246,.174),(.222,.158),(.195,.145),(.199,.153),(.222,.162),(.23,.145)],undyed,.035)
    for ang in [a,b]:
        panel('Madder woven edge '+side,.80,1.43,ang-.027,ang+.027,[(.251,.179),(.227,.163),(.200,.15),(.204,.158),(.227,.167),(.235,.15)],madder,.035)
# Remove simple head-wrap rings and replace them with overlapping diagonal bands.
for o in list(hero.objects):
    if 'wrapped linen fold' in o.name or 'turban crown' in o.name:bpy.data.objects.remove(o,do_unlink=True)
ringcloth('Pale inner head wrap',[(1.655,hx*.98,hy*.99,0,cy),(1.70,hx+.014,hy+.019,0,cy),(1.79,hx+.004,hy+.012,0,cy),(1.824,.025,.025,0,cy)],undyed,.027,bone='head')
for j in range(7):
    n=100;v=[];f=[]
    for row in range(7):
        t=row/6
        for i in range(n):
            a=i*math.tau/n;z=1.675+j*.021+(t-.5)*.043+.025*math.sin(a+j*.46)
            radius=1-.12*(j/6)**2+.028*math.sin(t*math.pi)
            v.append(((hx+.031)*radius*math.cos(a),cy+(hy+.032)*radius*math.sin(a),z))
    for row in range(6):
        for i in range(n):f.append((row*n+i,row*n+(i+1)%n,(row+1)*n+(i+1)%n,(row+1)*n+i))
    o=mesh_obj('Diagonal indigo turban fold %02d'%j,v,f,indigo);sol=o.modifiers.new('Fold thickness','SOLIDIFY');sol.thickness=.004;deform(o,False,'head')
ringcloth('Indigo turban crown',[(1.78,hx*.99,hy,0,cy),(1.817,hx*.71,hy*.71,0,cy),(1.84,.003,.003,0,cy)],indigo,.035,bone='head')
# Layered neck scarf. Its drape is asymmetric with broad folds.
for j in range(4):
    ringcloth('Pale neck wrap fold '+str(j),[(1.46+j*.023,.118,.098,0,0),(1.48+j*.023,.13,.115,0,0)],undyed,.045,bone='neck01')
for j in range(4):
    ringcloth('Indigo scarf fold '+str(j),[(1.37+j*.025,.17-j*.008,.14-j*.006,0,0),(1.40+j*.025,.182-j*.008,.152-j*.006,0,0)],indigo,.06,bone='spine01')
# Sculpted shoulder mantle and long back cape. Continuous high-density cloth, not cylinders.
def cape_piece(name,start,end,z_top,z_bottom,mat,rows=45,cols=86,wide=.43,t0=0,t1=1):
    v=[];f=[]
    for j in range(rows+1):
        t=t0+(t1-t0)*j/rows
        for i in range(cols+1):
            u=i/cols;a=start+(end-start)*u
            rx=.20+(wide-.20)*t**.8;ry=.15+.19*t
            z=z_top+(z_bottom-z_top)*t+.06*math.cos(a)*math.sin(t*math.pi)+.028*math.sin(10*a+3*t)*t
            k=1+(.04+.12*t)*math.sin(11*a+2*t)+.035*math.cos(21*a-4*t)
            v.append((rx*k*math.cos(a),ry*k*math.sin(a)+.045*t,z))
    for j in range(rows):
        for i in range(cols):k=j*(cols+1)+i;f.append((k,k+1,k+cols+2,k+cols+1))
    o=mesh_obj(name,v,f,mat);s=o.modifiers.new('Heavy wool thickness','SOLIDIFY');s.thickness=.007
    deform(o,False,'spine02');return o
cape_piece('Long ochre wool mantle',-.06,math.pi+.10,1.42,.27,ochre,52,96,.49)
cape_piece('Shoulder cape | overlapping drape',-.72,math.pi+.72,1.46,1.18,ochre,20,90,.32)
stripe=cape_piece('Mantle contrasting lower stripe',-.06,math.pi+.10,1.42,.27,indigo,8,96,.497,.88,.94)
for v in stripe.data.vertices:v.co.y+=.004
# Rigid leather belt and harness with hand-cut stitching and metal fittings.
def ribbon(name,points,width,mat,bone='spine02'):
    v=[];f=[]
    for i,p in enumerate(points):
        p=Vector(p);d=Vector(points[min(i+1,len(points)-1)])-Vector(points[max(i-1,0)])
        side=Vector((d.z,0,-d.x)).normalized()*width/2
        v.extend([p-side,p+side])
    for i in range(len(points)-1):k=i*2;f.append((k,k+1,k+3,k+2))
    o=mesh_obj(name,v,f,mat);s=o.modifiers.new('Leather thickness','SOLIDIFY');s.thickness=.009;deform(o,False,bone);return o
ribbon('Diagonal sword baldric',[(-.19,-.141,1.41),(-.13,-.177,1.32),(-.02,-.181,1.20),(.10,-.18,1.08),(.20,-.145,1.01)],.049,leather)
ribbon('Hanging belt tab',[(-.13,-.18,1.04),(-.16,-.18,.92),(-.17,-.18,.80)],.035,leather,'spine04')
ribbon('Secondary waist strap',[(-.19,-.115,.96),(-.10,-.174,.94),(.05,-.18,.95),(.19,-.12,.99)],.044,leather,'spine04')
for j in range(7):sphere('Baldric bronze rivet',(-.15+j*.041,-.189,1.36-j*.045),(.006,.004,.006),bronze,'spine02')
sphere('Mantle bronze brooch',(-.15,-.15,1.40),(.035,.013,.035),bronze,'spine02')
# Segmented forearm leather and calf cuffs sampled in rest pose so they follow the anatomy.
for side in ['L','R']:
    b=rigdata['bones']['lowerarm01.'+side];a=joints[b['head']];end=joints[rigdata['bones']['wrist.'+side]['head']]
    axis=(end-a).normalized();u=axis.cross(Vector((0,1,0))).normalized();v=axis.cross(u).normalized()
    for j in range(3):
        center=a.lerp(end,.36+j*.20);rad=.050-j*.006;vs=[];fs=[]
        for t in [-.015,.015]:
            for i in range(40):
                k=i*math.tau/40;vs.append(center+axis*t+rad*(u*math.cos(k)+v*math.sin(k)))
        for i in range(40):fs.append((i,(i+1)%40,(i+1)%40+40,i+40))
        o=mesh_obj('Leather bracer band '+side,vs,fs,leather);s=o.modifiers.new('Leather thickness','SOLIDIFY');s.thickness=.007;deform(o)
# Remove old circular back shield; the new reference-inspired shield is attached after posing.
for o in list(hero.objects):
    if 'wooden round shield' in o.name or 'shield iron edging' in o.name or 'raised iron umbo' in o.name or o.name.startswith('Shield rivet') or o.hide_render:
        bpy.data.objects.remove(o,do_unlink=True)
# Equipment in pose space, converted back into bone rest space for animation/export.
def posed_bind(o,bone):
    p=rig.pose.bones[bone];inv=(p.matrix@p.bone.matrix_local.inverted()).inverted()
    for vert in o.data.vertices:vert.co=inv@vert.co
    deform(o,False,bone);return o
def posed_mesh(name,v,f,mat,bone):
    return posed_bind(mesh_obj(name,v,f,mat),bone)
def posed_tube(name,a,b,r1,r2,mat,bone,n=32):
    a,b=Vector(a),Vector(b);axis=(b-a).normalized();u=axis.cross(Vector((0,1,0)))
    if u.length<.01:u=axis.cross(Vector((1,0,0)))
    u.normalize();w=axis.cross(u).normalized()
    v=[c+r*(u*math.cos(i*math.tau/n)+w*math.sin(i*math.tau/n)) for c,r in [(a,r1),(b,r2)] for i in range(n)]
    f=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+[tuple(reversed(range(n))),tuple(range(n,2*n))]
    return posed_mesh(name,v,f,mat,bone)
def add_pose_equipment():
    bpy.context.view_layer.update()
    # Shield on the left forearm: curved asymmetric outline, inset bands, bronze bosses.
    bone='lowerarm01.L';p=rig.pose.bones[bone];wrist=rig.pose.bones['wrist.L'].head
    cx=wrist.x;cy=wrist.y-.13;cz=wrist.z+.07
    def contour(a):
        return (.235*(1-.12*math.cos(2*a)+.055*math.sin(5*a)),.345*(1+.055*math.cos(3*a)))
    n=100;v=[];f=[]
    for r,depth in [(0.001,.055),(.45,.043),(.82,.018),(1,0),(1,-.027),(.82,-.037),(.001,-.04)]:
        for i in range(n):
            a=i*math.tau/n;rx,rz=contour(a);v.append((cx+r*rx*math.cos(a),cy-depth,cz+r*rz*math.sin(a)))
    for j in range(6):
        for i in range(n):f.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    posed_mesh('Carved asymmetric leather shield',v,f,hide,bone)
    for radius in [.84,.94,.98]:
        for i in range(50):
            a=i*math.tau/50;b=(i+1)*math.tau/50;ra,rz=contour(a);rb,sz=contour(b)
            posed_tube('Embossed shield border',(cx+radius*ra*math.cos(a),cy-.025,cz+radius*rz*math.sin(a)),(cx+radius*rb*math.cos(b),cy-.025,cz+radius*sz*math.sin(b)),.003,.003,bronze,bone,6)
    for z in [-.19,0,.19]:
        for x in ([-.085,.085] if z else [0]):
            rr=.041 if z==0 else .024
            posed_tube('Bronze shield fitting',(cx+x,cy-.025,cz+z),(cx+x,cy-.06,cz+z),rr,rr*.7,bronze,bone,24)
    # Repeating engraved lozenges and chevrons in the leather field.
    for i in range(12):
        a=i*math.tau/12
        def pt(t,r):
            rx,rz=contour(t);return (cx+r*rx*math.cos(t),cy-.04,cz+r*rz*math.sin(t))
        diamond=[pt(a,.60),pt(a+.11,.72),pt(a,.82),pt(a-.11,.72)]
        for j in range(4):posed_tube('Embossed geometric lozenge',diamond[j],diamond[(j+1)%4],.0023,.0023,leather,bone,6)
    # Sheathed sword hangs from the waist, with bronze chape and guard.
    bone='spine04'
    h=Vector((.21,-.105,1.08));tip=Vector((.38,.025,.38));axis=(tip-h).normalized()
    posed_tube('Leather-covered sword scabbard',h,tip,.037,.023,leather,bone,12)
    posed_tube('Scabbard bronze chape',tip-axis*.09,tip,.029,.023,bronze,bone,12)
    posed_tube('Sword hilt',h-axis*.14,h,.022,.021,leather,bone,16)
    posed_tube('Sword crossguard',h+Vector((-.075,0,0)),h+Vector((.075,0,0)),.014,.014,bronze,bone,12)
    posed_tube('Sword bronze pommel',h-axis*.17,h-axis*.135,.031,.024,bronze,bone,16)
    # Spear in the right hand, visual prop only.
    bone='wrist.R';hand=rig.pose.bones[bone].head
    a=Vector((hand.x,hand.y-.02,.045));b=Vector((hand.x,hand.y-.02,2.18))
    posed_tube('Ash spear shaft',a,b,.016,.014,leather,bone)
    posed_tube('Spear socket',b-Vector((0,0,.12)),b+Vector((0,0,.04)),.023,.025,iron,bone)
    v=[(b.x,b.y,b.z+.27),(b.x-.048,b.y,b.z+.07),(b.x,b.y,b.z-.01),(b.x+.048,b.y,b.z+.07),(b.x,b.y-.015,b.z+.085),(b.x,b.y+.015,b.z+.085)]
    posed_mesh('Forged leaf spearhead',v,[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)],iron,bone)
