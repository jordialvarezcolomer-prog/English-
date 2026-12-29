"""KAEL in blocks (original character). Separate rigid parts on an armature. Front = -Y.
usage: kael_blocks.py view[,view] [scale%] [spp] [save]"""
import bpy,sys,math,os
from mathutils import Vector,Quaternion,Matrix,Euler
O=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
def lin(h): return tuple((lambda x:x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4)(int(h[i:i+2],16)/255) for i in (1,3,5))+(1,)
MT={}
def M(n,h,e=0,ro=.62):
    if n not in MT:
        m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=lin(h);b['Roughness'].default_value=ro;b['Emission Color'].default_value=lin(h);b['Emission Strength'].default_value=e;m.diffuse_color=lin(h);MT[n]=m
    return MT[n]
SKIN=M('skin','#c98a5e');HAIR=M('hair','#dcc794');HAIR2=M('hair_dark','#c0a673');TIP=M('storm','#3fd9d2',.7);BEARD=M('beard','#a07a4a');NAVY=M('navy','#27335c');RED=M('trim','#a52e35');UNDER=M('undershirt','#1d1b22');LEATHER=M('leather','#6d432a');LEATH2=M('leather_dark','#452a1c');SASH=M('sash','#7c2036');PANTS=M('trousers','#2c2b31');PATCH=M('patch','#6b5a49');STEEL=M('steel','#aeb8c4',ro=.35);WHITE=M('white','#f5f3ec');BLACK=M('black','#121016');BAND=M('band','#1f6671');GLOVE=M('glove','#211f26')
# ---- skeleton
BONES={'root':((0,0,2.0),(0,0,2.3),None),'torso':((0,0,2.1),(0,0,3.9),'root'),'head':((0,0,4.0),(0,0,5.3),'torso'),'mane_top':((0,.45,5.2),(0,1.05,4.6),'head'),'mane_mid':((0,1.05,4.6),(0,1.15,3.6),'mane_top'),'mane_low':((0,1.15,3.6),(0,1.2,2.4),'mane_mid')}
for s,g in ((1,'L'),(-1,'R')):
    BONES.update({'arm.'+g:((s*1.42,0,3.62),(s*1.86,0,2.85),'torso'),'forearm.'+g:((s*1.86,0,2.85),(s*1.86,0,2.05),'arm.'+g),'fist.'+g:((s*1.86,0,2.05),(s*1.86,0,1.5),'forearm.'+g),'leg.'+g:((s*.55,0,1.98),(s*.55,0,1.05),'root'),'shin.'+g:((s*.55,0,1.05),(s*.55,0,.30),'leg.'+g),'foot.'+g:((s*.55,0,.30),(s*.55,-.55,.12),'shin.'+g),'sash.'+g:((s*.16,-.70,2.05),(s*.28,-.85,1.2),'root'),'band.'+g:((-.66,.35,4.98),(-1.3,.9 if s>0 else .7,4.9 if s>0 else 4.6),'head')})
A=bpy.data.armatures.new('kael_rig');RIG=bpy.data.objects.new('kael_rig',A);S.collection.objects.link(RIG);bpy.context.view_layer.objects.active=RIG;bpy.ops.object.mode_set(mode='EDIT')
for n,(h,t,p) in BONES.items(): e=A.edit_bones.new(n);e.head=h;e.tail=t
for n,(h,t,p) in BONES.items():
    if p:A.edit_bones[n].parent=A.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT');REST={b.name:b.matrix_local.to_quaternion() for b in A.bones};PARTS={}
def add(part,bone,V,F,mat,bev=.05):
    """geometry is collected per part, so every part ends up as one object with its pivot on the joint"""
    me=bpy.data.meshes.new('x');me.from_pydata([tuple(v) for v in V],[],F);me.materials.append(mat);o=bpy.data.objects.new('x',me);S.collection.objects.link(o)
    import bmesh;bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if bev: bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bev,segments=2,profile=.6,affect='EDGES',clamp_overlap=True)
    bm.to_mesh(me);bm.free();PARTS.setdefault((part,bone),[]).append(o)
