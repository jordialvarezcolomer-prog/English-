"""Environment: wet rural road, verges, wind-bent trees, power line, fence, barn, debris. All objects are real meshes."""
import bpy,json,os,math,numpy as np
from mathutils import Matrix,Vector
import shots
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); TEX=ROOT+'/assets/textures/'
HAZE=(.150,.166,.160); HAZE_L={1:430,2:480,3:520,4:380,5:420}
HAZE_C={1:1.,2:.92,3:.80,4:.66,5:.46}   # the storm shadows the air as it gets closer
WIND=np.array([-.93,.36])
class NT:
    """tiny node-tree helper"""
    def __init__(s,t): s.t=t
    def n(s,ty,ins=None,**k):
        x=s.t.nodes.new(ty)
        for a,b in k.items(): setattr(x,a,b)
        for a,b in (ins or {}).items():
            if hasattr(b,'is_output'): s.t.links.new(b,x.inputs[a])
            else: x.inputs[a].default_value=b
        return x
    def m(s,op,a,b=0.,c=0.): return s.n('ShaderNodeMath',{0:a,1:b,2:c},operation=op).outputs[0]
    def mix(s,f,a,b): return s.n('ShaderNodeMix',{0:f,6:a,7:b},data_type='RGBA').outputs[2]
    def ramp(s,f,*st):
        r=s.n('ShaderNodeValToRGB',{0:f}); e=r.color_ramp.elements
        while len(e)<len(st): e.new(.5)
        for q,(p,c) in zip(e,st): q.position=p; q.color=(*(c if hasattr(c,'__len__') else (c,)*3),1)
        return r.outputs[0]
    def noise(s,v,sc,d=4,r=.55,dist=0.): return s.n('ShaderNodeTexNoise',{'Vector':v,'Scale':sc,'Detail':d,'Roughness':r,'Distortion':dist}).outputs[0]
    def img(s,p,v=None,data=False,**k):
        i=bpy.data.images.load(p if os.path.isabs(p) else TEX+p,check_existing=True)
        if data: i.colorspace_settings.name='Non-Color'
        return s.n('ShaderNodeTexImage',{'Vector':v} if v else {},image=i,**k)
def haze_group():
    g=bpy.data.node_groups.get('RainHaze')
    if g: return g
    g=bpy.data.node_groups.new('RainHaze','ShaderNodeTree')
    g.interface.new_socket('Shader',in_out='INPUT',socket_type='NodeSocketShader');g.interface.new_socket('Shader',in_out='OUTPUT',socket_type='NodeSocketShader')
    q=NT(g);gi=q.n('NodeGroupInput');go=q.n('NodeGroupOutput');cd=q.n('ShaderNodeCameraData')
    L=q.n('ShaderNodeValue');L.name='HazeL';L.outputs[0].default_value=400
    f=q.m('SUBTRACT',1.,q.m('EXPONENT',q.m('MULTIPLY',q.m('DIVIDE',cd.outputs['View Distance'],L.outputs[0]),-1.)))
    e=q.n('ShaderNodeEmission',{0:(*HAZE,1)}); e.name='HazeCol'
    mx=q.n('ShaderNodeMixShader',{0:f,1:gi.outputs[0],2:e.outputs[0]});g.links.new(mx.outputs[0],go.inputs[0]);return g
def mat(name,fn,haze=True):
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();q=NT(m.node_tree)
    sh=fn(q)
    if haze: h=q.n('ShaderNodeGroup',{},node_tree=haze_group());m.node_tree.links.new(sh,h.inputs[0]);sh=h.outputs[0]
    o=q.n('ShaderNodeOutputMaterial');m.node_tree.links.new(sh,o.inputs[0]);return m
def pbr(q,col,rough,**k):
    d={'Base Color':(*col,1) if isinstance(col,tuple) and len(col)==3 else col,'Roughness':rough}
    d.update({a.replace('_',' '):b for a,b in k.items()}); return q.n('ShaderNodeBsdfPrincipled',d).outputs[0]
