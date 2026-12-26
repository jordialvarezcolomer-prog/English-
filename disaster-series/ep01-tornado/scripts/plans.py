"""Scenes 2-8, 65 shots. Every cut sits on a narration word (times in seconds)."""
import math,numpy as np
from kit import shot,look,hh,shake,smooth,_n
sin,cos=math.sin,math.cos
def turn(who_yaw,to,t,a,b): return who_yaw+(to-who_yaw)*float(smooth((t-a)/(b-a)))
CROUCH={'Spine':(0,24,0),'Spine1':(0,20,0),'Neck':(0,22,0),'Head':(0,18,0),'L Thigh':(8,-112,6),'R Thigh':(-8,-104,-6),'L Calf':(0,128,0),'R Calf':(0,124,0),'L UpperArm':(-6,-105,-22),'R UpperArm':(6,-105,22),'L Forearm':(0,-118,-30),'R Forearm':(0,-118,30)}
EARS={'L UpperArm':(28,-34,-34),'R UpperArm':(-28,-34,34),'L Forearm':(146,-8,-10),'R Forearm':(-146,-8,10),'Spine1':(0,10,0),'Neck':(0,10,0),'Head':(0,4,0)}
SHIELD={'L UpperArm':(8,-92,-20),'R UpperArm':(-2,-70,18),'L Forearm':(20,-62,-50),'R Forearm':(0,-70,40),'Spine':(0,10,8),'Neck':(0,12,10)}
def wob(P,t,s,a=3.):
    return {k:tuple(x+a*_n(t*1.4,s+i*.7+j) for j,x in enumerate(v)) for i,(k,v) in enumerate(P.items())}
# ------------------------------------------------------------------------------------------------ 2  GREEN SKY
G=(.88,1.10,.84)
@shot(10,9.60,s=1,off=0,ev=3.4,mist=0,rain=0,tint=G,calm=True)
def birds(S):
    import world
    S.road([(8,30,16)]);y=S.y;blk=world.mat('Crow',world.flat((.012,.012,.014),.45));B=[];r=np.random.RandomState(3);wires=[w for w in world.WIRES if y+5<w[1][0][1]<y+15]
    CV=[];CF=[]
    def blob(c,rx,ry,rz,n=14,m=10,tw=0.):
        k=len(CV)
        for b in np.linspace(.04,3.10,m):
            for a in np.linspace(0,2*math.pi,n,endpoint=False): x=-cos(b)*rx;q=sin(b);CV.append((c[0]+x*cos(tw)-q*sin(a)*rz*sin(tw),c[1]+q*cos(a)*ry,c[2]+x*sin(tw)+q*sin(a)*rz*cos(tw)))
        CF.extend((k+j_*n+i_,k+j_*n+(i_+1)%n,k+(j_+1)*n+(i_+1)%n,k+(j_+1)*n+i_) for j_ in range(m-1) for i_ in range(n))
    blob((0,0,0),.135,.056,.060);blob((.135,0,.040),.047,.036,.038);blob((.195,0,.036),.038,.011,.013);blob((-.165,0,-.012),.105,.034,.009,tw=.10)   # body, head, beak, tail
    for q in(-1,1):blob((-.055,.047*q,.010),.150,.018,.046,tw=.08)                                                                                # folded wings
    body=world.new_mesh('crow',CV,CF,mats=[blk]);wing=world.new_mesh('wing',[(.07,0,0),(-.08,0,0),(.10,.13,.02),(-.10,.14,.02),(.08,.27,.01),(-.10,.27,.0),(.00,.40,-.01),(-.09,.36,-.01),(-.03,.47,-.02),(-.08,.42,-.02)],[(0,1,3,2),(2,3,5,4),(4,5,7,6),(6,7,9,8)],mats=[blk],smooth=False)
    for i in range(34):
        w=wires[r.randint(len(wires))];q=w[1][1:-1];a=q[int(r.rand()**1.7*len(q)*.8)]+np.array([0,r.uniform(-1.2,1.2),.13]);a[2]-=.0;o=world.obj('crow',body,S.X,tuple(a),sc=1.5);L=world.obj('wl',wing,S.X);R=world.obj('wr',wing,S.X);R.scale=(1,-1,1);L.parent=R.parent=o;B.append((o,L,R,a,r.uniform(.12,.55),r.uniform(-1,1),r.uniform(8,12),r.uniform(3,6),r.rand()*6))
    for i in S.fr():
        t=i/30
        for o,L,R,a,t0,yw,v,up,ph in B:
            u=max(0.,t-t0);h=2.4+.5*yw;p=a+np.array([-cos(h-1.6)*v*u*u*.9-.6*u,-(1.2+yw)*v*.55*u*u,up*u*(.5+u*.6)]);p[2]=max(p[2],a[2]);o.location=p;o.rotation_euler=(.4*yw*min(1,u*3),-.80+.45*min(1,u*4),3.1+yw*(1.2-.5*min(1,u*3)));k=.04+.96*min(1,u*9);L.scale=(1,k,1);R.scale=(1,-k,1);g=1.0*sin(t*42+ph) if u>0 else -1.35
            L.rotation_euler=(g,0,0);R.rotation_euler=(-g,0,0)
            for x in(o,L,R):x.keyframe_insert('rotation_euler',frame=S.F(i));x.keyframe_insert('scale',frame=S.F(i))
            o.keyframe_insert('location',frame=S.F(i))
    S.cam=lambda t:shake(((4.9,y+1.5+.6*t,4.2),13-9*t,24+7*t,-3,30),t,2.,.4)
@shot(11,10.98,s=1,off=0,ev=3.6,mist=0,rain=0,tint=G,calm=True)
def wheatwoman(S):
    y=S.y;S.road([(-24,30,0,('Trees','Grass'),(16,40))]);S.wheat(-15,-6,n=6500,hole=(-15.35,4.6,.35));S.house(5,-26,66,20)
    S.stander('mia',(-15.35,y+4.6,0),-6,lambda t:{'Head':(0,-10*smooth(t/.8),14-26*smooth((t-.2)/.9)),'Neck':(0,-7*smooth(t/.8),0),'L UpperArm':(-30,4,0),'R UpperArm':(30,4,0)})
    S.cam=lambda t:((-14.75+.25*t,y+1.9+.55*t,1.50),-11,3.5+2*t,0,33)
@shot(12,12.46,s=1,off=0,ev=3.0,mist=0,rain=0,tint=(.82,1.13,.78),calm=True)
def greensky(S):
    y=S.y;S.road([(-10,18,14)]);S.house(5,-9.5,27,24)
    S.clear(-5.6,5.5,0,('Grass',),(3,4.6));S.stander('farmer',(-6.3,y+8.2,.0),150,lambda t:{'Head':(0,-20-8*t,8),'Neck':(0,-16,0),'Spine1':(0,-8,0)})
    S.cam=lambda t:((-5.0+.3*t,y+3.6,.55),-14,17+13*smooth(t/1.2),2,21)
@shot(13,13.62,s=1,off=0,ev=3.5,mist=0,rain=0,tint=(.86,1.10,.82),calm=True)
def greenface(S):
    y=S.y;S.road([(-13,14,12)])
    p=S.stander('eva',(-12.6,y+12,0),186,lambda t:{'Head':(0,-14*smooth(t/.7),6-4*t),'Neck':(0,-9*smooth(t/.7),0)});p.face(.35)
    S.light('AREA',(-13.8,y+9.6,3.4),34,(.74,1.,.78),2.2,(math.radians(48),0,math.radians(-28)));S.cam=lambda t:shake(((-12.50,y+10.78+.10*t,1.50),-4,6+1.5*t,0,44),t,4.,.35)
@shot(14,14.86,s=1,off=0,ev=3.2,mist=0,rain=0,tint=G,calm=True)
def siren(S):
    import world
    from world import mat,flat
    y=S.y;S.road([(8,20,14)]);w=mat('SirenPole',world.m_wood);m=mat('SirenPaint',flat((.15,.23,.17),.5));d=mat('SirenDark',flat((.02,.02,.02),.5));X,Y=(-9.5,y+13);S.tube('sp',[(X,Y,-.3),(X+.05,Y,9.4)],.15,w);import bpy
    e=bpy.data.objects.new('Siren',None);S.X.objects.link(e);e.location=(X+.05,Y,9.9)
    for q in(S.lathe('horn',[(.10,0),(.12,.25),(.17,.5),(.27,.8),(.46,1.05),(.62,1.12),(.64,1.13),(.60,1.10),(.42,1.0),(.10,.55)],m,rot=(math.pi/2,0,0)),S.lathe('horn2',[(.10,0),(.12,.2),(.20,.45),(.36,.62),(.38,.63),(.30,.55),(.05,.4)],m,rot=(-math.pi/2,0,0)),S.lathe('drum',[(.0,-.36),(.30,-.36),(.32,-.30),(.32,.30),(.30,.36),(0,.36)],m),S.lathe('base',[(.18,-.55),(.18,-.36)],d)): q.parent=e
    S.key(e,lambda t:((X+.05,Y,9.9),(0,0,-.95+1.5*t)));S.cam=lambda t:shake(((-7.9-.4*t,y+8.2+.3*t,2.3),-17,54+3*t,-9+4*t,50),t,6.,.5)
@shot(15,16.14,s=2,off=4,ev=3.0,mist=.25,rain=.2,calm=False)
def street_run(S):
    y=S.y;S.road()
    for i,(w,x,d,ph) in enumerate((('ann',-.9,9.6,.1),('dan',.6,11.2,.5),('eva',2.0,8.8,.8))): S.runner(w,lambda t,x=x,d=d:(x+.2*t,y+d-6.0*t,.03),phase=ph,speed=1.15)
    S.cam=lambda t:shake(((.4,y+3.2-1.2*t,.75),4,6.5,2,23),t,8.,1.6,2.)