def box(part,bone,c,s,mat,top=(1,1),rot=(0,0,0),bev=.05,shift=(0,0)):
    R=Euler([math.radians(a) for a in rot]).to_matrix();V=[]
    for z in (-.5,.5):
        k=top if z>0 else (1,1);d=shift if z>0 else (0,0)
        for x,y in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)): V.append(Vector(c)+R@Vector((x*s[0]*k[0]+d[0],y*s[1]*k[1]+d[1],z*s[2])))
    add(part,bone,V,[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat,bev)
def prism(part,bone,P,y0,y1,mat,bev=.012):
    n=len(P);add(part,bone,[(x,y0,z) for x,z in P]+[(x,y1,z) for x,z in P],[tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],mat,bev)
def strip(part,bone,a,b,w,y0,y1,mat):
    d=Vector((b[0]-a[0],b[1]-a[1])).normalized();n=Vector((-d.y,d.x))*w/2;prism(part,bone,[(a[0]-n.x,a[1]-n.y),(b[0]-n.x,b[1]-n.y),(b[0]+n.x,b[1]+n.y),(a[0]+n.x,a[1]+n.y)],y0,y1,mat)
def chain(part,bone_of,P,w,t,mats,r0=1.,r1=.35,tips=1,xdir=None):
    """thick wavy lock made of overlapping blocks along a path"""
    n=len(P)-1
    for i in range(n):
        a,b=Vector(P[i]),Vector(P[i+1]);d=b-a;L=d.length;z=d.normalized();x=Vector(xdir or (1,0,0));x=(x-x.dot(z)*z).normalized();y=z.cross(x);R=Matrix((x,y,z)).transposed();k0=r0+(r1-r0)*(i/n)**1.5;k1=r0+(r1-r0)*((i+1)/n)**1.5
        if i==n-1:k1*=.45
        V=[]
        for q,k in ((-.10*L,k0),(1.06*L,k1)):
            for u,v in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)): V.append(a+R@Vector((u*w*k,v*t*k,q)))
        add(part,bone_of((a+b)/2),V,[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],TIP if i>=n-tips else mats[i%len(mats)],.045)
BOLT=[(-.10,.42),(.20,.42),(.05,.08),(.25,.08),(-.14,-.46),(-.02,-.08),(-.24,-.08)]
def bolt(part,bone,cx,cz,k,y0,y1,mat): prism(part,bone,[(cx+a*k,cz+b*k) for a,b in BOLT],y0,y1,mat)
# ---- torso: V-shaped, wide chest
box('torso','torso',(0,0,3.10),(1.92,1.02,1.62),NAVY,top=(1.42,1.12),bev=.09);box('torso','torso',(0,0,2.16),(1.94,1.04,.40),NAVY,bev=.06)
box('neck','torso',(0,0,3.99),(.74,.66,.30),SKIN);yF=-.60
prism('torso','torso',[(-.52,3.93),(.52,3.93),(0,2.92)],yF-.02,-.40,SKIN);prism('torso','torso',[(-.27,3.10+.26),(.27,3.36),(0,2.92)],yF-.035,-.40,UNDER)
strip('torso','torso',(-.56,3.95),(.02,2.86),.13,yF-.065,-.42,RED);strip('torso','torso',(.56,3.95),(-.14,2.50),.13,yF-.080,-.42,RED)
for s in (1,-1): box('torso','torso',(s*.33,yF+.03,3.62),(.30,.14,.24),SKIN,rot=(0,s*-26,0),bev=.05)       # collar bones / upper chest
strip('strap','torso',(-1.02,3.88),(.98,2.38),.25,yF-.125,-.40,LEATHER);strip('strap','torso',(1.02,3.88),(-.98,2.38),.25,.40,.70,LEATHER);box('strap','torso',(-1.03,0,3.92),(.30,1.30,.12),LEATHER,rot=(0,-8,0))
box('strap','torso',(-.52,yF-.13,3.505),(.34,.08,.34),STEEL,rot=(0,37,0),bev=.03);box('strap','torso',(-.52,yF-.15,3.505),(.18,.08,.18),LEATH2,rot=(0,37,0),bev=.02)
bolt('emblem','torso',.80,3.34,.42,yF-.055,-.45,TIP);bolt('emblem','torso',.0,3.25,1.15,.45,.63,TIP)
# skirt of the tunic with a worn hem
for y0,y1,sg in ((-.62,-.52,1),(.52,.62,-1)):
    for a,b in ((-1.0,-.06),(.06,1.0)):
        n=6;hem=[(a+(b-a)*i/n,1.36+(.13 if i%2 else 0)+.05*math.sin(i*5+a)) for i in range(n+1)];prism('tunic_skirt','root',[(a*.97,2.12),(b*.97,2.12)]+hem[::-1],y0,y1,NAVY,.02)
        for p,q in zip(hem,hem[1:]): strip('tunic_skirt','root',p,q,.07,y0-.012,y1+.012,RED)