def bump(q,h,st,dist=.02): return q.n('ShaderNodeBump',{'Height':h,'Strength':st,'Distance':dist}).outputs[0]
def m_road(q):
    P=q.n('ShaderNodeTexCoord').outputs['Object']; s=q.n('ShaderNodeSeparateXYZ',{0:P}); x,y=s.outputs[0],s.outputs[1]
    fine=q.noise(P,55,3,.7); agg=q.n('ShaderNodeTexVoronoi',{'Vector':P,'Scale':95}).outputs[0]
    big=q.noise(P,.35,4); st=q.n('ShaderNodeMapping',{0:P,3:(1.,.06,1.)}).outputs[0]; streak=q.noise(st,1.8,4,.6)
    col=q.ramp(q.m('ADD',q.m('MULTIPLY',fine,.5),q.m('MULTIPLY',big,.5)),(.3,(.012,.0125,.013)),(.72,(.045,.045,.044)))
    # tyre polished tracks
    # sealed cracks
    ck=q.n('ShaderNodeTexVoronoi',{'Vector':q.n('ShaderNodeMix',{0:.12,4:P,5:q.n('ShaderNodeTexNoise',{'Vector':P,'Scale':1.3,'Detail':4}).outputs[1]},data_type='VECTOR').outputs[1],'Scale':.33},feature='DISTANCE_TO_EDGE').outputs[0]
    ckm=q.m('MULTIPLY',q.m('LESS_THAN',ck,.0075),q.m('GREATER_THAN',big,.47)); col=q.mix(q.m('MULTIPLY',ckm,.8),col,(.006,.006,.006,1))
    # paint: double yellow centre, white edges, worn
    ax=q.m('ABSOLUTE',x); wear=q.ramp(q.noise(P,7,6,.75),(.36,0.),(.55,1.))
    yl=q.m('MULTIPLY',q.m('GREATER_THAN',ax,.07),q.m('LESS_THAN',ax,.18)); wl=q.m('MULTIPLY',q.m('GREATER_THAN',ax,3.32),q.m('LESS_THAN',ax,3.45))
    col=q.mix(q.m('MULTIPLY',yl,q.m('MULTIPLY',wear,.85)),col,(.21,.145,.040,1)); col=q.mix(q.m('MULTIPLY',wl,q.m('MULTIPLY',wear,.85)),col,(.34,.34,.32,1))
    # standing water: puddles + wheel ruts
    rut=q.m('ADD',q.m('EXPONENT',q.m('MULTIPLY',q.m('POWER',q.m('SUBTRACT',ax,1.02),2.),-9.)),q.m('EXPONENT',q.m('MULTIPLY',q.m('POWER',q.m('SUBTRACT',ax,2.55),2.),-9.)))
    wet=q.ramp(q.m('ADD',q.m('MULTIPLY',rut,.24),q.m('MULTIPLY',q.m('ADD',streak,big),.5)),(.50,0.),(.66,1.))
    ro=q.m('ADD',q.m('MULTIPLY',q.m('SUBTRACT',1.,wet),.26),q.m('ADD',.055,q.m('MULTIPLY',fine,.06)))
    # rain-roughened water film + aggregate
    rp=q.noise(P,16,2,.5); h=q.m('ADD',q.m('MULTIPLY',q.m('ADD',agg,fine),q.m('SUBTRACT',1.05,wet)),q.m('MULTIPLY',rp,.5))
    return pbr(q,col,ro,Normal=bump(q,h,.30,.006),IOR=1.36,Specular_IOR_Level=.62)
def m_ground(q):
    P=q.n('ShaderNodeTexCoord').outputs['Object']; g=q.img('grass.jpg',q.n('ShaderNodeMapping',{0:P,3:(.22,.22,.22)}).outputs[0]).outputs[0]
    d=q.img('dirt_color.jpg',q.n('ShaderNodeMapping',{0:P,3:(.31,.31,.31)}).outputs[0]).outputs[0]
    n=q.noise(P,.09,6,.62); n2=q.noise(P,.013,4)
    c=q.mix(q.ramp(n,(.44,0.),(.60,1.)),g,d); hs=q.n('ShaderNodeHueSaturation',{'Saturation':.62,'Value':.34,'Color':c}).outputs[0]
    c=q.mix(q.ramp(n2,(.42,0.),(.56,.75)),hs,(.040,.036,.020,1)); return pbr(q,c,.75,Normal=bump(q,q.noise(P,3.,6,.7),.7,.12))
def m_gravel(q):
    P=q.n('ShaderNodeTexCoord').outputs['Object']; v=q.n('ShaderNodeTexVoronoi',{'Vector':P,'Scale':34}); c=q.mix(.55,q.ramp(v.outputs[1],(0.,(.028,.025,.021)),(1.,(.095,.088,.078))),(.030,.027,.021,1))
    return pbr(q,c,q.ramp(q.noise(P,1.5,3),(.4,.18),(.6,.6)),Normal=bump(q,v.outputs[0],-.8,.03))
def m_leaf(tex,tint):
    def f(q):
        i=q.img(tex); c=q.n('ShaderNodeHueSaturation',{'Saturation':.62,'Value':1.,'Color':i.outputs[0]}).outputs[0]; r=q.n('ShaderNodeObjectInfo').outputs['Random']
        c=q.n('ShaderNodeMix',{0:1.,6:c,7:q.mix(r,(*[t*.75 for t in tint],1),(*tint,1))},data_type='RGBA',blend_type='MULTIPLY').outputs[2]
        b=q.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':.38,'Specular IOR Level':.4}).outputs[0]; tl=q.n('ShaderNodeBsdfTranslucent',{0:c}).outputs[0]
        s=q.n('ShaderNodeMixShader',{0:.28,1:b,2:tl}).outputs[0]; tr=q.n('ShaderNodeBsdfTransparent').outputs[0]
        h=q.n('ShaderNodeGroup',{},node_tree=haze_group());q.t.links.new(s,h.inputs[0])   # haze only on the opaque part
        return q.n('ShaderNodeMixShader',{0:q.m('GREATER_THAN',i.outputs[1],.45),1:tr,2:h.outputs[0]}).outputs[0]
    return f
