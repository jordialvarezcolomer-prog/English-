"""Rigged adults (Microsoft Rocketbox, MIT) for the storm: wet cloth and skin, run cycle, crouch, thrown-through-the-air poses, screaming faces.
Character axes inside the armature: +x forward, +y left, +z up. Angles in degrees."""
import bpy,os,glob,math,numpy as np
from mathutils import Matrix,Euler,Quaternion,Vector
import world
from world import mat,pbr
RB=os.environ.get('ROCKETBOX','/home/user/microsoft/microsoft-rocketbox/Assets/Avatars');AN=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/cache/people'
WHO={'ann':'Adults/Female_Adult_01','eva':'Adults/Female_Adult_05','mia':'Adults/Female_Adult_08','tom':'Adults/Male_Adult_01','leo':'Adults/Male_Adult_04','dan':'Adults/Male_Adult_08','old':'Professions/Gardener_Male_01','farmer':'Professions/Wood_Male_01'}
def _imgs(d,part):
    g=lambda k:next(iter(glob.glob(f'{d}/Textures/*_{part}_{k}.tga')),None);return g('color'),g('normal'),g('specular')
def _mat(who,part,d,grey):
    c,n,s=_imgs(d,part)
    def f(q):
        i=q.img(c);col=q.n('ShaderNodeHueSaturation',{'Saturation':0. if grey else .78,'Value':.62 if part=='body' else .74,'Color':i.outputs[0]}).outputs[0];k=dict(Specular_IOR_Level=.5)
        if n: k['Normal']=q.n('ShaderNodeNormalMap',{'Strength':1.1,'Color':q.img(n,data=True).outputs[0]}).outputs[0]
        ro=.50 if part=='body' else .36
        if s: ro=q.m('SUBTRACT',.62 if part=='body' else .50,q.m('MULTIPLY',q.img(s,data=True).outputs[0],.42))
        b=pbr(q,col,ro,**k)
        if part=='head':
            p=b.node if hasattr(b,'node') else None
            if p and 'Subsurface Weight' in p.inputs: p.inputs['Subsurface Weight'].default_value=.12;p.inputs['Subsurface Radius'].default_value=(.012,.005,.003);p.inputs['Subsurface Scale'].default_value=1.
        if part=='opacity':
            h=q.n('ShaderNodeGroup',{},node_tree=world.haze_group());q.t.links.new(b,h.inputs[0]);return q.n('ShaderNodeMixShader',{0:i.outputs[1],1:q.n('ShaderNodeBsdfTransparent').outputs[0],2:h.outputs[0]}).outputs[0]
        return b
    return mat(f'p_{who}_{part}{"_g" if grey else ""}',f,part!='opacity')
