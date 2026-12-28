"""The shots of the ten-second test. usage: plan.py id frames|all pct spp"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from stage import *
N={1:45,2:42,3:39,4:36,5:42,6:39,7:57}
def wood(q):
    P=q.n('ShaderNodeTexCoord').outputs['Object'];r=q.n('ShaderNodeObjectInfo').outputs['Random'];g=q.noise(q.n('ShaderNodeMapping',{0:P,3:(9.,1.,9.)}).outputs[0],3.5,6,.65);return pbr(q,q.n('ShaderNodeMix',{0:1.,6:q.ramp(g,(.3,(.10,.075,.055)),(.68,(.34,.285,.225))),7:q.mix(r,(.75,.75,.78,1),(1.15,1.08,1.,1))},data_type='RGBA',blend_type='MULTIPLY').outputs[2],.75,Normal=bump(q,g,.5,.01))
def s1(pct,spp):
    """phone in hand on a jetty of the lake, people watching; ten kilometres to the summit"""
    p=(-9000.,-9500.);O=(*p,53.75);S=Day(N[1],O,pct,spp,1,lava=.0,wind=.12);v=SUM-np.array(O);az=math.atan2(v[0],v[1]);d=np.array([math.sin(az),math.cos(az),0]);sd=np.array([d[1],-d[0],0]);W=mat('Plank',wood,False);yaw=-az
    for i in range(46): S.box('pl',(2.3,.17,.05),tuple(d*(-1.2+i*.186)+[0,0,-.02+.006*math.sin(i*7)]),W,(0,0,yaw+.004*math.sin(i*5)))
    for sg in(-1,1):
        S.box('beam',(.12,9.2,.18),tuple(d*3.0+sd*sg*.95+[0,0,-.14]),W,(0,0,yaw))
        for i in range(4):S.box('post',(.16,.16,2.6 if i%2 else 2.0),tuple(d*(1.2+i*2.1)+sd*sg*1.16+[0,0,-.55]),W,(0,0,yaw))
    def water(q):
        P=q.n('ShaderNodeTexCoord').outputs['Object'];w=q.n('ShaderNodeValue');w.name='W';M=q.n('ShaderNodeCombineXYZ',{2:w.outputs[0]}).outputs[0];P=q.n('ShaderNodeVectorMath',{0:P,1:M}).outputs[0];h=q.m('ADD',q.m('MULTIPLY',q.noise(P,.35,4,.55),1.),q.m('MULTIPLY',q.noise(P,2.4,4,.6),.22));return q.n('ShaderNodeBsdfPrincipled',{'Base Color':(.010,.040,.055,1),'Roughness':.05,'IOR':1.33,'Normal':bump(q,h,.55,.5)}).outputs[0]
    m=mat('LakeNear',water,False);g=lambda n:np.geomspace(1.5,2600,n);x=np.r_[-g(20)[::-1],g(20)];X,Y=np.meshgrid(x,x);n=40;i=np.arange(n*(n-1)).reshape(n-1,n)[:,:-1].ravel();world.obj('Lake',world.new_mesh('Lake',np.stack([X,Y,0*X-.62],-1).reshape(-1,3),np.stack([i,i+1,i+n+1,i+n],1),mats=[m]),S.X);S.up.append(lambda t:setattr(m.node_tree.nodes['W'].outputs[0],'default_value',t*.55))
    P=lambda f,s_:tuple(d*f+sd*s_+[0,0,.03]);y=math.degrees(az);J=lambda t:max(0,1-abs(t-.52)/.14)
    S.stander('mia',P(4.4,-.52),y+4,lambda t:{'Head':(0,-6-6*J(t),0),'R UpperArm':(6*J(t),-8*J(t),0),'L UpperArm':(-6*J(t),-8*J(t),0)},wind=.15);S.stander('tom',P(5.3,.42),y-6,lambda t:{'Head':(0,-7-7*J(t),0),'Spine1':(0,-5*J(t),0)},wind=.15);S.stander('eva',P(6.9,-.15),y+10,lambda t:{'Head':(0,-7,0)},wind=.15)
    S.cam=lambda t:shake(S.look((d*.1+[0,0,1.62]),v+np.array([0,0,250.+500*t]),43),t,3.,.55+1.2*math.exp(-((t-.62)/.18)**2),1.4);return S
def s2(pct,spp):
    """helicopter close to the summit"""
    S=Day(N[2],(0,0,0),pct,spp,2,lava=1.);S.cam=lambda t:shake(S.look((-2500+260*t,900-420*t,3150+40*t),(30,60,2950+60*t),30),t,5.,.35,1.1);return S
def s3(pct,spp):
    """running away and looking back: the avalanche of ash comes down the road"""
    S=Day(N[3],pct=pct,spp=spp,id=3,terrain=False).roadset(2,4,clear=[(6,20,8)]);y=S.y;v=5.4
    for w,x,d,ph,st,sp in(('ann',-1.0,5.2,.1,'back',5.6),('dan',.95,6.6,.55,'plain',5.9),('eva',-2.3,9.4,.8,'flail',5.6),('tom',2.4,12.5,.3,'cover',5.9)):S.runner(w,lambda t,x=x,d=d,sp=sp:(x+.15*t+.07*math.sin(t*4+d),y+d-sp*t,.03),phase=ph,style=st,scream=.8)
    S.cam=lambda t:shake(((.1+.2*math.sin(t*3),y-v*t,1.60+.055*abs(math.sin(t*8.6))),2.2*math.sin(t*4.3)-1.,7.5+1.6*math.sin(t*8.6),2.5*math.sin(t*4.3+.6),25),t,9.,1.8,2.2);return S
def m_lava(q):
    P=q.n('ShaderNodeAttribute',attribute_name='flow').outputs[1];v=q.n('ShaderNodeTexVoronoi',{'Vector':q.n('ShaderNodeMix',{0:.30,4:P,5:q.n('ShaderNodeTexNoise',{'Vector':P,'Scale':2.2,'Detail':5}).outputs[1]},data_type='VECTOR').outputs[1],'Scale':1.5},feature='DISTANCE_TO_EDGE').outputs[0];n=q.noise(P,1.1,6,.65);f=q.noise(P,9.,5,.7);hot=q.n('ShaderNodeAttribute',attribute_name='hot').outputs[2]
    crk=q.ramp(q.m('ADD',v,q.m('MULTIPLY',q.m('SUBTRACT',f,.5),.10)),(.0,.85),(.035,.30),(.085,.0));h=q.m('ADD',q.m('MULTIPLY',crk,q.ramp(n,(.36,.10),(.64,1.))),q.m('MULTIPLY',hot,q.ramp(q.m('ADD',q.m('MULTIPLY',n,.6),q.m('MULTIPLY',f,.4)),(.47,0.),(.62,1.))));h=q.m('MINIMUM',h,1.);b=q.n('ShaderNodeBsdfPrincipled',{'Base Color':q.mix(f,(.012,.010,.010,1),(.060,.052,.048,1)),'Roughness':.62,'Normal':bump(q,q.m('ADD',f,q.m('MULTIPLY',v,1.5)),1.,.07)})
    q.t.links.new(q.ramp(h,(.0,(.6,.01,.0)),(.35,(1.,.06,.004)),(.75,(1.,.22,.02)),(1.,(1.,.45,.10))),b.inputs['Emission Color']);q.t.links.new(q.m('MULTIPLY',q.m('POWER',h,1.8),11.),b.inputs['Emission Strength']);return b.outputs[0]
def s4(pct,spp):
    """lava comes down the road, a few metres from the lens"""
    S=Day(N[4],pct=pct,spp=spp,id=4,terrain=False).roadset(2,4,clear=[(-6,10,9),(6,10,9)]);y=S.y;S.clear(0,12,0,('Grass',),(9,14));nx,ny=230,330;X,Y=np.meshgrid(np.linspace(-7.5,7.5,nx),np.linspace(0,30,ny),indexing='ij');i=np.arange((nx-1)*ny).reshape(nx-1,ny)[:,:-1].ravel();me=world.new_mesh('Lava',np.zeros((nx*ny,3)),np.stack([i,i+ny,i+ny+1,i+1],1),mats=[mat('Lava',m_lava,False)]);o=world.obj('Lava',me,S.X);A=me.attributes.new('flow','FLOAT_VECTOR','POINT');H=me.attributes.new('hot','FLOAT','POINT')
    from fluid import noise
    N1=noise((400,900,1),42,1)[...,0];N2=noise((400,900,1),15,2)[...,0];N3=noise((400,900,1),6,3)[...,0];sm=lambda a,u,v:cv2.remap(a,v.astype('f4'),u.astype('f4'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
    def up(t):
        fr=9.6-2.3*t;edge=fr+1.1*sm(N1,(X+8)*24,0*X+40+t*4)*1.0+.35*sm(N2,(X+8)*24,0*X+300+t*8);d=Y;u,vv=(X+8)*24,(Y+1.2*t)*20+60;L=1.35+.35*sm(N1,u,vv);prof=np.clip(1-np.exp(-d/1.1),0,1)**.55;roll=np.clip(1-d/2.2,0,1);side=np.clip((6.6+.8*sm(N1,Y*20+50,0*X+500)-abs(X))/1.6,0,1)**.5
        z=(L*prof+.24*sm(N2,u,vv)*prof+.09*sm(N3,u,vv)*prof)*side-.12*(1-side);yy=edge+d-.35*roll*np.sin(np.clip(z,0,1.4)*2.2);xx=X+.10*sm(N3,vv,u)*prof
        me.vertices.foreach_set('co',np.stack([xx,y+yy,z],-1).astype('f4').ravel());arc=d-1.2*t+np.clip(1-d/1.6,0,1)*z*.9;A.data.foreach_set('vector',np.stack([X,Y+1.2*t*.9,z*.6],-1).astype('f4').ravel());H.data.foreach_set('value',(np.clip(1-d/1.5,0,1)**1.3*.80+.18*np.clip(-sm(N2,u,vv),0,1)).astype('f4').ravel());me.update();o.update_tag()
    S.up.append(up);S.light('AREA',(0,y+8.,.4),160,(1.,.30,.06),7.,(math.radians(78),0,0));S.car(lambda t:((-1.75,y+9.6-1.0*t,.75+.30*t),(.16*t+.02,-.20*t,.75+.22*t)))
    S.cam=lambda t:shake(((.55,y+.2-.75*t,.85+.05*t),-3.5,8.5,0,25),t,17.,1.3,1.6);return S
def s5(pct,spp):
    """the farmhouse is hit"""
    S=Day(N[5],pct=pct,spp=spp,id=5,terrain=False).roadset(2,4,clear=[(-8,30,17),(4,20,10)]);y=S.y;w=S.house(11,-6.2,30,14);S.clear(-6.2,30,0,('Grass',),(6,6));w.dyn((3,-21,6),.55,(1.6,3.6),9.,.5);w.release(lambda c:.40+np.clip(y+34-c[:,1],0,9)*.022+np.clip(8.6-c[:,2],0,9)*.012,.05);w.tr[w.c[:,2]<.5]=1e9;w.nodust=True
    S.cam=lambda t:shake(((1.6,y+3.-1.6*t,1.7),-9.5,9,1.2*math.sin(t*3),25),t,21.,1.2+2.2*np.clip(t-.4,0,1),1.8);return S
def s6(pct,spp):
    """behind the wheel, driving under the column"""
    import carmodel
    S=Day(N[6],pct=pct,spp=spp,id=6,terrain=False).roadset(1,6,clear=[(3,25,8)]);y=S.y;R=carmodel.interior(S.sc,1);x0=1.75;pth=lambda t:(x0-.9*max(0,t-.55)**2*2.2,y-2+19*t,-.02);e=bpy.data.objects.new('Drive',None);S.X.objects.link(e);R.parent=e;yaw=lambda t:.13*max(0,min(1,(t-.6)/.4));S.key(e,lambda t:(pth(t),(0,0,yaw(t))))
    for o in bpy.data.objects:
        if o.name.startswith('Refl'):o.hide_render=True
        elif o.name.startswith(('SteeringWheel',)):S.key(o,lambda t:((-.37,.375,.955),(math.radians(-24),0,2.2*yaw(t))))
    def cam(t):
        p=np.array(pth(t));a=yaw(t);c,s_=math.cos(a),math.sin(a);l=np.array([-.25,-.12,1.18]);q=p+np.array([c*l[0]-s_*l[1],s_*l[0]+c*l[1],l[2]]);k=.25;b=shake((q,-math.degrees(a)+4,7.5,0,23),t,31.,.6,2.);return b[0]*1.,b[1],b[2],b[3],b[4]
    L=S.light('AREA',(-.1,-.9,1.35),5.5,(.85,.93,1.),1.0,(math.radians(80),0,0));L.parent=e
    S.cam=cam;return S
def headless(p):
    """the camera is this person's eyes: remove head and hair, keep body and hands"""
    import bmesh
    for o in p.me:
        k=[i for i,m in enumerate(o.material_slots) if m.material and any(w in m.material.name.lower() for w in('head','opacity','hair'))];print('HEADLESS',o.name,[m.material.name for m in o.material_slots],k);b=bmesh.new();b.from_mesh(o.data);bmesh.ops.delete(b,geom=[f for f in b.faces if f.material_index in k],context='FACES');b.to_mesh(o.data);b.free()