@shot(16,17.30,s=4,off=2,ev=2.4,mist=0,rain=0,shutter=.3)
def clock(S): clockwall(S,16*3600+48*60+30,28,(0,3.4))
def clockwall(S,T,rate,shk,stop=False):
    import wreck,world,bpy
    from world import mat,flat
    O=S.room(furn=False,cloth=False,window=False);X=O+np.array([.62,5.42,1.72]);e=bpy.data.objects.new('Clock',None);S.X.objects.link(e);e.location=X;R=(math.pi/2,0,0);blk=mat('ClockBlack',flat((.012,.012,.012),.35))
    parts=[S.lathe('rim',[(.205,0),(.235,.01),(.245,.04),(.225,.055),(.21,.03)],mat('ClockRim',flat((.05,.028,.016),.3)),rot=R),S.lathe('face',[(0,.012),(.21,.012)],mat('ClockFace',flat((.55,.53,.46),.5)),rot=R)]
    for i in range(60):
        a=i*math.pi/30;l=.030 if i%5==0 else .012;rr=.188-l/2;parts.append(S.box('tick',(.008 if i%5==0 else .003,.003,l),(rr*sin(a),-.016,rr*cos(a)),blk,(0,a,0)))
    H=[]
    for L,w,per in((.105,.014,43200),(.155,.009,3600),(.165,.003,60)):
        h=bpy.data.objects.new('hand',None);S.X.objects.link(h);h.parent=e;S.box('hd',(w,.003,L*1.15),(0,-.022,L*.42),blk if per>60 else mat('ClockRed',flat((.35,.02,.015),.4)),parent=h);H.append((h,per))
    for q in parts:q.parent=e
    for i in S.fr():
        t=i/30;s=T+(t*rate if not stop else 0);am=shk[0]+(shk[1]-shk[0])*min(1,t/.9);e.rotation_euler=(0,math.radians(am)*sin(t*47)+.01*sin(t*31),0);e.keyframe_insert('rotation_euler',frame=S.F(i))
        for h,p in H:h.rotation_euler=(0,2*math.pi*(s%p)/p,0);h.keyframe_insert('rotation_euler',frame=S.F(i))
    S.light('AREA',O+np.array([-1.2,3.9,2.4]),9,(1,.80,.56),.7,(math.radians(62),0,math.radians(-34)));S.cam=lambda t:shake((X+np.array([.10-.05*t,-1.02+.22*t,-.10]),-4,6,2.,40),t,3.,.35 if stop else 1.2,2.)
@shot(17,18.44,s=4,off=4,ev=2.8,mist=.4,rain=.7)
def behindyou(S):
    y=S.y;S.road()
    p=S.stander('tom',(.75,y+5.0,.03),180,lambda t:{'Spine1':(0,0,-22*smooth((t-.15)/.45)),'Neck':(0,0,-30*smooth((t-.1)/.4)),'Head':(0,-8*smooth(t/.4),-34*smooth((t-.1)/.4)),'L UpperArm':(-10,-10,0),'R UpperArm':(24,16,0)});p.face(.5)
    S.cam=lambda t:shake(((.35,y+2.6-.25*t,1.42),4,8.5,-2,25),t,9.,1.1,1.6)
# ------------------------------------------------------------------------------------------------ 3  TOUCHDOWN
def cloudlid(S,z=520.,cx=0,cy=300,spin=.9,dark=1.):
    import bpy,world
    from world import NT
    m=bpy.data.materials.new('Lid');m.use_nodes=True;t=m.node_tree;t.nodes.clear();q=NT(t);P=q.n('ShaderNodeSeparateXYZ',{0:q.n('ShaderNodeTexCoord').outputs['Object']});x,y=P.outputs[0],P.outputs[1];T=q.n('ShaderNodeValue',name='T').outputs[0]
    r=q.m('SQRT',q.m('ADD',q.m('MULTIPLY',x,x),q.m('MULTIPLY',y,y)));th=q.m('ADD',q.m('ARCTAN2',y,x),q.m('ADD',q.m('DIVIDE',900.,q.m('ADD',r,150.)),q.m('MULTIPLY',q.m('DIVIDE',q.m('MULTIPLY',T,-spin*260),q.m('ADD',r,160.)),-1.)));R=q.m('DIVIDE',r,170.)
    v=lambda k,o:q.n('ShaderNodeCombineXYZ',{0:q.m('MULTIPLY',q.m('MULTIPLY',R,q.m('COSINE',th)),k),1:q.m('MULTIPLY',q.m('MULTIPLY',R,q.m('SINE',th)),k),2:o}).outputs[0]
    n=q.m('ADD',q.m('MULTIPLY',q.noise(v(.8,1.),1.,8,.58,.8),.66),q.m('MULTIPLY',q.noise(v(2.6,5.),1.,7,.62,.6),.34));band=q.m('MULTIPLY',q.m('SINE',q.m('ADD',q.m('MULTIPLY',R,3.2),q.m('MULTIPLY',th,2.))),.035);n=q.m('ADD',n,band);core=q.m('EXPONENT',q.m('MULTIPLY',q.m('POWER',q.m('DIVIDE',r,190.),2.),-1.))
    c=q.ramp(n,(.34,(.012,.015,.016)),(.52,(.048,.055,.056)),(.72,(.118,.131,.129)));k=q.m('MULTIPLY',q.m('SUBTRACT',1.,q.m('MULTIPLY',core,.62)),q.m('ADD',.8*dark,q.m('MULTIPLY',q.m('MINIMUM',q.m('DIVIDE',r,1500.),1.3),.75)));fz=q.n('ShaderNodeMapRange',{0:r,1:700.,2:3600.}).outputs[0];c=q.n('ShaderNodeVectorMath',{0:c,'Scale':k},operation='SCALE').outputs[0];q.n('ShaderNodeOutputMaterial',{0:q.n('ShaderNodeEmission',{0:q.mix(fz,c,(.150,.166,.160,1)),1:1.}).outputs[0]})
    a=np.linspace(0,2*math.pi,64,endpoint=False);V=[(0,0,-46)]+[(rr*cos(b),rr*sin(b),-46*math.exp(-(rr/170)**2)+(rr/5000)*240*0) for rr in(60,130,210,320,600,1200,2600,6500) for b in a];F=[(0,1+(i+1)%64,1+i) for i in range(64)]+[(1+j*64+i,1+j*64+(i+1)%64,1+(j+1)*64+(i+1)%64,1+(j+1)*64+i) for j in range(7) for i in range(64)]
    o=world.obj('Lid',world.new_mesh('Lid',V,F,mats=[m]),S.X,(cx,S.y+cy,z));o.visible_shadow=False;S.up.append(lambda t:setattr(m.node_tree.nodes['T'].outputs[0],'default_value',t));return o
@shot(18,19.44,s=2,off=8,ev=3.1,mist=.1,rain=.25,calm=True)
def spinning(S):
    y=S.y;S.road([(0,20,16)]);cloudlid(S,cy=330,spin=1.6)
    S.stander('dan',(.3,y+4.6,.03),0,lambda t:{'Head':(0,-26,0),'Neck':(0,-18,0),'Spine1':(0,-8,0),'L UpperArm':(-18,-12,0),'R UpperArm':(18,-6,0)})
    S.cam=lambda t:shake(((.9,y+2.2,.55),-3,40+4*t,-6+10*t,17),t,11.,.5)
@shot(19,20.70,s=2,off=0,ev=3.0,mist=.2,rain=.35,calm=True)
def lowering(S):
    y=S.y;S.road();cloudlid(S,z=700,cy=950,spin=1.4,dark=.8);S.tornado((30,y+950,0),1.,0,0,grow=lambda t:.10+.30*smooth(t/1.3))
    S.cam=lambda t:shake(((-1.2+.3*t,y+1+1.0*t,1.4),2.5,14+1.5*t,0,27),t,12.,.7)
@shot(20,21.98,s=2,off=0,ev=3.0,mist=.25,rain=.4,calm=True)
def descend(S):
    y=S.y;S.road();cloudlid(S,z=700,cy=820,spin=1.6,dark=.75);S.tornado((-10,y+820,0),1.,0,24,grow=lambda t:.42+.46*smooth(t/1.35))
    S.stander('ann',(-2.0,y+6.6,.03),8,lambda t:{'R UpperArm':(-10-14*t,-55*smooth(t/.35),0),'R Forearm':(0,-20,0),'Head':(0,-14,0)});S.stander('leo',(-.6,y+7.3,.03),-6,lambda t:{'Head':(0,-14,8),'L UpperArm':(8,-30,-20),'L Forearm':(60,-50,-40)})
    S.cam=lambda t:shake(((.7,y+.6,1.35),-6,11.5+t,1,31),t,13.,1.0,1.5)
@shot(21,23.36,s=3,off=0,ev=2.9,mist=.3,rain=.4,calm=True)
def touch(S):
    import kit
    y=S.y;S.road([(0,60,0,('Trees',),(14,60))]);S.tornado((6,y+430,0),.62,0,40,grow=lambda t:.86+.5*smooth(t/.22));cloudlid(S,z=450,cy=430,spin=1.8,dark=.7)
    w=S.loose(1500,(-55,395,0),(65,470,3),(0,0,38),k=(1.2,3.),t0=.12,big=5.,seed=4,spread=.75);w.puff=13.;S.cam=lambda t:shake(((-.8,y+1+2*t,.62),1,11.5+(1.6*sin(t*40)*math.exp(-abs(t-.25)*6) if t>.2 else 0),0,30),t,14.,.6+2.2*float(smooth((t-.18)/.1))*math.exp(-max(0,t-.3)*3),2.2)