for s in (1,-1): box('tunic_skirt','root',(s*.99,0,1.78),(.10,1.05,.66),NAVY,bev=.03)
# sash, knot, ends, pouch, medallion
box('sash','root',(0,0,2.14),(2.06,1.22,.34),SASH,bev=.06);box('sash','root',(0,0,2.17),(2.09,1.25,.07),RED,bev=.02);box('sash','root',(0,-.68,2.12),(.36,.20,.34),SASH,rot=(0,45,0),bev=.05)
for s,g,ln in ((1,'L',1.),(-1,'R',.82)):
    z=2.0;x=s*.13
    for i in range(3): h=.36*ln;box('sash_end_'+g,'sash.'+g,(x+s*.045*i,-.74-.02*i,z-h/2),(.24+.035*i,.075,h+.04),SASH if i<2 else RED,rot=(4,-s*7,0),bev=.02);z-=h
box('pouch','root',(.82,-.66,1.93),(.40,.22,.40),LEATHER);box('pouch','root',(.82,-.70,2.05),(.43,.22,.16),LEATH2,bev=.03);box('pouch','root',(.82,-.82,1.99),(.08,.05,.10),STEEL,bev=.015)
box('medallion','root',(.44,-.66,1.88),(.035,.035,.30),LEATH2,bev=0);box('medallion','root',(.44,-.68,1.66),(.24,.06,.24),STEEL,rot=(0,45,0),bev=.03);bolt('medallion','root',.44,1.66,.20,-.725,-.70,TIP)
# ---- head
box('head','head',(0,0,4.70),(1.34,1.22,1.24),SKIN,top=(1.04,1.03),bev=.13)
box('head','head',(0,-.005,4.24),(1.37,1.255,.38),BEARD,top=(1.01,1.0),bev=.10)
for s in (1,-1): box('head','head',(s*.655,.02,4.47),(.07,.36,.34),BEARD,bev=.02);box('head','head',(s*.70,.06,4.66),(.14,.24,.30),SKIN)
Y=-.625
for s in (1,-1):
    x=s*.31;prism('face','head',[(x-s*.17,4.60),(x+s*.17,4.60),(x+s*.18,4.79),(x-s*.17,4.74)],Y-.012,Y+.05,WHITE);prism('face','head',[(x-.095-s*.01,4.60),(x+.095-s*.01,4.60),(x+.095-s*.01,4.76),(x-.095-s*.01,4.76)],Y-.022,Y+.05,TIP);prism('face','head',[(x-.055-s*.01,4.61),(x+.045-s*.01,4.61),(x+.045-s*.01,4.73),(x-.055-s*.01,4.73)],Y-.030,Y+.05,BLACK);box('face','head',(x-.05,Y-.03,4.715),(.045,.02,.045),WHITE,bev=0)
    strip('face','head',(x-s*.21,4.745),(x+s*.20,4.815),.045,Y-.04,Y+.05,BLACK);strip('face','head',(x-s*.21,4.815),(x+s*.22,4.915),.115,Y-.075,Y+.05,BEARD)