def m_bark(k):
    def f(q): i=q.img(k+'_color_1k.jpg'); return pbr(q,q.n('ShaderNodeHueSaturation',{'Saturation':.6,'Value':.38,'Color':i.outputs[0]}).outputs[0],.55,Normal=bump(q,i.outputs[0],.6,.03))
    return f
def m_blade(q):
    r=q.n('ShaderNodeObjectInfo').outputs['Random']; u=q.n('ShaderNodeUVMap').outputs[0]; v=q.n('ShaderNodeSeparateXYZ',{0:u})
    c=q.mix(v.outputs[0],q.mix(r,(.030,.042,.013,1),(.052,.055,.019,1)),(.125,.100,.050,1)); c=q.mix(q.m('MULTIPLY',v.outputs[1],.5),c,(.105,.092,.048,1))
    b=pbr(q,c,.42); t=q.n('ShaderNodeBsdfTranslucent',{0:c}).outputs[0]; return q.n('ShaderNodeMixShader',{0:.3,1:b,2:t}).outputs[0]
def flat(c,r,**k): return lambda q: pbr(q,c,r,**k)
def m_wood(q):
    P=q.n('ShaderNodeTexCoord').outputs['Object']; n=q.noise(q.n('ShaderNodeMapping',{0:P,3:(6.,6.,.5)}).outputs[0],3,6,.7); return pbr(q,q.ramp(n,(.3,(.022,.018,.014)),(.75,(.085,.074,.062))),.5,Normal=bump(q,n,.6,.02))
def m_metal(q):
    P=q.n('ShaderNodeTexCoord').outputs['Object']; n=q.noise(P,2.2,6,.7); c=q.ramp(n,(.42,(.20,.205,.21)),(.62,(.085,.042,.022))); return pbr(q,c,q.ramp(n,(.4,.32),(.6,.7)),Metallic=.7)
def new_mesh(name,V,F,uv=None,mats=(),mi=None,smooth=True):
    me=bpy.data.meshes.new(name); V=np.asarray(V,np.float32)
    if isinstance(F,np.ndarray):
        n,k=F.shape; me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(n*k);me.loops.foreach_set('vertex_index',F.astype('i').ravel());me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(0,n*k,k,dtype='i'))
        me.update(calc_edges=True)
        if uv is not None: l=me.uv_layers.new(name='UVMap');l.data.foreach_set('uv',np.asarray(uv,np.float32)[F.ravel()].ravel())
    else: me.from_pydata(V.tolist(),[],F);me.update()
    for m in mats: me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,'i'))
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    me.update(); return me
def obj(name,me,col,loc=(0,0,0),rot=(0,0,0),sc=1.):
    o=bpy.data.objects.new(name,me);o.location=loc;o.rotation_euler=rot;o.scale=(sc,)*3 if np.isscalar(sc) else sc;col.objects.link(o);return o
def collection(n):
    c=bpy.data.collections.new(n);bpy.context.scene.collection.children.link(c);return c
def wind_keys(ob,V,H,seed,lean,leafmask=None,flut=.12):
    """shape keys: steady lean downwind + two sway modes + leaf flutter"""
    r=np.random.RandomState(seed);u=np.clip(V[:,2]/H,0,1.2); w=np.array([WIND[0],WIND[1],0.])
    def bend(A,p=1.7):
        d=A*H*u**p; o=V.copy(); o[:,:2]+=d[:,None]*w[:2]; o[:,2]-=.5*d*d/np.maximum(V[:,2],.3)*.9; return o
    rad=np.hypot(V[:,0],V[:,1])/(H*.4)
    ph=V@np.array([.9,.7,.55])*(7./H)
    ob.shape_key_add(name='Basis'); K={}
    # windward branches fold over the crown
    b=bend(lean); side=(V[:,:2]@w[:2]); fold=np.clip(-side,0,None)*.55*np.clip(lean*3,0,1); b[:,:2]+=fold[:,None]*w[:2]
    K['lean']=b; s=bend(.10,1.5)-V
    K['swayA']=V+s*(1+.5*np.sin(ph))[:,None]
    q=np.stack([np.sin(ph*1.7+1),np.cos(ph*2.1),np.sin(ph*1.3+2)],1)*(.022*H*(.25*u+rad)*np.clip(u*3,0,1))[:,None]; K['swayB']=V+q
    if leafmask is not None:
        for nm in('fl1','fl2'):
            n=len(V)//4+1; j=r.randn(n,3)*flut; o=V.copy(); jj=np.repeat(j,4,0)[:len(V)]*(np.tile([0,0,1,1],n)[:len(V),None]+.3); o[leafmask]+=jj[leafmask]; K[nm]=o
    for k,o in K.items(): sk=ob.shape_key_add(name=k); sk.slider_min=-3;sk.slider_max=3; sk.data.foreach_set('co',o.astype(np.float32).ravel())
    ob['wseed']=seed; return ob.data.shape_keys