@shot(22,24.72,s=5,off=4,ev=2.9,mist=.35,rain=.8)
def housegone(S):
    import wreck
    y=S.y;S.road([(-8,24,22),(6.5,26,12)]);w=S.house(11,-7.2,25,12);S.clear(-7.2,25,0,('Grass',),(6,6));w.dyn((13,4,17),.45,(1.6,3.6),8.,.45);w.release(lambda c:.02+np.clip(c[:,0]+12.5,0,11)*.030+np.clip(8.6-c[:,2],0,9)*.028,.05);w.tr[w.c[:,2]<.56]=1e9
    S.cam=lambda t:shake(((3.0-.8*t,y+4+1.5*t,1.1),-15+4*t,12,3,24),t,15.,1.5,1.8)
@shot(23,25.96,s=4,off=8,ev=2.8,mist=.4,rain=.9)
def poles(S):
    import world
    y=S.y;S.road([(8,30,0,('Trees',),(9,40))])
    import bpy
    for o in bpy.data.collections['Roadside'].objects:
        if o.name.startswith(('pole','arm','ins','wire')): o.hide_render=True
    wood=bpy.data.materials['Wood'];wr=bpy.data.materials['Wire']
    for i in range(9):
        yy=y+5.5+i*7.5;e=bpy.data.objects.new('PoleRoot',None);S.X.objects.link(e);t0=.92-.115*i;fall=lambda t,t0=t0,i=i:(0,-min(1.50,4.6*max(0,t-t0)**2+.02*sin(t*30+i)),.18*max(0,t-t0))
        for q in(S.tube('pl',[(0,0,0),(0,0,8.4)],.14,wood),S.box('ar',(2.1,.12,.14),(0,0,7.9),wood),S.box('ar2',(1.5,.1,.12),(0,0,7.1),wood)):q.parent=e
        for k in(-.9,.9):S.tube('wr',[(k,b*7.5,7.95-.9*4*b*(1-b)) for b in np.linspace(0,1,9)],.014,wr).parent=e
        S.key(e,lambda t,yy=yy,f=fall:((5.6,yy,-.2),f(t)))
        L=S.light('POINT',(5.6,yy,8),0,(.62,.80,1.),.3)
        for a,b in((t0,0),(t0+.03,2600),(t0+.07,400),(t0+.11,3200),(t0+.19,0)):
            if a>=0:L.data.energy=b;L.data.keyframe_insert('energy',frame=S.F(a*30))
    S.loose(260,(-9,6,.3),(16,40,7),(-22,-8,1));S.cam=lambda t:shake(((.4,y-1+2*t,.8),10,14,-4,22),t,16.,1.4,1.7)
@shot(24,27.20,s=1,off=0,ev=2.7,mist=0,rain=.3,calm=True)
def aerial(S):
    import world,wreck
    from world import mat,pbr,flat
    y=S.y
    def f(q):
        P=q.n('ShaderNodeTexCoord').outputs['Object'];v=q.n('ShaderNodeTexVoronoi',{'Vector':q.n('ShaderNodeMapping',{0:P,3:(1.,.62,1.)}).outputs[0],'Scale':.0032},distance='CHEBYCHEV');c=q.n('ShaderNodeSeparateXYZ',{0:v.outputs[1]}).outputs[0];col=q.ramp(c,(.1,(.040,.050,.020)),(.4,(.105,.088,.040)),(.6,(.052,.066,.026)),(.9,(.080,.060,.036)));row=q.noise(q.n('ShaderNodeMapping',{0:P,3:(.20,.004,1.)}).outputs[0],1.,3);return pbr(q,q.mix(q.m('MULTIPLY',row,.5),col,q.mix(q.noise(P,.01,6),(.03,.032,.018,1),(.10,.09,.05,1))),.8)
    S.ground(f,9000,0.,'Farmland');S.haze(5200,(.150,.166,.160));r=np.random.RandomState(6);road=mat('FarRoad',flat((.085,.083,.078),.3));T=mat('FarTree',flat((.020,.030,.012),.8));wh=mat('FarWall',flat((.42,.42,.40),.6));rf=mat('FarRoof',flat((.09,.07,.06),.6));rd=mat('FarBarn',flat((.16,.035,.022),.7))
    S.box('rd',(9,12000,.4),(-60,y+3000,.2),road);S.box('rd',(9000,8,.4),(0,y+1050,.2),road);S.box('rd',(9000,8,.4),(0,y+2350,.2),road)
    hm=world.new_mesh('FarHouse',[(-6,-5,0),(6,-5,0),(6,5,0),(-6,5,0),(-6,-5,6),(6,-5,6),(6,5,6),(-6,5,6),(-6,0,10),(6,0,10)],[(0,1,5,4),(2,3,7,6),(1,2,6,9,5),(3,0,4,8,7),(4,5,9,8),(6,7,8,9)],mats=[wh,rf,rd],mi=[0,0,0,0,1,1],smooth=False);bm=hm.copy();bm.polygons.foreach_set('material_index',[2,2,2,2,1,1]);tm=world.new_mesh('FarTreeM',[(4*cos(a)*sin(b)*(1+.2*sin(a*5+b*7)),4*sin(a)*sin(b)*(1+.2*sin(a*4)),4+4*cos(b)) for b in np.linspace(.1,3.,8) for a in np.linspace(0,6.283,10,endpoint=False)],np.array([(j*10+i,j*10+(i+1)%10,(j+1)*10+(i+1)%10,(j+1)*10+i) for j in range(7) for i in range(10)]),mats=[T])
    for i in range(170):
        x,z=r.uniform(-2600,2600),y+r.uniform(250,5200);x=-60+r.choice([-1,1])*r.uniform(20,60) if i<34 else x;z=y+r.uniform(250,2600) if i<34 else z;world.obj('h',hm,S.X,(x,z,0),(0,0,r.uniform(0,3)));world.obj('b',bm,S.X,(x+r.uniform(18,30),z+r.uniform(-20,20),0),(0,0,r.uniform(0,3)),1.4)
        for _ in range(9):world.obj('t',tm,S.X,(x+r.normal(0,26),z+r.normal(0,26),0),(0,0,r.rand()*6),r.uniform(.8,1.8))
    for i in range(2600): a=r.choice([-60,-900,840,1700,-1800]);world.obj('t',tm,S.X,(a+r.normal(0,14)+18,y+r.uniform(200,5000),0),(0,0,r.rand()*6),r.uniform(.7,1.9))
    S.tornado((60,y+2700,-10),2.35,1,8,haze=.22);cloudlid(S,z=1620,cy=2700,cx=60,spin=1.8,dark=.8)
    S.cam=lambda t:shake(((-190+50*t,y-60+40*t,330-10*t),6-1.5*t,3.5,-3+2*t,24),t,17.,.35)
@shot(25,28.64,s=5,off=2,ev=3.1,mist=.18,rain=.9)
def coming(S):
    y=S.y;S.road()
    for w,x,d,ph in(('mia',-.7,9.2,0.),('tom',1.0,10.6,.45),('eva',2.4,12.4,.7)):S.runner(w,lambda t,x=x,d=d:(x,y+d-6.2*t,.03),phase=ph,speed=1.2,scream=1.)
    S.loose(200,(-9,8,.4),(12,40,8),(-10,-20,1));S.cam=lambda t:shake(((.6,y+2.4-2.4*t,1.0),1,10,3,24),t,18.,2.,2.2)
@shot(26,29.56,s=5,off=6,ev=3.1,mist=.3,rain=.9)
def foryou(S):
    y=S.y;S.road();p=S.stander('leo',(.45,y+3.5,.03),176,lambda t:{'Head':(0,-10-6*t,-4+8*t),'Neck':(0,-8,0),'Spine1':(0,-5,0),'L UpperArm':(6,-20,0)});p.face(1.)
    S.light('AREA',(1.8,y+1.6,2.6),20,(.72,.86,.92),1.2,(math.radians(58),0,math.radians(38)));S.loose(120,(-6,5,.5),(9,22,5),(-14,-14,1));S.cam=lambda t:shake(((.40,y+2.42+.26*t,1.62),3,6,-3,34),t,19.,1.1,1.8)
# ------------------------------------------------------------------------------------------------ 4  THE CAR
@shot(27,30.33,s=4,off=0,ev=2.8,mist=.4,rain=.9)
def tocar(S):
    y=S.y;S.road();S.car(lambda t:((2.0,y+13.5,.75),(.0,.0,.12)));S.runner('dan',lambda t:(.55+.18*t,y+4.4+6.4*t,.03),phase=.2,speed=1.2)
    S.cam=lambda t:shake(((.95,y+1.2+5.6*t,1.42),2,6,0,24),t,21.,2.0,2.4)
@shot(28,31.52,s=5,off=4,ev=2.9,mist=.35,rain=.9)
def door(S):
    y=S.y;S.road();S.car(lambda t:((1.9,y+8.4,.75+.05*max(0,sin(t*23))),(.012*sin(t*19),.03*sin(t*21),.10)))
    p=S.stander('dan',(.38,y+8.1,.03),88,lambda t:{'Spine':(0,16,0),'R UpperArm':(14,-62+6*sin(t*17),0),'L UpperArm':(-14,-58+6*sin(t*17+1),0),'R Forearm':(0,-14,0),'L Forearm':(0,-14,0),'Neck':(0,0,40*smooth((t-.35)/.3)),'Head':(0,-14*smooth((t-.35)/.3),44*smooth((t-.35)/.3)),'L Thigh':(0,-26,0),'L Calf':(0,30,0),'R Thigh':(0,18,0)},dz=-.06);p.face(.9)
    S.loose(160,(-8,6,.3),(12,34,7),(-20,-9,1));S.cam=lambda t:shake(((-.75+.3*t,y+4.5,1.15),15,6,4,24),t,22.,1.6,2.)