box('face','head',(0,Y-.04,4.53),(.15,.15,.20),SKIN,top=(.7,.5),bev=.03,shift=(0,.03))
prism('face','head',[(-.27,4.33),(-.20,4.20),(.20,4.20),(.35,4.42),(.05,4.35)],Y-.025,Y+.05,BLACK);prism('face','head',[(-.225,4.315),(-.18,4.235),(.185,4.235),(.295,4.375),(.05,4.325)],Y-.040,Y+.05,WHITE)
strip('face','head',(.44,4.97),(.40,4.44),.045,Y-.016,Y+.05,M('scar','#e6b59c'))
box('headband','head',(0,0,5.03),(1.44,1.32,.19),BAND,bev=.04);bolt('headband','head',0,5.03,.19,-.70,-.60,STEEL);box('headband','head',(-.70,.35,5.03),(.18,.24,.24),BAND,bev=.05)
chain('band_end_L',lambda p:'band.L',[(-.72,.38,5.02),(-1.02,.55,5.12),(-1.32,.75,5.02),(-1.66,.95,5.10),(-1.95,1.1,4.96)],.20,.055,[BAND],1.,1.05,0,(0,.3,1));chain('band_end_R',lambda p:'band.R',[(-.72,.36,4.98),(-.98,.52,4.84),(-1.22,.66,4.62),(-1.50,.82,4.58)],.18,.055,[BAND],1.,1.05,0,(0,.4,1))
# ---- mane: heavy wavy blocks swept back and falling to the waist
def mb(p): return 'head' if p.y<.15 and p.z>4.9 else 'mane_top' if p.z>4.55 else 'mane_mid' if p.z>3.55 else 'mane_low'
H=[HAIR,HAIR,HAIR2]
box('hair','head',(0,.16,5.33),(1.46,1.24,.50),HAIR,top=(.86,.80),bev=.12,shift=(0,.06));box('hair','head',(0,.60,4.86),(1.50,.40,1.10),HAIR2,bev=.10)
for i,(x,h,w_) in enumerate(((-.58,.02,.34),(-.24,.20,.42),(.16,.30,.46),(.54,.08,.36))):   # crest: four big waves rolling back, uneven heights
    f=x/.58;chain('hair',lambda p:'head',[(x*.92,-.52,5.08),(x*.98+.05*(i%2),-.80,5.28+h*.5),(x*1.05,-.62,5.56+h),(x*1.10+.06*math.sin(i*2),-.12,5.68+h),(x*1.16,.40,5.56+h*.8),(x*1.22,.90,5.16+h*.4)],w_,.27,[HAIR,HAIR2] if i%2 else [HAIR],.78,1.05,0)
box('hair','head',(0,-.08,5.50),(1.36,1.20,.44),HAIR2,top=(.80,.74),bev=.10,shift=(0,.05));box('hair','head',(.02,-.02,5.72),(.74,.90,.30),HAIR2,top=(.7,.7),bev=.08)
W=lambda i,k:.13*math.sin(k*1.35+i*1.9)
for i,x in enumerate((-.92,-.62,-.31,0,.31,.62,.92)):                       # outer falls
    f=x/.92;ln=(2.42,2.12,1.90,1.66,1.84,2.20,2.52)[i];zs=[5.30-.10*abs(f)]+[4.80-(4.80-ln)*j/6 for j in range(7)];chain('mane',mb,[(x*(.72+.075*k)+(W(i,k) if k>1 else 0),(.70,.98,1.08,1.12,1.10,1.16,1.12,1.22)[k]-.20*f*f+.07*math.sin(k*1.5+i),z) for k,z in enumerate(zs)],.44,.30,H if i%2 else [HAIR],1.,.62)
for i,x in enumerate((-.75,-.38,0,.38,.75)):                                # inner layer
    chain('mane',mb,[(x*(.8+.04*k)+W(i+3,k),.78+.05*math.sin(k+i),4.7-.43*k) for k in range(6)],.42,.26,[HAIR2],1.,.6)
for s in (1,-1):                                                             # sides: broad waves flaring over the shoulders
    chain('mane',mb,[(s*.62,.10,5.42),(s*.90,.32,5.14),(s*.96,.52,4.76),(s*1.18,.66,4.40),(s*1.14,.84,4.02),(s*1.40,.92,3.66),(s*1.34,1.02,3.24),(s*1.58,1.08,2.92)],.40,.32,[HAIR,HAIR2],.95,.6,1,(0,1,0))
    chain('forelock',lambda p:'head',[(s*.60,-.40,5.24),(s*.80,-.52,4.98),(s*.80,-.56,4.66),(s*.90,-.60,4.34),(s*.84,-.66,4.06)],.22,.18,[HAIR],.9,.6,1,(0,1,0))