def s7(pct,spp):
    """last look: own arms go up and the wall closes over the lens"""
    S=Day(N[7],pct=pct,spp=spp,id=7,terrain=False).roadset(3,4,clear=[(3,15,9)]);y=S.y
    for w,x,d,ph,st,sp in(('leo',-1.5,9.,.2,'cover',6.4),('mia',1.6,13.,.6,'back',6.2)):S.runner(w,lambda t,x=x,d=d,sp=sp:(x+.1*t,y+d-sp*t,.03),phase=ph,style=st,scream=1.)
    sm=lambda a,b,t:float(np.clip((t-a)/(b-a),0,1))**2*(3-2*float(np.clip((t-a)/(b-a),0,1)))
    up=lambda t:sm(.55,.95,t);me_=S.stander('dan',(0,y-.13,.03),0,lambda t:{'L UpperArm':(20*up(t),-(110+10*t)*up(t),-98*up(t)),'R UpperArm':(-20*up(t),-(114+10*t)*up(t),80*up(t))},wind=.6);S.late.pop();headless(me_)
    S.cam=lambda t:shake(((0,y-.04,1.64),-1,9+13*sm(.1,1.3,t),2*math.sin(t*2.6),23),t,47.,1.2+1.6*t,1.8);return S
if __name__=='__main__':
    k=int(sys.argv[1]);fr=range(N[k]) if sys.argv[2]=='all' else [int(a) for a in sys.argv[2].split(',')];S=globals()[f's{k}'](int(sys.argv[3]),int(sys.argv[4]));S.render(fr,sys.argv[5] if len(sys.argv)>5 else R0+f'/renders/g{k}')