SK=[]   # (shape_keys, seed, gain)
def drive_wind(f,s):
    t=f/30.; g={1:.62,2:.80,3:1.0,4:1.15,5:1.25}[s]
    if s==4: a=shots.SHOTS[4][0]; g+=.30*math.exp(-((f-a)/30-.7)**2/.09)
    for sk,seed,gain in SK:
        n=shots._n; k=sk.key_blocks; w=g*gain
        v=dict(lean=w*(1+.20*n(t*.8,seed+.1)),swayA=w*1.1*n(t*1.5,seed+.2),swayB=w*1.5*n(t*2.4,seed+.3),fl1=1.2*w*math.sin(t*31+seed),fl2=1.2*w*math.sin(t*23+seed*2))
        for a,b in v.items():
            if a in k: k[a].value=b
def load_tree(fn,seed):
    d=json.load(open(fn)); P=[];U=[];F=[];mi=[]; o=0
    for m,k in enumerate('bl'):
        p=np.array(d[k]['p'],np.float32).reshape(-1,3);u=np.array(d[k]['u'],np.float32).reshape(-1,2);i=np.array(d[k]['i']).reshape(-1,3)+o
        P.append(np.stack([p[:,0],-p[:,2],p[:,1]],1));U.append(u);F.append(i);mi+=[m]*len(i);o+=len(p)
    V=np.concatenate(P);nb=len(P[0]);H=V[:,2].max();V/=H;U=np.concatenate(U); U[:nb,1]*=1.; 
    U[nb:,1]=1-U[nb:,1] if False else U[nb:,1]
    lt=d['leaf'];tint={'oak':(.40,.44,.26),'ash':(.34,.42,.25),'aspen':(.42,.44,.24),'pine':(.26,.33,.24)}[lt]
    ms=[mat('bark_'+d['bark'],m_bark(d['bark'])),mat('leaf_'+lt,m_leaf(lt+'_color.png',tint),False)]
    me=new_mesh(d['name'],V,np.concatenate(F),U,ms,mi); mask=np.arange(len(V))>=nb
    return me,V,mask,d['name']
def grass_patch(seed,n,h,rad):
    r=np.random.RandomState(seed);V=[];F=[];U=[]
    for i in range(n):
        x,y=r.uniform(-rad,rad,2);a=r.uniform(0,6.28);hh=h*r.uniform(.45,1.25);w=r.uniform(.004,.009)*(1+h);c=r.rand();cx,cy=math.cos(a)*w,math.sin(a)*w;bx,by=r.normal(0,.22,2)*hh;b=len(V)
        for k,z in enumerate((0,.45,.8)):
            q=1-.35*k; V+=[(x-cx*q+bx*z*z,y-cy*q+by*z*z,z*hh),(x+cx*q+bx*z*z,y+cy*q+by*z*z,z*hh)];U+=[(c,z)]*2
        V.append((x+bx,y+by,hh));U.append((c,1)); F+=[(b,b+1,b+3),(b,b+3,b+2),(b+2,b+3,b+5),(b+2,b+5,b+4),(b+4,b+5,b+6)]
    return np.array(V,np.float32),np.array(F),np.array(U)
def ground_z(x,y):
    ax=np.abs(x); d=np.clip((ax-4.4)/2.2,0,1); ditch=-.42*np.sin(np.pi*np.clip((ax-4.3)/4.2,0,1))**2
    roll=(.9*np.sin(x*.021+y*.013)+.7*np.sin(y*.031-x*.017+2))*np.clip((ax-12)/60,0,1)
    return -.03+ditch+roll*.8