# ---- limbs
for s,g in ((1,'L'),(-1,'R')):
    x=s*1.86;box('upper_arm_'+g,'arm.'+g,(x-s*.02,0,3.24),(.92,.92,.94),SKIN,top=(1.10,1.08),bev=.12);box('upper_arm_'+g,'arm.'+g,(x-s*.02,-.44,3.10),(.62,.16,.48),SKIN,bev=.07)
    box('sleeve_'+g,'arm.'+g,(x-s*.05,0,3.64),(1.12,1.10,.42),NAVY,top=(.92,.92),bev=.09);box('sleeve_'+g,'arm.'+g,(x-s*.03,0,3.42),(1.08,1.06,.10),RED,bev=.025);box('sleeve_'+g,'arm.'+g,(x-s*.02,0,3.33),(1.03,1.02,.10),UNDER,bev=.025)
    box('forearm_'+g,'forearm.'+g,(x,0,2.72),(.84,.86,.36),SKIN,top=(.98,.98),bev=.09);box('bracer_'+g,'forearm.'+g,(x,0,2.33),(.80,.82,.56),LEATHER,top=(1.10,1.08),bev=.06)
    for z in (2.18,2.46): box('bracer_'+g,'forearm.'+g,(x,0,z),(.90,.92,.07),LEATH2,bev=.015)
    box('bracer_'+g,'forearm.'+g,(x+s*.43,0,2.33),(.07,.42,.40),STEEL,bev=.03)
    box('fist_'+g,'fist.'+g,(x,.02,1.83),(.74,.74,.46),GLOVE,bev=.09)
    for j in range(4): box('fist_'+g,'fist.'+g,(x-s*.36,-.28+.185*j,1.74),(.16,.165,.32),SKIN,bev=.045);box('fist_'+g,'fist.'+g,(x-s*.10,-.28+.185*j,1.60),(.46,.165,.14),GLOVE,bev=.04)
    box('fist_'+g,'fist.'+g,(x-s*.22,-.42,1.86),(.38,.17,.19),SKIN,rot=(0,s*18,0),bev=.05)
    if g=='L':
        for a,b,c in ((.10,3.27,1.),(-.24,3.02,.7)): bolt('tattoo','arm.L',x+a,b-.05,.42*c,-.535 if a>0 else -.535,-.40,TIP)
    x=s*.55;box('thigh_'+g,'leg.'+g,(x,0,1.50),(1.06,1.06,.98),PANTS,top=(.90,.94),bev=.10)
    box('shin_'+g,'shin.'+g,(x,.02,.86),(1.04,1.08,.42),PANTS,top=(1.02,.98),bev=.12);box('shin_'+g,'shin.'+g,(x,.02,.63),(.84,.88,.16),PANTS,bev=.05)
    box('shin_'+g,'shin.'+g,(x,-.53,.98),(.56,.10,.42),PATCH,rot=(0,s*5,0),bev=.03)
    for q in (-.17,.17): box('shin_'+g,'shin.'+g,(x+q,-.575,.98),(.035,.04,.30),LEATH2,rot=(0,s*5,0),bev=.0)
    box('boot_'+g,'shin.'+g,(x,.02,.42),(.76,.80,.42),LEATHER,top=(1.06,1.05),bev=.06)
    for z in (.34,.52): box('boot_'+g,'shin.'+g,(x,.02,z),(.83,.87,.07),LEATH2,bev=.015)
    box('foot_'+g,'foot.'+g,(x,-.14,.17),(.80,1.16,.28),LEATHER,top=(.94,.92),bev=.07,shift=(0,.03));box('foot_'+g,'foot.'+g,(x,-.14,.045),(.84,1.20,.09),LEATH2,bev=.025);box('foot_'+g,'foot.'+g,(x,-.58,.18),(.72,.26,.25),STEEL,bev=.08)
# ---- join every part, pivot on its joint, rigid weight
n=0;bybone={}
for (part,bone),L in PARTS.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in L:o.select_set(True)
    bpy.context.view_layer.objects.active=L[0]
    if len(L)>1:bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active;o.name=o.data.name=part if sum(p==part for p,_ in PARTS)==1 else f'{part}_{bone.replace("mane_","")}';h=Vector(BONES[bone][0]);o.data.transform(Matrix.Translation(-h));o.location=h;g=o.vertex_groups.new(name=bone);g.add(range(len(o.data.vertices)),1.,'REPLACE');m=o.modifiers.new('rig','ARMATURE');m.object=RIG;o.parent=RIG;n+=1