@shot(29,32.60,s=4,off=6,ev=3.0,mist=.45,rain=.9)
def wheels(S):
    y=S.y;S.road();S.car(lambda t:((1.3-.5*t*t,y+3.9,.75+1.35*max(0,t-.18)**1.7),(.05*sin(t*21)*(t<.3)-.10*max(0,t-.2),-.34*max(0,t-.12)**1.4,1.35+.25*t)))
    S.loose(300,(-6,1.6,.02),(9,9,.9),(-18,-4,2),big=.35);S.cam=lambda t:shake(((.2,y+.75,.24),12,5+13*smooth((t-.2)/.9),-6,24),t,23.,1.2,2.4)
@shot(30,33.92,s=5,off=4,ev=2.7,mist=.4,rain=1.)
def tonmetal(S):
    y=S.y;S.road([(0,24,0,('Trees',),(11,18))]);S.car(lambda t:((3.6-3.6*t,y+18-1.5*t,3.2+3.8*t-.9*t*t),(-.4-2.6*t,.3+1.5*t,2.1+.8*t)))
    S.flyer('tom',lambda t:(-3.6+2.2*t,y+15-2.4*t,3.4+3.2*t),5.,1.1,1.5,(2.,2.6,.7));S.loose(420,(-9,8,.4),(12,36,11),(-8,-9,9));S.cam=lambda t:shake(((.7,y+2,.7),-1,16+4*t,5-6*t,23),t,24.,1.5,1.9)
@shot(31,35.10,s=3,off=4,ev=2.8,mist=.4,rain=.9)
def toy(S):
    y=S.y;S.road()
    def P(t): u=t/1.35;return np.array([3.2-3.0*u,y+22-20.6*u**1.15,2.0+4.4*sin(math.pi*min(1,u*.86+.05))-1.6*u])
    S.car(lambda t:(P(t),(-.5-5.2*t,.5+1.3*t,2.6+.9*t)));S.loose(260,(-9,5,.3),(16,34,8),(-9,-18,1))
    def c(t): q=P(t);a,e=look((.4,y+1.4,.8),q);return shake(((.4,y+1.4,.8),a*.6,max(8,min(e*.62,24)),4*sin(t*3),22),t,25.,1.5,2.)
    S.cam=c
# ------------------------------------------------------------------------------------------------ 5  THE HOUSE
IN=dict(mist=0,rain=0)
@shot(32,36.50,s=4,off=0,ev=3.6,**IN)
def hide(S):
    O=S.room();S.swing(.12,4.);S.flicker([(0,46),(.4,46),(.44,10),(.5,50),(.8,44),(.84,6),(.95,48)])
    S.runner('mia',lambda t:O+np.array([1.1-1.1*t,1.5+1.9*t,0.]),phase=.1,speed=.95);S.runner('leo',lambda t:O+np.array([1.75-1.0*t,.75+1.6*t,0.]),phase=.5,speed=.95)
    S.cam=lambda t:shake((O+np.array([-1.55+.15*t,.45+.15*t,1.35]),25-6*t,1,-2,18),t,31.,1.5,1.9)
@shot(33,37.80,s=4,off=4,ev=3.8,**IN)
def ears(S):
    O=S.room();S.swing(.2,5.);p=S.stander('mia',O+np.array([-.35,3.3,-.02]),182,lambda t:wob({**CROUCH,**EARS,'Neck':(0,-6,0),'Head':(0,2-10*smooth(t/.6),8*sin(t*5))},t,3.,2.5),dz=-.50);p.face(.8)
    S.flicker([(0,46),(.3,46),(.33,12),(.4,50)]);S.cam=lambda t:shake((O+np.array([-.05,2.05+.18*t,1.12]),-13,-3,3,32),t,32.,1.2,2.)
@shot(34,38.90,s=4,off=8,ev=3.6,**IN)
def lamp(S):
    O=S.room();S.swing(.55,8.5,.5);S.flicker([(0,46),(.12,46),(.15,4),(.2,60),(.33,58),(.36,0),(.42,50),(.5,8),(.56,52)]);S.stander('leo',O+np.array([.75,4.35,-.02]),205,lambda t:wob({**CROUCH,**SHIELD},t,5.),dz=-.50)
    S.cam=lambda t:shake((O+np.array([.55,1.05,.95]),-8,24,-7+10*t,22),t,33.,1.3,1.8)
def breathe(S,A,f=9.):
    w=S.W[0];c0=w.c.copy();p0=w.p.copy();O=S.O
    def up(t):
        k=A*(.35+.65*min(1,t/.8))*sin(t*f);q=c0-O;far=np.exp(-((q[:,1]-5.6)/.5)**2)*np.cos(np.clip(q[:,0]/2.5,-1,1)*1.57)*np.sin(np.clip(q[:,2]/2.75,0,1)*3.14);lf=np.exp(-((q[:,0]+2.5)/.4)**2)*np.sin(np.clip(q[:,1]/5.6,0,1)*3.14)*np.sin(np.clip(q[:,2]/2.75,0,1)*3.14);D=np.zeros_like(c0);D[:,1]=-far*k;D[:,0]=lf*k;w.c=c0+D
        for nm,ob,V in S.skins:
            D=np.zeros_like(V);fz=np.sin(np.clip(V[:,2]/2.75,0,1)*3.14)
            if nm=='SkinF':D[:,1]=-k*np.cos(np.clip(V[:,0]/2.5,-1,1)*1.57)*fz
            elif nm=='SkinL':D[:,0]=k*np.sin(np.clip(V[:,1]/5.6,0,1)*3.14)*fz
            else: continue
            ob.data.vertices.foreach_set('co',(V+D+O).astype('f').ravel());ob.data.update();ob.update_tag()
        for i,e in enumerate(getattr(S,'frames',[])): e.rotation_euler=(.35*sin(t*(f+3)+i)*min(1,t+.4),0,0);e.location.x=S.O[0]-2.5+.16+k*.8
    S.up.append(up)
@shot(35,39.52,s=5,off=4,ev=3.6,**IN)
def walls(S):
    O=S.room(window=False,cloth=False);breathe(S,.26);S.swing(.3,7.);S.flicker([(0,46),(.3,46),(.34,14),(.42,50),(.7,10),(.76,46)]);r=np.random.RandomState(2)
    w=S.loose(130,(-1.0,2.2,3.1),(4.4,7.4,3.25),(0,-.6,-3),k=(2,4),t0=.15,big=.10,mats=[3]);S.stander('eva',O+np.array([1.1,2.9,-.02]),315,lambda t:{'Spine1':(0,-10,0),'L UpperArm':(20,-70,0),'R UpperArm':(-8,-60,0),'L Forearm':(0,-30,0),'R Forearm':(0,-30,0),'Head':(0,-6,0)})
    S.cam=lambda t:shake((O+np.array([1.75,.5+.2*t,1.25]),-31+4*t,1,3,20),t,34.,1.1,1.7)
@shot(36,40.50,s=5,off=6,ev=3.0,**IN)
def suck(S):
    O=S.room(broken=True,curtain='suck');S.swing(.35,7.5);w=S.loose(170,(.8,3.,1.),(2.9,7.2,2.6),(0,15,1.5),k=(2,5),t0=-.1,big=.14,mats=[3]);S.cam=lambda t:shake((O+np.array([-.75,2.75+.3*t,1.2]),13,5,-4,24),t,35.,1.3,2.)
@shot(37,41.34,s=5,off=0,ev=2.9,**IN)
def pane(S):
    import world
    O=S.room(cloth=True);S.swing(.3,7.);p=S.stander('tom',O+np.array([.22,4.35,-.02]),4,lambda t:{'Head':(0,-6,0),'L UpperArm':(10,-60*smooth((t-.15)/.3),-20),'L Forearm':(30,-60*smooth((t-.15)/.3),-40),'Spine1':(0,-10*smooth((t-.2)/.3),0)})
    S.key(S.pane,lambda t:(O+np.array([0,5.62-.03*abs(sin(t*28)),1.45]),(.035*sin(t*31),0,.03*sin(t*26))));S.loose(80,(-1.5,8,.6),(5,20,4),(-6,-20,0));S.cam=lambda t:shake((O+np.array([-.35,2.35+.2*t,1.45]),7,4,2,22),t,36.,.9,2.)
@shot(38,41.98,s=5,off=8,ev=2.9,**IN,shutter=.24)
def burst(S):
    O=S.room(broken=True,curtain='blow');S.swing(.7,9.);S.flicker([(0,46),(.1,60),(.13,0)]);S.shards(900,O[0],O[1]+5.6,O[2]+1.45,1.9,1.4,(0,-10.5,.8),t0=-.02,front=.05,spread=.33,size=(.02,.20));S.loose(150,(.6,7.8,.9),(2.9,13,2.7),(0,-13,.4),big=.6,t0=.02)
    S.flyer('tom',lambda t:O+np.array([.55+.35*t,4.3-3.0*t,1.15+.5*t-.7*t*t]),9.,.8,1.2,(-1.9,.5,.4),R0=__import__('people').basis(4),scream=1.);S.cam=lambda t:shake((O+np.array([-.45,1.0-.1*t,1.05]),7,6,-5,21),t,37.,1.8,2.2)
@shot(39,43.04,s=4,off=6,ev=2.9,mist=.3,rain=.8)
def outside(S):
    y=S.y;S.road([(-8,18,18),(4,16,8)]);w=S.house(7,-6.2,16.5,38);S.clear(-6.2,16.5,0,('Grass',),(6,6));w.dyn((-13,-13,5),.5,(1.6,3.4),9.,.6);w.release(lambda c:np.where((c[:,2]>3.4)&(c[:,1]<y+16.5),.02+np.abs(c[:,0]+4)*.05,9.),.10);w.tr[w.tr>2]=1e9
    S.loose(320,(-8,8,.3),(12,34,8),(-19,-10,1));S.cam=lambda t:shake(((1.8-.5*t,y+3.5,1.2),-26,13,4,25),t,38.,1.6,1.9)