CLIP={};SKIP={'MJaw','MBottomLip','MTongue'}
class Person:
    def __init__(s,who,col,grey=False,h=1.):
        d=f'{RB}/{WHO[who]}';before=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=f'{d}/Export/{os.path.basename(d)}.fbx',use_anim=False);new=[o for o in bpy.data.objects if o not in before]
        s.arm=next(o for o in new if o.type=='ARMATURE');s.me=[o for o in new if o.type=='MESH'];s.who=who
        for o in new:
            if o.type=='EMPTY': bpy.data.objects.remove(o);continue
            for c in list(o.users_collection):c.objects.unlink(o)
            col.objects.link(o)
        for o in s.me:
            for sl in o.material_slots: sl.material=_mat(who,sl.material.name.split('.')[0].rsplit('_',1)[-1],d,grey)
        s.root=bpy.data.objects.new('Person_'+who,None);col.objects.link(s.root);s.root.rotation_mode='QUATERNION';s.root.scale=(h,)*3
        s.arm.parent=s.root
        if s.arm.animation_data: s.arm.animation_data_clear()
        s.R={b.name.replace('Bip01 ',''):b.matrix_local.to_quaternion() for b in s.arm.data.bones};s.pb={p.name.replace('Bip01 ',''):p for p in s.arm.pose.bones}
        for p in s.pb.values(): p.rotation_mode='QUATERNION'
        s.scr=0.;s.prev={}
    def pose(s,P,f=None):
        """P: bone -> (about forward, about left, about up)"""
        for k,a in P.items():
            D=Euler([math.radians(x) for x in a],'XYZ').to_quaternion();q=s.R[k].inverted()@D@s.R[k]
            if k in s.prev and s.prev[k].dot(q)<0:q.negate()
            s.prev[k]=q;s.pb[k].rotation_quaternion=q
            if f is not None: s.pb[k].keyframe_insert('rotation_quaternion',frame=f)
    def place(s,p,R=None,f=None):
        """R: 3x3 with columns forward, left, up in world"""
        s.root.location=p
        if R is not None:
            q=Matrix(np.asarray(R).tolist()).to_quaternion()@Quaternion((0,0,1),math.pi/2)   # the armature sits at -90 deg on import
            if 'root' in s.prev and s.prev['root'].dot(q)<0:q.negate()
            s.prev['root']=q;s.root.rotation_quaternion=q
        if f is not None: s.root.keyframe_insert('location',frame=f);s.root.keyframe_insert('rotation_quaternion',frame=f)
    def act(s,name,f0,f1,speed=1.,phase=0.):
        """loop a motion clip on the body between two frames (sampled bone by bone, so clips from other bodies fit)"""
        if name not in CLIP:
            before=set(bpy.data.objects);sc=bpy.context.scene;keep=sc.frame_current;bpy.ops.import_scene.fbx(filepath=f'{AN}/{name}.fbx');new=[o for o in bpy.data.objects if o not in before];arm=next(o for o in new if o.type=='ARMATURE')
            n=int(max(a.frame_range[1] for o in new if o.animation_data and (a:=o.animation_data.action)));F=[]
            for i in range(1,n+1):
                sc.frame_set(i);m=arm.matrix_world.copy();F.append((m.to_translation(),m.to_quaternion(),{p.name.replace('Bip01 ',''):p.matrix_basis.to_quaternion() for p in arm.pose.bones}))
            for o in new: bpy.data.objects.remove(o)
            sc.frame_set(keep);CLIP[name]=F
        F=CLIP[name];n=len(F)-1
        for f in range(int(f0),int(f1)+1):
            u=((f-f0)*speed+phase*n)%n;i=int(u);w=u-i;A,B=F[i],F[i+1]
            L=A[0].lerp(B[0],w);s.arm.location=(0,0,L.z);s.arm.keyframe_insert('location',frame=f)
            for k,p in s.pb.items():
                if k not in A[2] or k in SKIP: continue
                qa,qb=A[2][k].copy(),B[2][k].copy()
                if qa.dot(qb)<0:qb.negate()
                q=qa.slerp(qb,w)
                if k in s.prev and s.prev[k].dot(q)<0:q.negate()
                s.prev[k]=q;p.rotation_quaternion=q;p.keyframe_insert('rotation_quaternion',frame=f)
    def face(s,k=1.,f=None): s.pose({'MJaw':(0,13*k,0),'MMiddleEyebrow':(0,-6*k,0)},f)
def n_(t,seed):
    import shots;return shots._n(t,seed)
def fly_pose(t,seed,amp=1.,rate=1.):
    """limbs dragged and whipped by the wind; never symmetrical, never still"""
    n=lambda k,a,b,f=1.: a+b*amp*n_(t*rate*f,seed+k)
    return {'Spine':(n(1,0,8),n(2,-8,16),n(3,0,14)),'Spine1':(n(4,0,6),n(5,-6,12),n(6,0,10)),'Neck':(n(7,0,12),n(8,-8,18),n(9,0,22)),'Head':(n(10,0,10),n(11,-6,14),n(12,0,18)),
      'L UpperArm':(n(13,75,48),n(14,10,35),n(15,18,45)),'R UpperArm':(n(16,-68,48),n(17,-5,35),n(18,-18,45)),'L Forearm':(n(19,20,16),n(20,-12,20),n(21,-32,30)),'R Forearm':(n(22,-20,16),n(23,-14,20),n(24,32,30)),
      'L Hand':(n(25,0,22),n(26,0,16),0),'R Hand':(n(27,0,22),n(28,0,16),0),'L Thigh':(n(29,14,12),n(30,-16,38),n(31,8,12)),'R Thigh':(n(32,-14,12),n(33,8,38),n(34,-8,12)),'L Calf':(0,max(4,n(35,42,42)),0),'R Calf':(0,max(4,n(36,50,42)),0),'L Foot':(0,n(37,24,14),0),'R Foot':(0,n(38,20,14),0)}
STAND={'L UpperArm':(-37,0,0),'R UpperArm':(37,0,0),'L Forearm':(-6,-8,0),'R Forearm':(6,-8,0)}
def basis(yaw,lean=0.,roll=0.):
    """yaw: degrees from +Y towards +X that the person faces; lean forward; roll"""
    a=math.radians(yaw);f=np.array([math.sin(a),math.cos(a),0]);l=np.array([-math.cos(a),math.sin(a),0]);R=np.stack([f,l,[0,0,1]],1);return R@np.array(Euler((math.radians(roll),math.radians(lean),0)).to_matrix())