print('parts',n,'faces',sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
# ---- pose
def rot(b,*ax):
    q=Quaternion()
    for a,d in ax:q=Quaternion(Vector(a),math.radians(d))@q
    p=RIG.pose.bones[b];p.rotation_mode='QUATERNION';p.rotation_quaternion=REST[b].inverted()@q@REST[b]
X,Yx,Z=(1,0,0),(0,1,0),(0,0,1)
def stance():
    sp,th,kn=15,26,40
    for s,g in ((1,'L'),(-1,'R')):
        rot('leg.'+g,(X,-th),(Yx,-s*sp));rot('shin.'+g,(X,kn));rot('foot.'+g,(X,th-kn),(Yx,s*sp),(Z,s*12))
        rot('arm.'+g,(X,14 if s>0 else 10),(Yx,-s*24));rot('forearm.'+g,(X,-72 if s>0 else -58),(Z,-s*14));rot('sash.'+g,(X,-8-6*s),(Yx,-6))
    rot('torso',(X,5),(Z,-5));rot('head',(X,-4),(Z,9),(Yx,3));rot('mane_top',(X,3));rot('mane_mid',(X,9),(Yx,4));rot('mane_low',(X,12),(Yx,5))
    bpy.context.view_layer.update();lo=min((RIG.pose.bones['foot.'+g].matrix.translation.z for g in 'LR'));r=RIG.pose.bones['root'];r.location=REST['root'].inverted()@Vector((0,0,.32-lo))
stance()
# ---- light, camera, render
def light(n,loc,size,e,col=(1,1,1)):
    l=bpy.data.lights.new(n,'AREA');l.size=size;l.energy=e;l.color=col;o=bpy.data.objects.new(n,l);o.location=loc;o.rotation_euler=(Vector((0,0,2.8))-Vector(loc)).to_track_quat('-Z','Y').to_euler();S.collection.objects.link(o)
light('key',(-6,-8,10),4,1500,(1,.95,.88));light('fill',(8,-6,5),7,420,(.75,.88,1));light('rim',(4,8,8),4,1300,(.55,.95,1))
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.68,.80,1);w.node_tree.nodes['Background'].inputs[1].default_value=.55
fl=bpy.data.meshes.new('floor');N=24;prof=[(-30,0),(6,0)]+[(6+6*math.sin(a),6-6*math.cos(a)) for a in [math.pi/2*i/N for i in range(1,N+1)]]+[(12,40)];fl.from_pydata([(x,y,z) for y,z in prof for x in (-40,40)],[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(prof)-1)]);fo=bpy.data.objects.new('studio_floor',fl);S.collection.objects.link(fo);fl.materials.append(M('studio','#8fb4c4',ro=.9));fl.polygons.foreach_set('use_smooth',[True]*len(fl.polygons))
cam=bpy.data.objects.new('camera',bpy.data.cameras.new('camera'));S.collection.objects.link(cam);S.camera=cam;cam.data.sensor_fit='VERTICAL'
VIEWS={'front':(0,-20,3.6),'three':(0,-20,4.4),'side':(0,-20,3.6),'back':(0,-20,3.8),'hero':(-5.2,-9.6,1.5)}
def view(n):
    look=Vector((0,.15,2.75));l=Vector(VIEWS[n]);cam.data.lens=54;RIG.rotation_euler=(0,0,math.radians({'three':-38,'side':-90,'back':168}.get(n,0)))
    if n=='hero': look=Vector((-.05,.1,2.95));cam.data.lens=28
    cam.location=l;cam.rotation_euler=(look-l).to_track_quat('-Z','Y').to_euler()
if __name__=='__main__':
    sc=int(sys.argv[2]) if len(sys.argv)>2 else 40;S.render.engine='CYCLES';S.cycles.samples=int(sys.argv[3]) if len(sys.argv)>3 else 16;S.cycles.use_denoising=True;S.cycles.max_bounces=4;S.view_settings.view_transform='Standard';S.view_settings.exposure=-.05;r=S.render;r.resolution_x=1080;r.resolution_y=1920;r.resolution_percentage=sc
    if 'save' in sys.argv:
        view('three');bpy.ops.wm.save_as_mainfile(filepath=O+'/blocks/kael_blocks.blend',compress=True);bpy.ops.object.select_all(action='DESELECT')
        for o in [RIG]+list(RIG.children):o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=O+'/blocks/kael_blocks.glb',use_selection=True,export_format='GLB')
    for v in sys.argv[1].split(','):
        if v in VIEWS: view(v);r.filepath=f'{O}/cache/bk_{v}.png';bpy.ops.render.render(write_still=True)