@shot(40,44.24,s=5,off=2,ev=5.4,**IN)
def dragged(S):
    O=S.room(broken=True,curtain='blow',lamp=True);S.swing(.8,9.5);S.flicker([(0,30),(.1,3),(.16,40),(.24,6),(.5,30),(.56,5)]);S.loose(420,(-.6,3.,.7),(4.2,8.5,3.1),(1.,11,1.6),k=(2,6),big=.35,t0=-.3,seed=12)
    def ps(t): return {'L UpperArm':(150,0,-20),'R UpperArm':(-150,0,20),'L Forearm':(10,0,0),'R Forearm':(-10,0,0),'L Thigh':(6,14+10*sin(t*19),0),'R Thigh':(-6,10-12*sin(t*17),0),'L Calf':(0,18+14*sin(t*21),0),'R Calf':(0,22-12*sin(t*23),0),'Head':(0,-30,6*sin(t*9)),'Neck':(0,-22,0)}
    p=S.stander('eva',(0,0,0),0,ps);p.face(1.);p.arm.location=(0,0,0);from people import basis
    for i in S.fr(): t=i/30;p.place(O+np.array([.35+.06*sin(t*13),2.55+.5*t+.9*max(0,t-.45)**2*4,1.0+.09*sin(t*15)+.4*max(0,t-.4)]),basis(184,84,8*sin(t*8)),S.F(i))
    S.cam=lambda t:shake((O+np.array([-.35,.55+.1*t,.85]),14,4,6,21),t,39.,1.8,2.)
@shot(41,45.24,s=5,off=10,ev=2.8,mist=.4,rain=.9)
def whatsinit(S):
    y=S.y;S.road();S.loose(1500,(-14,14,.2),(16,64,16),(-3,-34,1.5),k=(10,16),big=1.25,spread=.16);S.cam=lambda t:shake(((.5,y+2,1.2),1,9,0,24+5*t),t,40.,1.6+1.5*t,2.2)
# ------------------------------------------------------------------------------------------------ 6  DEBRIS
@shot(42,46.10,s=5,off=4,ev=2.8,mist=.35,rain=.6,shutter=.2)
def glass(S):
    y=S.y;S.road();S.shards(1500,.5,y+20,2.0,10.,6.5,(-1.5,-26,.3),t0=-.25,spread=.14,size=(.05,.42),k=(10,14));S.light('AREA',(2.5,y+3,4),60,(.8,.92,1.),2.,(math.radians(-25),math.radians(30),0));S.cam=lambda t:shake(((.5,y+2,1.3),0,7,0,27),t,41.,1.3,2.)
@shot(43,46.78,s=4,off=8,ev=2.0,mist=0,rain=.4,shutter=.22)
def nails(S):
    import wreck,world
    from world import mat,flat
    y=S.y;S.road([(2,10,10)]);g=wreck.Wreck(5);r=g.r
    for i in range(9):g.box((.35+i*.142*0,y+2.2+0*i,.75+i*.142),(1.9,.03,.138),wreck.CL if i%3 else wreck.RW)
    g.box((-.28,y+2.26,1.3),(.09,.09,1.5),wreck.RW);g.finish('Board',S.X);g.nodust=True;S.W.append(g);m=mat('Nail',flat((.20,.19,.18),.3,Metallic=.9))
    for i in range(46):
        x,z=r.uniform(-.25,.95),r.uniform(.85,1.85);t0=r.uniform(-.25,.62);tl=r.normal(0,.16,2);o=S.lathe('nail',[(0,0),(.010,0),(.010,.004),(.0035,.006),(.0035,.095),(0,.115)],m,12,rot=(0,0,0));d=np.array([tl[0],1,tl[1]]);L=(x,y+2.185-.06*r.uniform(.5,1),z)
        S.key(o,lambda t,L=L,d=d,t0=t0,tl=tl:(np.array(L)-d*26*max(0,t0-t),(-math.pi/2+tl[1]+.05*sin(t*90)*math.exp(-max(0,t-t0)*14)*(t>t0),0,-tl[0])))
    S.light('AREA',(-.9,y+1.2,2.1),6,(.8,.92,1.),.5,(math.radians(52),0,math.radians(-40)));S.cam=lambda t:shake(((-.42+.1*t,y+1.45,1.16),27,8,-4,38),t,42.,1.0,2.6)
@shot(44,47.52,s=4,off=2,ev=2.8,mist=.4,rain=.9,shutter=.26)
def steel(S):
    import world
    y=S.y;S.road()
    for i,(x,yy,z,t0,w) in enumerate(((.4,2.6,1.55,.30,1.),(1.4,5.5,2.3,.55,-1.),(-1.,9,3.1,.72,1.),(0,14,1.4,.42,1.),(2,20,4.5,.6,-1.))):
        o=world.obj('Sheet',world.crumpled_sheet(i+3,1.05,2.4),S.X);S.key(o,lambda t,x=x,yy=yy,z=z,t0=t0,w=w,i=i:((x-19*(t-t0),y+yy-7*(t-t0),z+.6*sin(t*5+i)),(5.5*t+i,2.6*t*w,3.4*t+i*2)))
    S.runner('leo',lambda t:(-1.2-.4*t,y+7.5+3.5*t,.03),yaw=-10,phase=.3,speed=.9,lean=24);S.loose(220,(-8,6,.3),(14,30,7),(-21,-8,1));S.cam=lambda t:shake(((-.1,y+.6,1.25),0,8,-3,24),t,43.,1.8,2.2)
@shot(45,48.54,s=5,off=2,ev=2.8,mist=.4,rain=.9)
def tree(S):
    import world,bpy
    y=S.y;S.road([(0,20,0,('Trees',),(12,22))]);me=[m for m in bpy.data.meshes if m.name.startswith('oak_large')][0];o=world.obj('FlyTree',me,S.X,sc=9.);o.rotation_mode='XYZ';S.key(o,lambda t:((6.5-7.5*t,y+21-6*t,2.6+3.6*t),(.9+1.4*t,-1.0-1.1*t,.6+.8*t)))
    from wreck import Wreck,FL
    r=np.random.RandomState(3);bk=[m for m in bpy.data.materials if m.name.startswith('bark_oak')][0]
    for i in range(26): a=r.uniform(0,6.28);b=r.uniform(.2,1.2);L=np.cumsum(np.r_[[[0,0,.2]],r.normal(0,.10,(5,3))+.28*np.array([[cos(a)*sin(b),sin(a)*sin(b),-cos(b)]])],0);q=S.tube('root',L/9.,.05/9*r.uniform(.4,1.4),bk);q.parent=o
    w=S.loose(420,(-8,8,.3),(12,34,9),(-17,-9,3),mats=[1]);S.flyer('old',lambda t:(-3.8+.3*t,y+12.5-3*t,2.2+2.6*t),7.,1.1,1.5,(1.8,-2.4,.6));S.cam=lambda t:shake(((.2,y+2,.7),1,14+3*t,-5+5*t,23),t,44.,1.5,2.)
@shot(46,49.86,s=4,off=6,ev=2.8,mist=.4,rain=1.,shutter=.3)
def personfly(S):
    y=S.y;S.road([(0,20,0,('Trees',),(9,16))]);S.flyer('eva',lambda t:(1.2-1.0*t,y+7.2-1.6*t,2.5+.45*sin(t*3)),3.,1.05,1.6,(1.7,2.1,.9));S.flyer('leo',lambda t:(4.4-3.4*t,y+15-1.5*t,4.6+1.0*t),11.,1.1,1.5,(-2.2,1.6,1.1));S.loose(700,(-10,3,.2),(18,34,10),(-24,-6,1.5))
    S.cam=lambda t:shake(((.4-.5*t,y+2.4,1.15),4-3*t,15,8*sin(t*2.2),24),t,45.,1.6,2.)
@shot(47,51.14,s=3,off=6,ev=2.8,mist=.5,rain=1.,shutter=.42)
def plank(S):
    import wreck
    y=S.y;S.road();v=30.;g=wreck.Wreck(12);g.box((0,0,0),(.10,2.5,.045),wreck.RW);g.finish('Plank',S.X);g.nodust=True
    from mathutils import Euler
    L=g.local.copy()
    def pose(t): R=np.array(Euler((.10+.05*sin(t*17),t*3.6,.75+.9*t)).to_matrix());return np.einsum('ij,nkj->nki',R,L)+np.array([.25+.04*sin(t*17),y+5.0-.9*t+v*t,1.95+.05*sin(t*21)])
    def up(t): me=g.ob.data;me.vertices.foreach_set('co',pose(t).astype('f').ravel());me.attributes['velocity'].data.foreach_set('vector',((pose(t+.004)-pose(t-.004))/.008).astype('f').ravel());me.update();g.ob.update_tag()
    S.up.append(up);S.loose(260,(-6,10,.3),(8,60,6),(-3,12,1));S.cam=lambda t:shake(((.18+.12*t,y+2.15+v*t,1.98-.1*t),11,-1.5+3*t,-7+5*t,23),t,46.,1.2,2.4)