def build(sc,s,exterior=False):
    """environment around the stretch of road used by shot s"""
    y0=shots.car(shots.SHOTS[s][0])['y']; r=np.random.RandomState(900+s); SK.clear()
    haze_group().nodes['HazeL'].outputs[0].default_value=HAZE_L[s]; haze_group().nodes['HazeCol'].inputs[0].default_value=(*[c*HAZE_C[s] for c in HAZE],1)
    C=collection('Terrain')
    ys=np.concatenate([np.arange(-30,140,1.),np.arange(140,400,6),np.arange(400,1300,60)])+y0; xs=np.linspace(-3.62,3.62,15)
    X,Y=np.meshgrid(xs,ys,indexing='ij');Z=.035*(1-(X/3.62)**2)
    def gridf(a,b): i=np.arange((a-1)*b).reshape(a-1,b)[:,:-1].ravel(); return np.stack([i,i+b,i+b+1,i+1],1)
    obj('Road',new_mesh('Road',np.stack([X,Y,Z],-1).reshape(-1,3),gridf(len(xs),len(ys)),mats=[mat('WetAsphalt',m_road)]),C)
    for sg in(-1,1):
        xx=np.sort(sg*np.array([3.5,3.7,3.95,4.2,4.5])); X,Y=np.meshgrid(xx,ys[ys<y0+400],indexing='ij'); Z=np.where(np.abs(X)<3.6,-.02,.0+ground_z(X,Y)+.03+.012*np.sin(Y*3.1+X*9))
        obj('Gravel',new_mesh('Gravel',np.stack([X,Y,Z],-1).reshape(-1,3),gridf(*X.shape),mats=[mat('Gravel',m_gravel)]),C)
    gx=np.concatenate([-np.geomspace(3.8,2600,46)[::-1],np.geomspace(3.8,2600,46)]);gy=np.concatenate([np.arange(-60,180,2.5),np.geomspace(180,2800,50)])+y0
    X,Y=np.meshgrid(gx,gy,indexing='ij');Z=ground_z(X,Y);Z=np.where(np.abs(X)<4.1,-.09,Z); obj('Fields',new_mesh('Fields',np.stack([X,Y,Z],-1).reshape(-1,3),gridf(len(gx),len(gy)),mats=[mat('Field',m_ground)]),C)
    # --- grass
    G=collection('Grass'); pt=[]; blade=mat('Grass',m_blade)
    for i in range(7):
        h=[.20,.30,.42,.55,.70,.36,.95][i]; V,F,U=grass_patch(i+50,[90,90,80,70,60,85,40][i],h,.42)
        me=new_mesh(f'grass{i}',V,F,U,[blade]); o=obj(f'grass{i}',me,G,(0,-500+y0,-5)); SK.append((wind_keys(o,V,h,i,.55,None),i*1.7+3,.85)); pt.append(me)
    far={1:230,2:150,3:200,4:170,5:130}[s]; L=[(-14 if s==3 else 2,45,9.,9.),(45,95,3.6,16.),(95,far,1.1,26.)]
    for a,b,den,wd in L:
        n=int((b-a)*wd*2*den*(.8 if s!=3 else 1)); 
        xx=4.05+wd*r.rand(n)**1.5; sg=np.where(r.rand(n)<.5,-1,1); yy=y0+a+(b-a)*r.rand(n)
        for x,y,q in zip(xx*sg,yy,r.rand(n,3)):
            i=min(6,int(q[0]*(2.2 if abs(x)<4.7 else 7))); k=(1 if a<45 else 1.35 if a<95 else 1.9)*(.75+.6*q[1]); obj('g',pt[i],G,(x,y,float(ground_z(x,y))-.02),(0,0,0),(k*(1 if q[2]<.5 else 1),k*(-1 if q[2]<.5 else 1),k*(.8+.5*q[2])))
    # --- trees
    T=collection('Trees'); tv={}
    for i,fn in enumerate(sorted(os.listdir(ROOT+'/assets/trees'))):
        me,V,mask,nm=load_tree(ROOT+'/assets/trees/'+fn,i); o=obj('src_'+nm,me,T,(0,y0-900,-60)); lean=.16 if 'oak' in nm else .20 if 'ash' in nm else .30 if 'aspen' in nm else .17 if 'pine' in nm else .28
        SK.append((wind_keys(o,V,1.,i+20,lean,mask,.012),i*2.3+11,1.)); tv[nm]=me
    big=[k for k in tv if 'bush' not in k]; bush=[k for k in tv if 'bush' in k]
    def tree(x,y,h,k): m=-1 if r.rand()<.5 else 1; obj('t',tv[k],T,(x,y,float(ground_z(x,y))-.05),(0,0,0),(h,h*m,h*(.9+.2*r.rand())))
    y=y0+{1:16,2:10,3:14,4:14,5:12}[s]
    while y<y0+520:                                          # left row, denser
        if r.rand()<.86: tree(-r.uniform(9.5,17),y,r.uniform(7.5,13.5),big[r.randint(len(big))])
        if r.rand()<.7: tree(-r.uniform(7.2,14),y+r.uniform(-5,5),r.uniform(1.5,3.4),bush[r.randint(2)])
        y+=r.uniform(8,19)
    y=y0+{1:34,2:26,3:46,4:42,5:58}[s]
    while y<y0+520:                                          # right side, sparser so the storm stays visible
        if r.rand()<.6: tree(r.uniform(15,34)+max(0,(y-y0)*.055),y,r.uniform(6,11.5),big[r.randint(len(big))])
        if r.rand()<.6: tree(r.uniform(8,24),y+r.uniform(-5,5),r.uniform(1.2,2.6),bush[r.randint(2)])
        y+=r.uniform(15,34)
    for i in range(260):                                     # distant hedgerows
        d=r.choice([430,560,760,980])+r.uniform(-22,22); a=math.radians(r.uniform(-34,64 if s==2 else 34)); tree(math.sin(a)*d,y0+math.cos(a)*d,r.uniform(7,15),big[r.randint(len(big))])
    # --- power line (right), fence (left)
    Pn=collection('Roadside'); wood=mat('Wood',m_wood); steel=mat('Galvanised',m_metal); wire=mat('Wire',flat((.012,.012,.013),.5))
    def tube(name,pts,rad,m,seg=6):
        cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';sp=cu.splines.new('POLY');sp.points.add(len(pts)-1);sp.points.foreach_set('co',np.c_[np.array(pts),np.ones(len(pts))].ravel());cu.bevel_depth=rad;cu.bevel_resolution=1;cu.materials.append(m);o=bpy.data.objects.new(name,cu);Pn.objects.link(o);return o
    def box(name,dim,loc,m,rot=(0,0,0),col=Pn):
        x,y,z=[q/2 for q in dim];V=[(a,b,c) for a in(-x,x) for b in(-y,y) for c in(-z,z)];F=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)];o=obj(name,new_mesh(name,V,F,mats=[m],smooth=False),col,loc,rot);return o
    px=7.4; tops=[]
    for i in range(-1,12):
        y=y0+9+i*42.; tl=math.radians(r.uniform(2,6)); g=float(ground_z(px,y)); top=np.array([px-math.sin(tl)*8.6,y,g+math.cos(tl)*8.6]); tube('pole',[(px,y,g-.3),tuple(top)],.13,wood); box('arm',(2.1,.11,.13),(top[0],y,top[2]-.45),wood,(0,-tl,0))
        for k in(-.95,-.35,.95): tube('ins',[(top[0]+k,y,top[2]-.4+k*math.sin(tl)),(top[0]+k,y,top[2]-.2+k*math.sin(tl))],.045,steel)
        tops.append(top)
    WIRES.clear()
    for a,b in zip(tops[:-1],tops[1:]):
        for k in(-.95,-.35,.95): u=np.linspace(0,1,15); pts=a+(b-a)*u[:,None]+np.array([k,0,-.2]); WIRES.append((tube('wire',pts,.011,wire),pts,u,r.rand()*9))
    y=y0-6
    while y<y0+170: 
        if abs(y)<1e9: box('post',(.10,.10,1.35),(-8.6,y,float(ground_z(-8.6,y))+.55),wood,(r.normal(0,.05),r.normal(-.05,.06),r.rand()))
        y+=3.4
    for h in(.35,.65,.95): 
        yy=np.arange(y0-6,y0+170,3.4); tube('fwire',np.stack([np.full_like(yy,-8.55),yy,ground_z(np.full_like(yy,-8.6),yy)+h],1),.005,wire)
    # curve warning sign that shakes
    SIGN.clear(); sy=y0+{1:44,2:30,3:33,4:30,5:200}[s]; sx=4.75
    e=bpy.data.objects.new('SignRoot',None);Pn.objects.link(e);e.location=(sx,sy,-.1);SIGN.append(e)
    p=box('signpost',(.06,.04,2.4),(0,0,1.2),steel);p.parent=e
    b=.40;V=[(-b,0,0),(0,0,-b),(b,0,0),(0,0,b)];pl=obj('sign',new_mesh('sign',[(x*1.05,-.03,z*1.05) for x,_,z in V]+[(x*.95,-.034,z*.95) for x,_,z in V],[(0,1,2,3),(4,5,6,7)],mats=[mat('SignBlack',flat((.01,.01,.01),.4)),mat('SignYellow',flat((.42,.25,.015),.35))],mi=[0,1],smooth=False),Pn,(0,0,2.25));pl.parent=e
    ar=new_mesh('arrow',[(-.05,-.04,-.22),(.05,-.04,-.22),(.05,-.04,.02),(.13,-.04,.02),(0,-.04,.20),(-.13,-.04,.02),(-.05,-.04,.02)],[(0,1,2,6),(5,6,2,3,4)],mats=[bpy.data.materials['SignBlack']],smooth=False);a=obj('arrow',ar,Pn,(0,0,2.25));a.parent=e
    # barn + silo in the middle distance
    bx,by={1:(-58,250),2:(150,150),3:(-46,215),4:(52,210),5:(-60,190)}[s]; by+=y0; bg=float(ground_z(bx,by)); red=mat('BarnRed',flat((.075,.020,.014),.7)); 
    V=[(-6,-9,0),(6,-9,0),(6,-9,5),(3.6,-9,8),(0,-9,9.4),(-3.6,-9,8),(-6,-9,5)];V+=[(x,9,z) for x,_,z in V];F=[tuple(range(7)),tuple(range(13,6,-1))]+[(i,(i+1)%7,(i+1)%7+7,i+7) for i in range(7)]
    obj('barn',new_mesh('barn',V,F,mats=[red,steel],mi=[0,0,0,0,1,1,1,1,0],smooth=False),Pn,(bx,by,bg-.1),(0,0,.5)); 
    q=tube('silo',[(bx+10,by+3,bg),(bx+10,by+3,bg+11),(bx+10,by+3,bg+12.2)],2.3,steel)
    debris(sc,s,y0,r)
WIRES=[];SIGN=[];DEB=[]
def crumpled_sheet(seed,w,l):
    n=61;m=40;u=np.linspace(-.5,.5,n)*w;v=np.linspace(-.5,.5,m)*l;U,V=np.meshgrid(u,v,indexing='ij');Z=.022*np.sign(np.sin(U*2*math.pi/.20))*np.abs(np.sin(U*2*math.pi/.20))**.6+.10*np.sin(V*1.5+U*.9+seed)+.045*np.sin(V*4.3+U*3.1)+.42*np.clip(U+V*.35-.62,0,1)**1.2
    P=np.stack([U,V,Z],-1).reshape(-1,3);i=np.arange((n-1)*m).reshape(n-1,m)[:,:-1].ravel();return new_mesh('roofsheet',P,np.stack([i,i+m,i+m+1,i+1],1),mats=[mat('RoofIron',m_metal)])
def debris(sc,s,y0,r):
    """DEB entries: (object, fn(t)->(loc,rot)); trajectories share the wind vector"""
    D=collection('Debris'); DEB.clear(); W=np.array([WIND[0],WIND[1]*(1 if s<4 else -.7)])
    lf=[]
    for i,(k,t) in enumerate((('oak',(.32,.30,.15)),('ash',(.28,.30,.14)))):
        z=.05;lf.append(new_mesh('leafcard'+k,[(-z,-z,0),(z,-z,.02),(z,z,-.01),(-z,z,.03)],np.array([[0,1,2,3]]),[(0,0),(1,0),(1,1),(0,1)],[mat('leaf_'+k,m_leaf(k+'_color.png',t),False)]))
    bs=os.listdir(ROOT+'/assets/trees'); twig=load_tree(ROOT+'/assets/trees/aspen_medium_606.json',0)[0]; twig2=load_tree(ROOT+'/assets/trees/oak_medium_101.json',0)[0]
    nl={1:50,2:70,3:190,4:190,5:210}[s]; v0=shots.car(shots.SHOTS[s][0])['speed']
    def fly(o,p,vel,sp,z0,am,wob):
        def f(t): return ((p[0]+vel[0]*t+wob*math.sin(t*5+z0),p[1]+vel[1]*t,max(.05,p[2]+vel[2]*t+am*math.sin(t*4.1+z0*2))),(sp[0]*t+z0,sp[1]*t+z0*2,sp[2]*t))
        DEB.append((o,f))
    for i in range(nl):
        o=obj('leaf',lf[i%2],D,sc=r.uniform(.6,1.7)); sp=r.uniform(11,21); T=r.uniform(0,2.2); a=r.uniform(3,34); xx=r.uniform(-7,7)
        p=np.array([xx-W[0]*sp*T,y0+(v0*T if s!=5 else 14)+a-W[1]*sp*T,r.uniform(.15,5.5)]); fly(o,p,(W[0]*sp,W[1]*sp,r.uniform(-.8,.8)),r.uniform(-14,14,3),r.rand()*6,.25,.3)
    H=[] # hero debris: (kind,time crossing,x at crossing,y ahead of car,z,speed,size)
    if s==3: H=[('tw',.7,-2,17,2.6,17,1.7),('tw',1.5,1,22,3.4,19,2.2),('pl',1.1,-1,26,4.2,20,1.9)]
    if s==4: H=[('tw',.42,1.0,17,1.4,19,2.0),('t2',.62,.3,9.5,1.9,21,2.3),('pl',.80,0,14,2.5,22,2.4),('tw',.98,-.15,3.1,1.62,20,1.25),('t2',1.25,1,15,1.0,20,2.6),('sh',1.55,2,24,3.4,21,1.3),('tw',1.62,0,11,2.6,23,1.5)]
    if s==5: H=[('tw',.25,0,16,1.5,20,2.1),('sh',.86,.2,11.5,1.95,15,2.35),('pl',1.1,1,19,3.4,22,2.4),('t2',1.30,0,9,1.0,21,2.0),('tw',1.50,.3,6,2.3,19,1.4),('pl',.5,0,24,4.6,23,2.5)]
    wd=mat('Wood',m_wood)
    for k,T,x,ya,z,sp,sz in H:
        me={'tw':twig,'t2':twig2,'sh':None,'pl':None}[k]
        if k=='sh': me=crumpled_sheet(s,1.05,1.75)
        if k=='pl': me=new_mesh('plank',[(a,b,c) for a in(-.5,.5) for b in(-.05,.05) for c in(-.012,.012)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],mats=[wd],smooth=False)
        o=obj('hero_'+k,me,D,sc=sz); cy=shots.car(shots.SHOTS[s][0]+T*30-.01)['y']+ya; vz=r.uniform(-1.2,.6); p=np.array([x-W[0]*sp*T,cy-W[1]*sp*T,z-vz*T]); w=r.uniform(3,7,3)*np.sign(r.randn(3)); 
        if k=='sh': w=np.array([5.2,3.1,2.2])
        fly(o,p,(W[0]*sp,W[1]*sp,vz),w,r.rand()*6,.15,.1)
    if s==5: final_branch(D,twig2)
    # circulation around the vortex: lofted wreckage on helical orbits
    dk=mat('FarDebris',flat((.018,.016,.014),.8)); sh=[]
    for i in range(6): q=np.random.RandomState(i); V=q.uniform(-.5,.5,(8,3))*np.array([1,.5,.25])+0; sh.append(new_mesh('chunk',[(a*.5*q.uniform(.5,1),b*.28*q.uniform(.4,1),c*.1*q.uniform(.4,1)) for a in(-1,1) for b in(-1,1) for c in(-1,1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],mats=[dk],smooth=False))
    f0=shots.SHOTS[s][0]; R0=95*shots.TORNADO[s]['r']
    for i in range(330):
        o=obj('orbit',sh[i%6],D,sc=r.uniform(1.,3.0)*(2.1 if r.rand()<.10 else 1)); rr=R0*r.uniform(1.0,2.7); z=5+r.gamma(1.7,48)*(1.2 if rr<1.6*R0 else .7); ph=r.rand()*6.283; w=r.uniform(52,76)/rr; vz=r.uniform(-3,9); sp=r.uniform(-4,4,3)
        def f(t,rr=rr,z=z,ph=ph,w=w,vz=vz,sp=sp,k=r.rand()*6): 
            P=shots.tornado(f0+t*30.)[0] if f0+t*30<shots.SHOTS[s][1] else shots.tornado(shots.SHOTS[s][1]-1)[0]
            a=ph+w*t; q=rr*(1+.06*math.sin(t*3+k)); return ((P[0]+q*math.cos(a),P[1]+q*math.sin(a),z+vz*t),(sp[0]*t,sp[1]*t,sp[2]*t))
        DEB.append((o,f))
def final_branch(D,me):
    """last half second: a torn limb comes straight at the windscreen; the footage cuts before it lands"""
    c=shots.car(299.9); end=np.array([c['x']-.30,c['y']+2.15,1.50]); vel=np.array([-5.5,-19.,-.9]); o=obj('hero_last',me,D,sc=2.3)
    DEB.append((o,lambda t:(tuple(end+vel*(t-1.6)),(1.1+4.2*(t-1.6),.5+2.6*(t-1.6),2.0+3.1*(t-1.6)))))
def key_animation(s):
    """bake debris trajectories to F-curves (motion blur + editable .blend)"""
    a,b=shots.SHOTS[s]; fr=list(range(a-1,b+1))
    for o,f in DEB:
        P=np.array([np.r_[f((x-a)/30.)] for x in fr]); ad=bpy.data.actions.new(o.name); o.animation_data_create().action=ad; o.rotation_mode='XYZ'
        for i in range(6):
            fc=ad.fcurve_ensure_for_datablock(o,'location' if i<3 else 'rotation_euler',index=i%3); fc.keyframe_points.add(len(fr)); fc.keyframe_points.foreach_set('co',np.c_[fr,P[:,i]].ravel()); fc.keyframe_points.foreach_set('interpolation',[1]*len(fr)); fc.update()
def update(f,s):
    """per-frame secondary motion: foliage, cables, sign"""
    drive_wind(f,s); t=f/30.; g={1:.6,2:.8,3:1,4:1.2,5:1.3}[s]
    for o,p,u,k in WIRES:
        q=np.array(p); b=4*u*(1-u); sw=g*(1.05+.45*math.sin(t*3.1+k)+.2*math.sin(t*7.7+k)); q[:,0]-=b*sw; q[:,2]-=b*(1.0-.25*sw); q[:,2]+=.06*np.sin(u*14+t*17+k)*b; o.data.splines[0].points.foreach_set('co',np.c_[q,np.ones(len(q))].ravel()); o.data.update_tag()
    for e in SIGN: e.rotation_euler=(.05*g*math.sin(t*37),-.13*g-.07*g*math.sin(t*29)-.03*math.sin(t*51),.12*g*math.sin(t*33+1))