@shot(48,52.40,s=4,off=4,ev=3.5,**IN,shutter=.24)
def through(S):
    import wreck
    O=S.room(window=False,cloth=False,skin='sf');S.swing(.3,7.);S.flicker([(0,46),(.42,46),(.45,8),(.5,52),(.7,20),(.75,46)]);w=S.W[0];t0=.42;C=O+np.array([.15,5.6,1.55]);r_=np.hypot(w.c[:,0]-C[0],w.c[:,2]-C[2]);hit=(np.abs(w.c[:,1]-C[1])<.35)&(r_<.50);keep=w.c.copy()
    # break the wall locally into splinters
    g=wreck.Wreck(9);r=g.r
    for i in range(520): a=r.uniform(0,6.28);q=.30*r.rand()**.6;g.box((C[0]+q*cos(a)*1.3,C[1]-.12,C[2]+q*sin(a)),(r.uniform(.02,.30),r.uniform(.006,.03),r.uniform(.01,.05)),r.choice([wreck.PL,wreck.RW,wreck.RW]),wreck.rotm(np.array([[0,1.,0]]),np.array([r.uniform(0,3)]))[0])
    g.finish('Splinter',S.X);g.dyn((0,-9,.6),.45,(1.5,4.),15.,1.);g.release(lambda c:t0+0*c[:,0],.02);g.floor=O[2]+.02;g.nodust=True;S.W.append(g);w.nodust=True;w.dyn((0,-5,.5),.3,(2,4),6.,1.);w.tr[:]=1e9;w.tr[hit]=t0
    S.up.append(lambda t:setattr(g.ob,'hide_render',t<t0-.02))
    p=wreck.Wreck(13);p.box((0,0,0),(.12,2.9,.05),wreck.RW);p.finish('Plank',S.X);p.nodust=True;L=p.local.copy()
    def pos(t): u=t-t0;d=26*u if u<0 else 1.75*(1-math.exp(-u*30));return np.array([C[0],C[1]+1.45-d+.0,C[2]+.05*math.exp(-max(u,0)*9)*sin(u*80)*(u>0)])
    def up(t): V=L+pos(t);p.ob.data.vertices.foreach_set('co',V.astype('f').ravel());p.ob.data.attributes['velocity'].data.foreach_set('vector',np.repeat(((pos(t+.004)-pos(t-.004))/.008)[None],8,0).astype('f').ravel());p.ob.data.update();p.ob.update_tag()
    for nm,ob,V in S.skins:
        if nm=='SkinF':S.up.append(lambda t,ob=ob:setattr(ob,'hide_render',t>=t0))
    S.up.append(up);q=S.stander('mia',O+np.array([-.50,3.45,-.02]),150,lambda t:wob({**CROUCH,**(SHIELD if t>.1 else {}),'Head':(0,-10+30*smooth((t-t0)/.08),0)},t,4.),dz=-.50);q.face(1.)
    S.cam=lambda t:shake((O+np.array([.95,1.35,1.12]),-13,3,-3,22),t,47.,.8+3.*math.exp(-abs(t-t0-.05)*8)*(t>t0),2.4)
@shot(49,53.76,s=4,off=0,ev=2.45,**IN)
def lookup(S):
    O=S.room();S.swing(.4,8.);p=S.stander('leo',O+np.array([.1,3.1,-.02]),180,lambda t:{'Head':(0,14-44*smooth(t/.35),0),'Neck':(0,8-26*smooth(t/.35),0),'Spine1':(0,-8*smooth(t/.4),0),'L UpperArm':(-8,-24,0),'R UpperArm':(8,-24,0)});p.face(.7)
    L=S.light('AREA',O+np.array([.1,2.5,2.6]),0,(.75,.88,.95),1.6)
    for a,b in((.0,0),(.35,0),(.45,45),(.6,20),(.85,60)):L.data.energy=b;L.data.keyframe_insert('energy',frame=S.F(a*30))
    S.loose(160,(.6,3.4,3.),(2.9,6.8,3.25),(0,0,-3),k=(2,4),t0=.2,big=.08,mats=[3]);S.cam=lambda t:shake((O+np.array([.42,1.75,1.25]),-13,16+3*t,3,28),t,48.,1.2,2.)
@shot(50,54.62,s=5,off=2,ev=3.7,mist=0,rain=.5,fx='attic')
def rooflift(S):
    import wreck
    y=S.y;S.road([(1.75,6,16)]);w=wreck.attic(7,S.X,(1.75,y+1.6,3.1));w.dyn((-9,14,21),.36,(1.6,3.6),6.,.35);w.release(lambda c:.02+np.clip(9.4-(c[:,1]-y),0,9)*.045+np.clip(7.4-c[:,2],0,9)*.04,.05);w.tr[w.c[:,2]<5.45]=1e9;w.floor=-50;S.W.append(w)
    S.light('POINT',(1.4,y+4.4,5.1),22,(1,.72,.45),.05);p=S.stander('tom',(1.15,y+4.6,3.12),10,lambda t:wob({'L UpperArm':(110,-20,0),'R UpperArm':(-96,-30,0),'L Forearm':(30,-20,0),'R Forearm':(-34,-20,0),'Head':(0,-34,0),'Neck':(0,-24,0),'Spine1':(0,-10,0)},t,2.,7));S.cam=lambda t:shake(((1.95,y+2.4,3.75),-6,35,-6+5*t,18),t,49.,2.0,2.2)
@shot(51,55.48,s=5,off=6,ev=2.8,mist=.35,rain=.9)
def roofgone(S):
    y=S.y;S.road([(-7,18,20),(5,16,9)]);w=S.house(14,-6.0,16,22);S.clear(-6,16,0,('Grass',),(6,6));w.dyn((-5,-5,16),.22,(1.5,2.3),3.4,.16);w.release(lambda c:np.where(c[:,2]>5.95,.05+np.clip(c[:,0]+11,0,10)*.018,9.),.03);w.tr[w.tr>2]=1e9;import people
    p=S.person('mia');p.arm.location=(0,0,0)     # holding on to the porch post, blown flat
    for i in S.fr():
        t=i/30;p.pose({'L UpperArm':(148,0,-30),'R UpperArm':(-148,0,30),'L Forearm':(8,-30,0),'R Forearm':(-8,-30,0),'L Thigh':(8,10+12*sin(t*20),0),'R Thigh':(-8,8-12*sin(t*18),0),'L Calf':(0,20+12*sin(t*22),0),'R Calf':(0,16-10*sin(t*25),0),'Head':(0,-24,0),'Neck':(0,-16,0)},S.F(i));p.place((-2.55+.05*sin(t*19),y+8.75,1.85+.10*sin(t*16)),people.basis(-78,82,0),S.F(i))
    p.face(1.);S.loose(260,(-8,6,.3),(12,30,8),(18,-6,1));S.cam=lambda t:shake(((-1.2,y+3.4,1.1),-14,14+3*t,4,21),t,50.,1.6,2.)
# ------------------------------------------------------------------------------------------------ 7  THE EYE
EY=dict(mist=0,rain=0,calm=True)
def motes(S,n,lo,hi,seed=3,big=.02,v=(0,0,-.05)):
    w=S.loose(n,lo,hi,(v[0]*10,v[1]*10,v[2]*10),k=(.05,.1),spin=1.5,t0=-2.,big=big,seed=seed,spread=.3);w.floor=-9;return w
@shot(52,56.35,s=1,off=0,ev=2.5,**EY)
def nothing(S):
    y=S.y;S.eye(75.);r=np.random.RandomState(3);import wreck
    g=wreck.Wreck(21);r=g.r;wreck.wall(g,(-3.2,3.6,0),(1,0,0),6.4,lambda x:1.2+1.3*abs(sin(x*2.1+1))*(.5+.5*sin(x*5)),[(2.2,3.4,.7,2.)],base=0.);wreck.wall(g,(-3.2,3.6,0),(0,-1,0),4.,lambda x:1.8-.35*x+.3*sin(x*7),[],base=0.,wid=2);g.B=[b for b in g.B if b[3]!=wreck.PN]
    for i in range(24):g.box((-3.2+(i+.5)*.267,1.4,-.02),(.262,4.6,.03),wreck.RW)
    for i in range(170):a=r.uniform(-7,7);b=r.uniform(-3,9);g.box((a,b,.05+r.uniform(0,.12)),(r.uniform(.3,2.2),r.uniform(.06,.2),r.uniform(.01,.04)),r.choice([0,1,1,2,3]),wreck.rotm(r.randn(1,3)*np.array([[.12,.12,1]]),np.array([r.uniform(0,6)]))[0])
    g.finish('Ruin',S.X,(0,y,.08));S.W.append(g);S.stander('mia',(.25,y+1.5,.07),200,lambda t:{'Head':(0,10-26*smooth((t-.2)/.9),0),'Neck':(0,-8*smooth((t-.2)/.9),0),'L UpperArm':(-24,-4,0)})
    motes(S,900,(-5,-5,.2),(5,6,4.5),big=.022);S.cam=lambda t:((-.9+.25*t,y-3.7+.35*t,1.15),10-2*t,9,0,22)
@shot(53,57.62,s=1,off=0,ev=2.9,**EY)
def limp(S):
    import world
    from world import mat,pbr
    y=S.y;S.eye(75.);cm=mat('Curtain2',lambda q:(lambda c:q.n('ShaderNodeMixShader',{0:.45,1:pbr(q,c,.85),2:q.n('ShaderNodeBsdfTranslucent',{0:c}).outputs[0]}).outputs[0])((.46,.42,.35,1)))
    def f(u,v,t): a=math.exp(-t*3.6)*cos(t*6.);k=v**1.5;return np.stack([-.62+.62*u*(1-.10*v)+.03*np.sin(v*7+u*3),y+2.2+.05*np.sin(u*30)*(1-.25*v)+a*k*1.15+.05*a*np.sin(u*9+t*8),2.25-(1.55+.10*np.sin(u*23)+.07*np.sin(u*61))*v+abs(a)*k*.55],-1)
    S.cloth('Curtain2',cm,70,50,f);S.tube('rod',[(-.9,y+2.2,2.27),(.8,y+2.2,2.27)],.015,mat('Rod2',world.flat((.10,.07,.03),.35,Metallic=.8)));S.house(6,-9,34,30).nodust=True;w=S.W[-1];w.tr[w.c[:,2]>3.6+.8*np.sin(w.c[:,0]*2)]=-30.
    S.light('AREA',(1.2,y+.2,3.),30,(.80,.9,1.),1.4,(math.radians(40),0,math.radians(30)));S.stander('mia',(.95,y+5.6,0),178,lambda t:{'Head':(0,-16,8),'L UpperArm':(-20,-6,0)});motes(S,500,(-1.6,.4,.4),(1.6,3.6,3.),big=.012);S.cam=lambda t:((.15+.1*t,y-.35+.12*t,1.35),-4,6,0,30)
@shot(54,58.52,s=1,off=0,ev=2.7,**EY)
def nosound(S):
    y=S.y;S.eye(75.);p=S.stander('mia',(0,y+2.,0),183,lambda t:{'Head':(0,-4-14*smooth((t-.25)/.6),5-5*t),'Neck':(0,-6*smooth((t-.2)/.7),0)});p.face(.3);motes(S,420,(-.7,.7,1.),(.7,2.6,2.2),big=.006)
    S.light('AREA',(-.9,y+.6,2.7),12,(.78,.9,1.),1.,(math.radians(38),0,math.radians(-34)));S.cam=lambda t:((.12,y+.98+.07*t,1.56),-6,4,0,42)
@shot(55,59.50,s=1,off=0,ev=2.3,**EY)
def fromabove(S):
    y=S.y;S.eye(62.,spin=.30);w=S.loose(900,(-42,-42,.02),(42,42,.12),(0,0,0),k=(.05,.1),t0=1e9,big=1.7,seed=9);w.nodust=True;S.orbit(170,40.,1,7,w=.42,big=1.3);S.light('AREA',(6,y+8,46),26000,(.82,.92,1.),14.,(math.radians(-10),math.radians(8),0));S.stander('mia',(0,y,0),40,lambda t:{'Head':(0,-34,0),'Neck':(0,-26,0),'L UpperArm':(10,0,0),'R UpperArm':(-10,0,0)})
    S.cam=lambda t:((2.2-1.*t,y-4.3+1.2*t,7.5+7*t),-20-14*t,-62-3*t,10+14*t,27)
@shot(56,60.60,s=1,off=0,ev=1.65,**EY)
def upthetunnel(S):
    y=S.y;S.eye(62.,spin=.30);S.orbit(520,62.,8,320,w=1.1,big=2.2);p=S.stander('mia',(1.1,y+1.5,0),205,lambda t:{'Head':(0,-36,0),'Neck':(0,-28,0),'Spine1':(0,-10,0),'L UpperArm':(8,8,0),'R UpperArm':(-8,8,0)});S.flash([(0,0),(.7,0),(.73,1.),(.79,.15),(.84,.8),(1.0,0)],.62);S.cam=lambda t:((.0,y-.35,.35),18-22*t,64+13*smooth(t/1.2),8*t,15.5)
@shot(57,62.00,s=1,off=0,ev=2.4,**EY)
def wallslide(S):
    y=S.y;S.eye(46.,spin=.42);S.orbit(620,46.,.5,60,w=1.5,big=1.3);S.stander('mia',(2.2,y+9.,0),15,lambda t:{'Head':(0,-22,12*t),'Neck':(0,-16,0),'L UpperArm':(14,8,0),'R UpperArm':(-6,8,0)});motes(S,500,(-5,2,.2),(6,14,6),big=.03);S.cam=lambda t:shake(((.2+.5*t,y-1.,.55),6,20+6*t,2,17),t,51.,.3)
@shot(58,63.36,s=1,off=0,ev=1.8,**EY)
def rising(S):
    y=S.y;S.eye(62.,spin=.34);S.orbit(900,62.,40,560,w=1.0,big=3.4,rs=(.55,.95));S.flyer('tom',lambda t:(9-7*t,y+20-9*t,150+26*t),3.,.8,1.,(1.2,.9,.5));S.cam=lambda t:((-10+6*t,y-12,128+42*t),24-16*t,34+8*t,-12+16*t,20)
@shot(59,64.36,s=1,off=0,ev=2.1,**EY)
def lightning(S):
    y=S.y;S.eye(62.,spin=.30,bright=.55);S.orbit(300,62.,8,260,w=1.1,big=2.);S.flash([(0,1.),(.05,.25),(.10,.9),(.22,.35),(.36,.15),(.40,1.),(.46,.2),(.52,.7),(.75,0)],.22);S.stander('mia',(.9,y+5.,0),10,lambda t:{'Head':(0,-30,0),'Neck':(0,-22,0),'L UpperArm':(24,-30,0),'L Forearm':(50,-50,-20)});S.cam=lambda t:shake(((.1,y-.5,.6),4,38,-6,16),t,53.,.9,1.6)
@shot(60,65.08,s=1,off=0,ev=4.4,mist=0,rain=.1,calm=True,fx='1928')
def farm28(S):
    y=S.y;S.road([(-24,30,0,('Trees','Grass'),(16,40))]);S.wheat(-15,-6,n=6000);S.house(5,-22,46,28);S.tornado((-95,y+620,0),1.05,1,10);cloudlid(S,z=740,cy=620,cx=-95,spin=1.2,dark=.8);S.cam=lambda t:shake(((-15,y+.4*t,1.35),-7,9,0,26),t,54.,.5,1.2)
@shot(61,66.36,s=1,off=0,ev=3.2,mist=0,rain=.1,calm=True,fx='1928')
def farmer28(S):
    y=S.y;S.road([(-12,16,14)]);S.stander('farmer',(-12.3,y+4.2,0),172,lambda t:{'Head':(0,-6-26*smooth((t-.1)/.8),0),'Neck':(0,-22*smooth((t-.1)/.8),0),'Spine1':(0,-8*smooth(t/.9),0),'R UpperArm':(6,-34*smooth((t-.2)/.6),0),'R Forearm':(-60*smooth((t-.2)/.6),-70*smooth((t-.2)/.6),0)}).face(.5)
    import wreck;g=wreck.Wreck(4)
    for i in range(7):g.box((-.63+i*.21,.0,.0),(.205,1.7,.035),wreck.RW,wreck.rotm(np.array([[1.,0,0]]),np.array([.5]))[0])
    g.finish('Cellar',S.X,(-11.0,y+6.4,.5));S.W.append(g);S.light('AREA',(-13.6,y+2.,3.),26,(1,1,1),1.6,(math.radians(48),0,math.radians(-36)));S.cam=lambda t:shake(((-12.0,y+2.35-.12*t,1.20),-9,14,0,29),t,55.,.6,1.2)
@shot(62,67.34,s=1,off=0,ev=1.7,**EY,fx='1928')
def tunnel28(S):
    y=S.y;S.eye(66.,spin=.26);S.orbit(300,66.,10,300,w=.9,big=2.);S.stander('farmer',(-.9,y+2.0,0),190,lambda t:{'Head':(0,-36,0),'Neck':(0,-26,0),'Spine1':(0,-8,0)});S.flash([(0,0),(.25,0),(.28,1.),(.36,.1),(.42,.7),(.6,0)],.4);S.cam=lambda t:shake(((.15,y-.2,.45),-10+6*t,56+6*t,3,16),t,56.,.4,1.)
@shot(63,68.10,s=1,off=0,ev=3.3,mist=0,rain=.1,calm=True,fx='1928')
def lived(S):
    y=S.y;S.road([(-12,18,14)]);p=S.stander('farmer',(-12.3,y+4.2,0),180,lambda t:{'Head':(0,4-6*t,10-14*smooth(t/.9)),'Neck':(0,2,0)});S.light('AREA',(-13.3,y+2.6,2.5),17,(1,1,1),1.,(math.radians(55),0,math.radians(-34)));S.cam=lambda t:shake(((-12.22,y+3.12+.07*t,1.62),-4,1.5,0,38),t,57.,.5,1.2)
# ------------------------------------------------------------------------------------------------ 8  HALFWAY
@shot(64,69.10,s=1,off=0,ev=2.5,**EY)
def halfway(S):
    y=S.y;S.eye(50.,spin=.45,bright=.8);S.orbit(700,50.,.5,70,w=1.6,big=1.5);S.stander('mia',(.3,y+4.4,0),180,lambda t:{'Neck':(0,0,24*smooth(t/.7)),'Head':(0,-4,40*smooth(t/.7)),'Spine1':(0,0,16*smooth(t/.7)),'L UpperArm':(-6,-16,0),'R UpperArm':(8,-10,0)}).face(.5);S.cam=lambda t:shake(((.65-.2*t,y+1.7,1.35),-4,9,0,22),t,61.,.5,1.4)
@shot(65,70.24,s=5,off=0,ev=2.9,mist=.3,rain=.4)
def otherwall(S):
    y=S.y;S.road();S.stander('mia',(.2,y+6.2,.03),0,lambda t:{'L UpperArm':(6-2*t,6,0),'R UpperArm':(-6,6,0),'Head':(0,-16,0),'Neck':(0,-8,0)});S.loose(420,(-30,60,1),(30,120,40),(8,-26,3),big=2.4);S.cam=lambda t:shake(((.8,y+3.1-.2*t,.95),-3,13+2*t,0,22+5*t),t,62.,.6+.9*t,1.8)
@shot(66,71.32,s=5,off=4,ev=2.6,mist=.6,rain=1.)
def lifted(S):
    y=S.y;S.road();S.flyer('mia',lambda t:(.3+.35*sin(t*2.),y+4.9-1.2*t-1.4*t*t*.6,.98+.5*t+1.5*t*t),6.,.95,1.5,(-.7,-1.5,.6),R0=__import__('people').basis(178));S.loose(1300,(-10,4,.2),(12,46,14),(-5,-24,4),big=1.1);S.cam=lambda t:shake(((.3,y+1.3,.95),0,8+15*smooth(t/1.2),5*sin(t*2.6),22),t,63.,1.6+1.6*t,2.2)
@shot(67,72.70,s=3,off=0,ev=3.0,mist=0,rain=.3,calm=True)
def skyline(S):
    y=S.y;S.city(rows=16,layers=8,width=16.,tall=1.15,y0=520);S.haze(2600);cloudlid(S,z=800,cy=1900,cx=-120,spin=1.4,dark=.85);S.tornado((-120,y+1900,-5),1.12,2,6,haze=.18);S.cam=lambda t:shake(((60-16*t,y-60,72),-7,7,0,30),t,64.,.35)
def crowd(S,n,x0,y0,dy,seed=1,v=6.):
    r=np.random.RandomState(seed);W=['tom','ann','dan','mia','leo','eva','old','ann']
    for i in range(n):
        x,d=x0[i%len(x0)]+r.uniform(-.4,.4),y0+dy*i;S.runner(W[(i+seed)%8],lambda t,x=x,d=d,k=r.uniform(.92,1.08):(x,S.y+d-v*k*t,.03),phase=r.rand(),speed=1.15,scream=.9)
@shot(68,73.86,s=4,off=0,ev=2.8,mist=.25,rain=.8,calm=True)
def notalone(S):
    y=S.y;S.city(rows=7,width=24);cloudlid(S,z=680,cy=620,spin=1.6,dark=1.0);S.tornado((-8,y+600,0),.34,0,16,haze=.04,tint=(.36,.38,.40));S.cars([(3.4,y+16,.75,(0,0,.15)),(-4.2,y+24,.75,(0,0,3.3)),(5.4,y+33,.75,(0,0,-.5)),(-2.2,y+41,.75,(0,0,1.2))]);crowd(S,7,(-1.6,1.4,-.2,2.6),8.2,1.5);S.loose(260,(-9,12,3),(12,70,28),(-9,-6,1));S.cam=lambda t:shake(((.3,y+1.2-2.2*t,1.05),0,11,2,21),t,65.,1.7,2.1)
@shot(69,75.06,s=4,off=6,ev=2.8,mist=.25,rain=.8,calm=True)
def two(S):
    y=S.y;S.city(rows=7,seed=5,width=36);cloudlid(S,z=690,cy=620,cx=0,spin=1.6,dark=1.0);S.tornado((-40,y+560,0),.23,0,30,haze=.03,tint=(.36,.38,.40));S.tornado((44,y+600,0),.25,1,20,haze=.05,flip=True,tint=(.36,.38,.40));S.loose(200,(-14,20,4),(16,80,34),(-12,-5,2));S.cam=lambda t:shake(((0,y+4,2.0),0,13,-3,26),t,66.,1.2,2.)
@shot(70,75.80,s=4,off=10,ev=2.7,mist=.2,rain=.8,calm=True)
def three(S):
    y=S.y;S.city(rows=12,seed=8,layers=5,y0=40);S.haze(1700);cloudlid(S,z=760,cy=900,spin=1.6,dark=.7)
    for x,d,k,i,s_,f in((-210,760,0,5,.9,False),(30,980,2,15,1.05,False),(250,820,1,33,.86,True)):S.tornado((x,y+d,-4),s_,k,i,haze=.16,flip=f)
    S.cam=lambda t:shake(((10*t,y-20,118+5*t),1,1.5,3-4*t,19),t,67.,.5,1.4)
@shot(71,76.68,s=4,off=10,ev=2.7,mist=0,rain=.7,calm=True)
def four(S):
    y=S.y;S.city(rows=22,layers=9,seed=11,y0=120);S.haze(3000);cloudlid(S,z=800,cy=1500,spin=1.6,dark=.75)
    for x,d,k,i,s_,f in((-470,1250,0,8,1.0,False),(-130,1650,2,20,1.1,False),(190,1300,1,2,.92,True),(560,1700,0,40,1.12,True)):S.tornado((x,y+d,-5),s_,k,i,haze=.18,flip=f)
    S.cam=lambda t:shake(((-60+45*t,y-150+30*t,260),2-3*t,-3,-3+3*t,18),t,68.,.35)
@shot(72,77.86,s=4,off=0,ev=2.9,mist=0,rain=.6,calm=True)
def blackout(S):
    y=S.y;S.city(rows=20,layers=8,seed=14,y0=80,tall=1.1);S.haze(2600);cloudlid(S,z=760,cy=1500,spin=1.6,dark=.6)
    for x,d,k,i,s_,f in((-330,1300,1,12,.95,False),(40,1500,2,30,1.05,True),(400,1250,0,10,.9,False)):S.tornado((x,y+d,-5),s_,k,i,haze=.2,flip=f)
    n=S.tower.node_tree.nodes['Power'];S.up.append(lambda t:setattr(n.outputs[0],'default_value',S.y+1250-1500*float(np.clip((t-.15)/.95,0,1))));r=np.random.RandomState(5)
    for i in range(16):
        d=1150-70*i;L=S.light('POINT',(r.uniform(-150,150),y+d,30),0,(.45,.85,1.),6.);t0=.12+.055*i
        for a,b in((t0,0),(t0+.035,9e6),(t0+.07,1e6),(t0+.10,1.2e7),(t0+.17,0)):L.data.energy=b*.35;L.data.keyframe_insert('energy',frame=S.F(a*30))
    S.cam=lambda t:shake(((40,y-90+20*t,170),-2,-1,2,20),t,69.,.5)
@shot(73,79.26,s=4,off=0,ev=2.8,mist=.2,rain=.8,calm=True)
def peel(S):
    import wreck
    y=S.y;S.city(rows=6,seed=17,width=17);cloudlid(S,z=650,cy=520,spin=1.7,dark=.7);S.tornado((-14,y+520,0),.32,1,22,haze=.04,tint=(.36,.38,.40));g=wreck.Wreck(3);r=g.r;b=[q for q in S.bl if q[0]>0][3:];x,yy,w,d,h=min([q for q in S.bl if q[0]>0],key=lambda q:abs(q[1]-(y+48))+(0 if q[4]>30 else 60));fx=x-w/2-.08
    for i in range(int(d/1.6)):
        for j in range(int(min(h,70)/1.9)):g.box((fx,yy-d/2+(i+.5)*1.6,1.+(j+.5)*1.9),(.03,1.5,1.8),r.choice([wreck.PN,wreck.GL,wreck.PN]))
    g.finish('Peel',S.X);g.dyn((-15,-9,3),.45,(1.,2.6),7.,1.);g.release(lambda c:.02+np.abs(c[:,2]-22)*.018+np.abs(c[:,1]-yy)*.012,.08);g.puff=1.2;S.W.append(g)
    S.car(lambda t:((-3.6+1.6*t,y+26-7*t,10+3*t),(.6+2.8*t,.5+1.7*t,1.+t)));S.flyer('dan',lambda t:(-2.6+1.2*t,y+13-2.5*t,5.6+1.2*t),8.,1.,1.5,(1.6,2.2,.8));S.flyer('ann',lambda t:(3.6-1.6*t,y+17-3*t,8.4+1.4*t),14.,1.,1.5,(-2.,1.2,1.4));S.loose(420,(-12,10,1),(12,60,30),(-10,-8,3));S.cam=lambda t:shake(((-.6,y+2,1.1),3,28+3*t,-7+7*t,18),t,70.,1.6,2.)
@shot(74,80.22,s=4,off=2,ev=2.7,mist=0,rain=0,shutter=.3)
def clock2(S): clockwall(S,16*3600+58*60+30,0,(2.6,0),stop=True)
@shot(75,81.18,s=4,off=0,ev=2.7,mist=.3,rain=.9,calm=True)
def merge(S):
    y=S.y;S.city(rows=6,seed=21,width=44);cloudlid(S,z=700,cy=600,spin=1.9,dark=.6)
    for x,x1,k,i,s_,f in((-125,-34,0,3,.40,False),(-45,-12,2,22,.46,False),(40,12,1,36,.42,True),(120,38,0,28,.38,True)):
        o=S.tornado((x,y+620+abs(x)*.4,0),s_*.82,k,i,haze=.05,flip=f,tint=(.36,.38,.40))
        S.up.append(lambda t,o=o,x=x,x1=x1:setattr(o.location,'x',x+(x1-x)*float(smooth(t/1.3))))
    S.stander('mia',(.2,y+7.5,.03),0,lambda t:{'Head':(0,-14,0),'Neck':(0,-8,0),'L UpperArm':(2,6,0),'R UpperArm':(-2,6,0)});S.loose(500,(-14,14,1),(16,80,36),(-7,-10,5),big=1.3);S.cam=lambda t:shake(((.75,y+3.6-1.2*t,.7),-2,14,0,19),t,71.,.9+.7*t,1.8)
@shot(76,82.44,s=5,off=0,ev=2.9,mist=.5,rain=1.)
def watching(S):
    y=S.y;S.road();p=S.stander('mia',(.35,y+3.3,.03),180,lambda t:{'Head':(0,-4,0),'Neck':(0,0,0),'L UpperArm':(-8,-8,0)});p.face(.2)
    S.light('AREA',(1.6,y+1.5,2.4),13,(.75,.88,.95),1.,(math.radians(58),0,math.radians(38)));S.loose(900,(-10,8,.3),(12,60,14),(-3,-23,2),big=1.1);S.cam=lambda t:shake(((.33,y+1.55+.55*t,1.55),1,5,0,28),t,72.,1.+1.8*t,2.)
