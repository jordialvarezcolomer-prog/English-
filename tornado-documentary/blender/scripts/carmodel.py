"""The hero vehicle: silver compact crossover. Body = implicit surface (side silhouette ∩ planform ∩ tumblehome) meshed with
marching cubes; panel gaps, glazing, lamps come from 1 mm/px projected maps painted here. Same body/hood/mirror used inside and outside."""
import bpy,os,math,numpy as np,cv2
import world,shots
from world import NT,mat,pbr,bump,new_mesh,obj,flat,ROOT
MAPS=ROOT+'/cache/car/'; os.makedirs(MAPS,exist_ok=True)
AX=(-1.34,1.34); WR=.345
SIL=[(-2.12,.27),(-2.23,.40),(-2.255,.60),(-2.225,.74),(-2.165,.80),(-2.150,.98),(-2.075,1.10),(-1.845,1.475),(-1.93,1.56),(-1.88,1.60),(-1.45,1.635),(-.7,1.66),(-.15,1.65),(.28,1.59),(1.00,1.085),(1.25,1.035),(1.75,.975),(2.08,.89),(2.24,.77),(2.315,.60),(2.30,.40),(2.2,.27)]
def spl(P,n=30):
    """closed centripetal catmull-rom"""
    P=np.array(P,float);o=[];N=len(P)
    for i in range(N):
        p0,p1,p2,p3=P[(i-1)%N],P[i],P[(i+1)%N],P[(i+2)%N];t=np.linspace(0,1,n,endpoint=False)[:,None]
        d=np.linalg.norm(p2-p1);m1=(p2-p0);m2=(p3-p1);m1*=min(1,d/(np.linalg.norm(m1)+1e-6));m2*=min(1,d/(np.linalg.norm(m2)+1e-6))
        o.append((2*t**3-3*t**2+1)*p1+(t**3-2*t**2+t)*m1+(-2*t**3+3*t**2)*p2+(t**3-t**2)*m2)
    return np.concatenate(o)
def smax(a,b,k): h=np.clip(.5+.5*(a-b)/k,0,1); return b*(1-h)+a*h+k*h*(1-h)
def halfwidth(z,y):
    zz=[.2,.30,.45,.62,.735,.765,.90,1.0,1.04,1.30,1.52,1.70]; ww=[.80,.865,.895,.910,.914,.903,.902,.888,.862,.772,.665,.55]
    w=np.interp(z,zz,ww); fl=.018*sum(np.exp(-((y-a)/.40)**2) for a in AX)*np.exp(-((z-.62)/.22)**2); return w+fl
def body_mesh(res=.0135):
    f=MAPS+'body.npz'
    if os.path.exists(f): d=np.load(f);return d['V'],d['F'],d['N']
    from skimage.measure import marching_cubes; from scipy.ndimage import gaussian_filter
    x=np.arange(-1.0,1.0+res,res);y=np.arange(-2.36,2.42,res);z=np.arange(.17,1.74,res)
    S=spl(SIL); sc=1000; w,h=len(y)*4,len(z)*4; im=np.zeros((h,w),np.uint8); q=np.stack([(S[:,0]-y[0])/res*4,(S[:,1]-z[0])/res*4],1).astype(np.int32); cv2.fillPoly(im,[q],255)
    sd=(cv2.distanceTransform(255-im,2,5)-cv2.distanceTransform(im,2,5))*res/4; sd=cv2.GaussianBlur(sd,(0,0),5)[::4,::4].T      # (y,z)
    pf=np.interp(y,[-2.30,-2.2,-2.0,-1.5,-.5,.6,1.5,2.0,2.2,2.34],[.62,.785,.870,.905,.915,.915,.905,.830,.715,.50])
    X,Y,Z=np.meshgrid(x,y,z,indexing='ij')
    A=np.broadcast_to(sd[None],X.shape); B=np.abs(X)-pf[None,:,None]; hw=halfwidth(z[None,:],y[:,None]); C=(np.abs(X)-hw[None])*.94
    D=smax(smax(B,C,.05),A,.075)
    for a in AX:                                      # wheel arches
        r=np.sqrt((Y-a)**2+(Z-WR)**2); cut=np.maximum(r-.405,.60-np.abs(X)); D=smax(D,-cut,.018)
    D=gaussian_filter(D.astype(np.float32),.8)
    V,F,N,_=marching_cubes(D,0.,spacing=(res,)*3); V+=np.array([x[0],y[0],z[0]]); g=np.gradient(gaussian_filter(D,1.),res)
    from scipy.ndimage import map_coordinates; c=((V-[x[0],y[0],z[0]])/res).T; N=np.stack([map_coordinates(q,c,order=1) for q in g],1);N/=np.linalg.norm(N,axis=1)[:,None]+1e-9
    np.savez(f,V=V.astype('f'),F=F.astype('i'),N=N.astype('f')); return V,F,N
S=500  # px per metre
def paint_maps():
    """RGBA-ish masks. side: (y -2.4..2.4, z 0..1.8)  rear: (x -1..1, z 0..1.8).  B=glass G=black trim R=lamp ; second map: seam height, white lamp"""
    if os.path.exists(MAPS+'rear2.png'): return
    AA=4
    def cv(w): return np.zeros((int(1.8*S*2),int(w*S*2),3),np.uint8)
    def P(pts,x0): return np.array([[(a-x0)*S*2*16,(1.8-b)*S*2*16] for a,b in pts]).astype(np.int32)
    def poly(im,pts,c,x0,sm=True): cv2.fillPoly(im,[P(spl(pts,16) if sm else pts,x0)],c,cv2.LINE_AA,4)
    def line(im,pts,c,w,x0,closed=False): cv2.polylines(im,[P(pts,x0)],closed,c,max(1,int(w*S*2)),cv2.LINE_AA,4)
    s=cv(4.8);h=cv(4.8);x0=-2.4; G=(255,0,0);T=(0,255,0);R=(0,0,255)
    dlo=[(-1.86,1.13),(-1.72,1.40),(-1.52,1.495),(-.9,1.535),(-.1,1.535),(.20,1.485),(.78,1.10),(.72,1.055),(-1.80,1.055)]
    def grow(p,k): c=np.mean(p,0); return [((a-c[0])*(1+k*.45)+c[0],(b-c[1])*(1+k*1.6)+c[1]) for a,b in p]
    poly(s,grow(dlo,.045),T,x0);poly(s,dlo,G,x0)
    for a,b,w in((-.42,-.46,.085),(-1.33,-1.21,.05)): line(s,[(a,1.03),(b,1.57)],T,w,x0)
    # cladding: sill + arches
    poly(s,[(-2.3,.0),(-2.3,.36),(-1.9,.385),(1.9,.385),(2.35,.36),(2.35,0)],T,x0,False)
    for a in AX: cv2.circle(s,tuple(P([(a,WR)],x0)[0]),int(.462*S*2*16),T,-1,cv2.LINE_AA,4)
    # tail lamp wrap, front lamp
    poly(s,[(-2.3,.83),(-2.3,1.03),(-2.02,1.045),(-1.90,.99),(-2.02,.86)],R,x0,False); poly(s,[(2.4,.74),(2.4,.86),(1.88,.90),(1.75,.865),(1.95,.76)],(255,255,255),x0,False)
    # panel gaps
    for q in([(.70,1.05),(.80,.90),(.80,.62),(.72,.40)],[(-.44,1.05),(-.43,.80),(-.44,.40)],[(-1.28,1.05),(-1.18,.92),(-1.02,.80),(-.90,.66),(-.84,.52),(-.82,.40)],[(.80,.40),(-.82,.40)],[(-2.2,.80),(-1.95,.79),(-1.80,.72)],[(.95,1.06),(1.3,.99),(1.9,.915)],[(1.80,.86),(1.78,.70)]): line(h,q,(255,255,255),.0055,x0)
    cv2.rectangle(h,tuple(P([(-1.72,.98)],x0)[0]//16),tuple(P([(-1.55,.83)],x0)[0]//16),(255,255,255),4)
    r=cv(2.);k=cv(2.);x1=-1.
    gl=[(-.66,1.10),(-.575,1.36),(-.50,1.455),(.50,1.455),(.575,1.36),(.66,1.10),(.60,1.075),(-.60,1.075)]
    poly(r,grow(gl,.04),T,x1);poly(r,gl,G,x1)
    poly(r,[(-1,0),(-1,.50),(-.62,.52),(-.55,.44),(.55,.44),(.62,.52),(1,.50),(1,0)],T,x1,False)
    for q in(-1,1):
        poly(r,[(q*1.0,.83),(q*1.0,1.03),(q*.62,1.02),(q*.42,.985),(q*.46,.905),(q*.70,.875)],R,x1,False)
        poly(k,[(q*.62,.915),(q*.52,.918),(q*.52,.945),(q*.62,.950)],(0,0,255),x1,False)      # reverse lamp (clear)
        poly(r,[(q*.86,.56),(q*.62,.56),(q*.62,.585),(q*.86,.585)],R,x1,False)
    line(k,[(-.70,1.06),(-.74,.86),(-.70,.735),(.70,.735),(.74,.86),(.70,1.06)],(0,255,0),.0055,x1); line(k,[(-.95,.80),(-.72,.80)],(0,255,0),.0055,x1);line(k,[(.95,.80),(.72,.80)],(0,255,0),.0055,x1)
    poly(r,[(-.30,.795),(.30,.795),(.30,.94),(-.30,.94)],T,x1,False)
    f=lambda i:cv2.resize(i,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
    for n,i in(('side1',s),('side2',h),('rear1',r),('rear2',k)): cv2.imwrite(MAPS+n+'.png',f(i))
def m_body(q):
    paint_maps(); P=q.n('ShaderNodeTexCoord').outputs['Object']; s=q.n('ShaderNodeSeparateXYZ',{0:P}); x,y,z=s.outputs[:3]; N=q.n('ShaderNodeSeparateXYZ',{0:q.n('ShaderNodeTexCoord').outputs['Normal']})
    v=q.m('DIVIDE',z,1.8); us=q.m('DIVIDE',q.m('ADD',y,2.4),4.8); ur=q.m('DIVIDE',q.m('ADD',x,1.),2.)
    T=lambda n,u:q.n('ShaderNodeSeparateColor',{0:q.img(MAPS+n+'.png',q.n('ShaderNodeCombineXYZ',{0:u,1:v}).outputs[0],True).outputs[0]}).outputs
    a,b,c,d=T('side1',us),T('side2',us),T('rear1',ur),T('rear2',ur)
    rear=q.m('GREATER_THAN',q.m('MULTIPLY',N.outputs[1],-1.),q.m('MULTIPLY',q.m('ABSOLUTE',N.outputs[0]),.95)); rear=q.m('MULTIPLY',rear,q.m('LESS_THAN',y,-1.6))
    top=q.m('GREATER_THAN',N.outputs[2],.80); nt=q.m('SUBTRACT',1.,top); fr=q.m('MULTIPLY',q.m('LESS_THAN',y,2.6),nt)
    L=lambda i:q.m('ADD',q.m('MULTIPLY',rear,c[i]),q.m('MULTIPLY',q.m('MULTIPLY',q.m('SUBTRACT',1.,rear),fr),a[i]))
    lamp,trim,glass=L(0),L(1),L(2); white=q.m('MULTIPLY',q.m('MULTIPLY',lamp,glass),1.); glass=q.m('MULTIPLY',glass,q.m('SUBTRACT',1.,lamp))
    # windscreen region (front, sloped)
    ws=q.m('MULTIPLY',q.m('MULTIPLY',q.m('GREATER_THAN',y,.26),q.m('LESS_THAN',y,.99)),q.m('MULTIPLY',q.m('GREATER_THAN',N.outputs[1],.35),q.m('LESS_THAN',q.m('ABSOLUTE',x),.72))); glass=q.m('MAXIMUM',glass,ws)
    seam=q.m('ADD',q.m('MULTIPLY',rear,d[1]),q.m('MULTIPLY',q.m('MULTIPLY',q.m('SUBTRACT',1.,rear),nt),b[0])); rev=q.m('MULTIPLY',rear,d[0])
    grime=q.ramp(q.m('ADD',z,q.m('MULTIPLY',q.noise(P,3,5,.7),.35)),(.45,1.),(.95,0.)); fl=q.noise(P,900,1,.5)
    paint=q.mix(q.m('MULTIPLY',grime,.45),q.mix(fl,(.235,.243,.250,1),(.30,.308,.315,1)),(.075,.066,.054,1)); beads=q.n('ShaderNodeTexVoronoi',{'Vector':P,'Scale':120}).outputs[0]
    bd=q.m('MULTIPLY',q.ramp(beads,(.0,1.),(.36,0.)),q.m('GREATER_THAN',q.noise(P,24,2),.50))
    nrm=bump(q,q.m('SUBTRACT',q.m('MULTIPLY',bd,.35),q.m('MULTIPLY',seam,1.)),.55,.004)
    pa=q.n('ShaderNodeBsdfPrincipled',{'Base Color':paint,'Metallic':.72,'Roughness':q.m('ADD',.30,q.m('MULTIPLY',grime,.22)),'Coat Weight':.9,'Coat Roughness':.05,'Normal':nrm}).outputs[0]
    X=lambda f,A,B:q.n('ShaderNodeMixShader',{0:f,1:A,2:B}).outputs[0]
    sh=X(q.m('MULTIPLY',seam,.92),pa,pbr(q,(.004,.004,.004),.6)); sh=X(trim,sh,pbr(q,(.013,.013,.014),.38,Normal=nrm)); sh=X(glass,sh,pbr(q,(.006,.008,.009),.045,Specular_IOR_Level=.75,Normal=bump(q,bd,.25,.003)))
    rib=q.n('ShaderNodeTexWave',{'Vector':P,'Scale':22,'Distortion':0.},bands_direction='Z').outputs[1]
    br=q.n('ShaderNodeValue',name='Brake').outputs[0]; core=q.m('MULTIPLY',q.m('GREATER_THAN',z,.925),q.m('LESS_THAN',z,.975))
    em=q.m('MULTIPLY',q.m('ADD',.12,q.m('MULTIPLY',core,q.m('ADD',.5,rib))),br)
    lm=q.n('ShaderNodeBsdfPrincipled',{'Base Color':(.12,.004,.004,1),'Roughness':.08,'Coat Weight':1.,'Emission Color':(1.,.035,.012,1),'Emission Strength':em}).outputs[0]; sh=X(q.m('MULTIPLY',lamp,q.m('SUBTRACT',1.,white)),sh,lm)
    sh=X(q.m('MAXIMUM',white,rev),sh,pbr(q,(.35,.36,.37),.08)); return sh
def body(col,parent,cut=None,ghost=False):
    V,F,N=body_mesh()
    if cut is not None: k=cut(V[F].mean(1),N[F].mean(1)); F=F[k]; u,i=np.unique(F,return_inverse=True); V=V[u];N=N[u];F=i.reshape(-1,3)
    me=new_mesh('CarBody',V,F[:,::-1] if np.einsum('ij,ij->i',np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),N[F[:,0]]).mean()<0 else F,mats=[mat('CarPaint',m_body)])
    me.normals_split_custom_set_from_vertices(N.tolist()); o=obj('CarBody',me,col); o.parent=parent; return o
def lathe(prof,n=64,close=True):
    p=np.array(prof);a=np.linspace(0,2*math.pi,n,endpoint=False);V=np.stack([np.repeat(p[None,:,0],n,0),p[None,:,1]*np.cos(a)[:,None],p[None,:,1]*np.sin(a)[:,None]],-1).reshape(-1,3);m=len(p)
    F=[(i*m+j,i*m+(j+1)%m,((i+1)%n)*m+(j+1)%m,((i+1)%n)*m+j) for i in range(n) for j in range(m if close else m-1)];return V,np.array(F)
def rbox(name,dim,loc,m,col,parent,rot=(0,0,0),bev=.02,seg=3):
    x,y,z=[q/2 for q in dim];V=[(a,b,c) for a in(-x,x) for b in(-y,y) for c in(-z,z)];F=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)];o=obj(name,new_mesh(name,V,F,mats=[m]),col,loc,rot);o.parent=parent
    b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=seg;b.harden_normals=False;return o
def ell(name,rad,loc,m,col,parent,rot=(0,0,0),pw=2.6,n=48):
    """superellipsoid"""
    a=np.linspace(-math.pi/2,math.pi/2,n//2);b=np.linspace(-math.pi,math.pi,n,endpoint=False);A,B=np.meshgrid(a,b,indexing='ij');f=lambda v:np.sign(v)*np.abs(v)**(2/pw)
    V=np.stack([rad[0]*f(np.cos(A))*f(np.cos(B)),rad[1]*f(np.cos(A))*f(np.sin(B)),rad[2]*f(np.sin(A))],-1).reshape(-1,3);w=len(b);F=[(i*w+j,i*w+(j+1)%w,(i+1)*w+(j+1)%w,(i+1)*w+j) for i in range(len(a)-1) for j in range(w)]
    o=obj(name,new_mesh(name,V,np.array(F),mats=[m]),col,loc,rot);o.parent=parent;return o
def mirror(col,parent,side):
    paint=mat('CarPaintPlain',lambda q:q.n('ShaderNodeBsdfPrincipled',{'Base Color':(.25,.258,.265,1),'Metallic':.7,'Roughness':.3,'Coat Weight':.9,'Coat Roughness':.05,'Normal':bump(q,q.ramp(q.n('ShaderNodeTexVoronoi',{'Vector':q.n('ShaderNodeTexCoord').outputs['Object'],'Scale':110}).outputs[0],(0.,1.),(.4,0.)),.35,.004)}).outputs[0]); blk=mat('TrimBlack',flat((.012,.012,.013),.42)); gl=mat('MirrorGlass',lambda q:q.n('ShaderNodeBsdfPrincipled',{'Base Color':(.40,.43,.44,1),'Metallic':1.,'Roughness':.03,'Normal':bump(q,q.ramp(q.n('ShaderNodeTexVoronoi',{'Vector':q.n('ShaderNodeTexCoord').outputs['Object'],'Scale':150,'Randomness':1.}).outputs[0],(0.,1.),(.26,0.)),.10,.004)}).outputs[0])
    e=bpy.data.objects.new('MirrorRoot',None);col.objects.link(e);e.parent=parent;e.location=(side*1.005,.70,1.075)
    ell('mirrorshell',(.122,.075,.082),(0,.018,0),paint,col,e,pw=3.0);ell('mirrorlow',(.118,.070,.03),(0,.015,-.062),blk,col,e,pw=3.);rbox('mirrorarm',(.12,.05,.04),(-side*.115,.03,-.055),blk,col,e,(0,side*.25,0),.015)
    # bezel + flat glass share one tilt (14 deg inboard, 3 up): from the front seats it reflects the road behind
    h=bpy.data.objects.new('MirrorHead',None);col.objects.link(h);h.parent=e;h.location=(0,-.058,.002);h.rotation_euler=(math.radians(-3),0,math.radians(-side*14))
    ell('mirrorbezel',(.112,.030,.074),(0,0,0),blk,col,h,pw=3.4)
    th=np.linspace(0,2*np.pi,96,endpoint=False);c,sn=np.cos(th),np.sin(th);X=.101*np.sign(c)*np.abs(c)**(2/3.4);Z=.064*np.sign(sn)*np.abs(sn)**(2/3.4)
    o=obj('mirrorglass',new_mesh('mirrorglass',np.stack([X,0*X-.0315,Z],1),[tuple(range(96))],mats=[gl],smooth=False),col);o.parent=h;return e
def wheel(col,parent,x,y,r):
    e=bpy.data.objects.new('Wheel',None);col.objects.link(e);e.parent=parent;e.location=(x,y,WR);sg=1 if x>0 else -1
    W=.108;pr=[(-W*.72,.222),(-W*.98,.262),(-W,.300),(-W*.84,.334),(-W*.55,.345),(W*.55,.345),(W*.84,.334),(W,.300),(W*.98,.262),(W*.72,.222)]
    def tm(q): P=q.n('ShaderNodeTexCoord').outputs['Object'];s=q.n('ShaderNodeSeparateXYZ',{0:P});ang=q.m('MULTIPLY',q.m('ARCTAN2',s.outputs[1],s.outputs[2]),34.);tr=q.m('SINE',q.m('ADD',ang,q.m('MULTIPLY',s.outputs[0],60.)));return pbr(q,(.014,.0135,.013),.34,Normal=bump(q,tr,.5,.006))
    V,F=lathe(pr,96);o=obj('Tyre',new_mesh('Tyre',V,F,mats=[mat('Rubber',tm)]),col);o.parent=e
    al=mat('Alloy',flat((.20,.205,.21),.3,Metallic=.9));dk=mat('WheelDark',flat((.006,.006,.006),.7))
    V,F=lathe([(sg*.085,.228),(sg*.098,.236),(sg*.100,.222),(sg*.080,.212),(-sg*.09,.205),(-sg*.09,.225)],80);o=obj('Rim',new_mesh('Rim',V,F,mats=[al]),col);o.parent=e
    V,F=lathe([(sg*.02,.0),(sg*.02,.214)],48,False);o=obj('Disc',new_mesh('Disc',V,F,mats=[dk]),col);o.parent=e
    for i in range(5):
        for d in(-.13,.13): a=i*2*math.pi/5+d;b=rbox('spoke',(.022,.034,.185),(sg*.082,math.sin(a)*.125,math.cos(a)*.125),al,col,e,(-a+d*.9,0,0),.007,2)
    ell('hub',(.02,.045,.045),(sg*.085,0,0),al,col,e);return e
WHEELS=[]
def place_exterior(sc,s):
    col=world.collection('Car');root=bpy.data.objects.new('CarRoot',None);col.objects.link(root);bd=bpy.data.objects.new('CarBodyRoot',None);col.objects.link(bd);bd.parent=root
    b=body(col,bd); blk=mat('TrimBlack',flat((.012,.012,.013),.42)); blk2=mat('Under',flat((.004,.004,.004),.8)); paint=None
    for sd in(-1,1): mirror(col,bd,sd); 
    alu=mat('RailAlu',flat((.10,.10,.105),.35,Metallic=.8))
    for sd in(-1,1):
        rbox('rail',(.035,1.55,.045),(sd*.585,-.80,1.632),alu,col,bd,(math.radians(.6),0,0),.015)
        for y in(-.10,-.80): rbox('handle',(.03,.19,.028),(sd*.907,y-.16,.925),mat('CarPaintPlain',None),col,bd,(0,0,0),.012)
    rbox('floor',(1.5,4.0,.25),(0,0,.33),blk2,col,bd,bev=.05); rbox('well',(1.62,.9,.6),(0,-1.34,.62),blk2,col,bd,bev=.05);rbox('well',(1.62,.9,.5),(0,1.34,.60),blk2,col,bd,bev=.05)
    pl=mat('Plate',lambda q:pbr(q,q.mix(q.m('MULTIPLY',q.m('GREATER_THAN',q.noise(q.n('ShaderNodeMapping',{0:q.n('ShaderNodeTexCoord').outputs['Object'],3:(1.,1.,.25)}).outputs[0],38,1),.56),.85),(.33,.34,.33,1),(.02,.03,.08,1)),.35)); rbox('plate',(.31,.012,.155),(0,-2.172,.868),pl,col,bd,(math.radians(-4),0,0),.006)
    rbox('hatchgrip',(.62,.03,.022),(0,-2.170,.962),mat('CarPaintPlain',None),col,bd,bev=.008)
    # rear wiper, high stop lamp, exhaust, antenna
    rbox('rwiper',(.36,.012,.016),(-.14,-2.125,1.115),blk,col,bd,(0,math.radians(7),0),.004); st=mat('StopLamp',lambda q:q.n('ShaderNodeEmission',{0:(1,.03,.01,1),1:.35}).outputs[0]); rbox('chmsl',(.30,.02,.014),(0,-1.935,1.548),st,col,bd,bev=.004)
    V,F=lathe([(0,.028),(0,.034),(.14,.034),(.14,.028)],24);o=obj('exhaust',new_mesh('exhaust',V,F,mats=[alu]),col,(.52,-2.16,.285),(0,0,-math.pi/2));o.parent=bd
    ell('fin',(.018,.075,.035),(0,-1.52,1.655),blk,col,bd,pw=2.)
    # headlight glow on the road ahead + visible lamps
    for sd in(-1,1): 
        l=bpy.data.lights.new('LowBeam','SPOT');l.energy=95;l.spot_size=math.radians(74);l.spot_blend=.9;l.color=(1,.90,.76);l.shadow_soft_size=.05;o=bpy.data.objects.new('LowBeam',l);col.objects.link(o);o.parent=bd;o.location=(sd*.62,2.36,.76);o.rotation_euler=(math.radians(83),0,0)
    WHEELS.clear()
    for y in AX:
        for x in(-.79,.79): WHEELS.append(wheel(col,root,x,y,WR))
    bpy.data.materials['CarPaint'].node_tree.nodes['Brake'].outputs[0].default_value=.55
    a,e=shots.SHOTS[s]
    for f in range(a-1,e+1):
        ff=min(max(f,a),e-1);c=shots.car(ff);y=c['y']+(f-ff)*c['speed']/30;t=(f-a)/30
        root.location=(c['x'],y,0);root.rotation_euler=(0,0,math.radians(c['yaw']));bd.rotation_euler=(math.radians(.35*shots._n(t,8.8)),math.radians(-c['roll']-.8),0);bd.location=(0,0,.012*shots._n(t*1.4,9.1))
        root.keyframe_insert('location',frame=f);root.keyframe_insert('rotation_euler',frame=f);bd.keyframe_insert('rotation_euler',frame=f);bd.keyframe_insert('location',frame=f)
    for w in WHEELS:
        w.rotation_mode='XYZ'
        for f in(a-1,e): w.rotation_euler=(-(f-a)/30*22/WR,0,0);w.keyframe_insert('rotation_euler',frame=f)
        for fc in w.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
            for k in fc.keyframe_points: k.interpolation='LINEAR'

# ------------------------------------------------------------------ interior
def m_plastic(c,r,sc=420,st=.35):
    def f(q): P=q.n('ShaderNodeTexCoord').outputs['Object']; v=q.n('ShaderNodeTexVoronoi',{'Vector':P,'Scale':sc}).outputs[0]; d=q.noise(P,5,5,.7); return pbr(q,q.mix(q.m('MULTIPLY',d,.35),(*c,1),(.05,.046,.040,1)),q.m('ADD',r,q.m('MULTIPLY',d,.16)),Normal=bump(q,v,st,.0012),Specular_IOR_Level=.35)
    return f
def m_fabric(q): P=q.n('ShaderNodeTexCoord').outputs['Object'];n=q.noise(P,700,2,.8);return pbr(q,q.mix(n,(.045,.045,.043,1),(.085,.083,.079,1)),.95,Normal=bump(q,n,.5,.001))
def loft(name,prof,xs,shape,m,col,parent,close=False):
    """extrude (y,z) profile along x; shape(x,y,z)->(y,z) adds crown/curvature"""
    p=np.array(prof,float);V=[];n=len(p)
    for x in xs:
        y,z=shape(x,p[:,0],p[:,1]);V.append(np.stack([np.full(n,x),y,z],1))
    V=np.concatenate(V);F=[(i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1) for i in range(len(xs)-1) for j in range(n-1)];o=obj(name,new_mesh(name,V,np.array(F),mats=[m]),col);o.parent=parent;return o
def sweep(name,path,w,d,m,col,parent,ref=(0,1,0),n=20,pw=3.):
    """superelliptic section swept along a 3D path"""
    P=np.array(path,float);T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];a=np.linspace(0,2*math.pi,n,endpoint=False);f=lambda v:np.sign(v)*np.abs(v)**(2/pw);V=[]
    for p,t in zip(P,T): u=np.cross(t,ref);u/=np.linalg.norm(u);v=np.cross(u,t);V.append(p+np.outer(f(np.cos(a))*w,u)+np.outer(f(np.sin(a))*d,v))
    V=np.concatenate(V);F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(P)-1) for j in range(n)];o=obj(name,new_mesh(name,V,np.array(F),mats=[m]),col);o.parent=parent;return o
def ws_y(x,z): return .30+(1.585-z)*1.40-.16*(abs(x)/.72)**2.2          # windscreen surface, y as function of x,z
def screen_maps():
    if os.path.exists(MAPS+'cluster.png'): return
    im=np.zeros((300,800,3),np.uint8)
    for cx,vmax,val in((180,8,.30),(620,12,.42)):
        cv2.ellipse(im,(cx,165),(125,125),0,150,390,(70,72,74),3,cv2.LINE_AA)
        for k in range(vmax*2+1):
            a=math.radians(150+240*k/(vmax*2));L=18 if k%2==0 else 9;c,s=math.cos(a),math.sin(a);cv2.line(im,(int(cx+118*c),int(165+118*s)),(int(cx+(118-L)*c),int(165+(118-L)*s)),(150,152,150),3 if k%2==0 else 1,cv2.LINE_AA)
            if k%4==0: cv2.putText(im,str(k//2*(20 if vmax==12 else 1)),(int(cx+82*c-14),int(165+82*s+7)),0,.55,(170,172,170),1,cv2.LINE_AA)
        a=math.radians(150+240*val);cv2.line(im,(cx,165),(int(cx+100*math.cos(a)),int(165+100*math.sin(a))),(40,60,230),5,cv2.LINE_AA)
    cv2.putText(im,'3 C',(372,150),0,.8,(150,150,145),2,cv2.LINE_AA);cv2.putText(im,'48 213 mi',(345,190),0,.55,(110,110,105),1,cv2.LINE_AA);cv2.circle(im,(400,235),9,(20,120,220),-1,cv2.LINE_AA);cv2.imwrite(MAPS+'cluster.png',im)
    im=np.full((400,700,3),(16,14,12),np.uint8);cv2.rectangle(im,(0,0),(700,46),(26,24,22),-1);cv2.putText(im,'4:52',(600,32),0,.8,(150,150,150),2,cv2.LINE_AA)
    r=np.random.RandomState(2)
    for i in range(9): p=np.cumsum(r.normal(0,60,(6,2)),0)+[350,220];cv2.polylines(im,[p.astype(np.int32)],False,(52,50,46),4,cv2.LINE_AA)
    cv2.polylines(im,[np.array([[330,400],[338,300],[352,200],[350,46]])],False,(150,95,40),9,cv2.LINE_AA);cv2.circle(im,(340,280),11,(210,190,170),-1,cv2.LINE_AA);cv2.rectangle(im,(0,360),(700,400),(26,24,22),-1);cv2.imwrite(MAPS+'nav.png',im)
def emi_img(n,st): return lambda q:q.n('ShaderNodeBsdfPrincipled',{'Base Color':(.006,.006,.007,1),'Roughness':.12,'Emission Color':q.img(MAPS+n,q.n('ShaderNodeUVMap').outputs[0]).outputs[0],'Emission Strength':st}).outputs[0]
def quad(name,w,h,loc,rot,m,col,parent): o=obj(name,new_mesh(name,[(-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2)],np.array([[0,1,2,3]]),[(0,0),(1,0),(1,1),(0,1)],[m]),col,loc,rot);o.parent=parent;return o
def bonnet(col,R):
    """clean bonnet + cowl resampled from the exterior body surface, so inside and outside match"""
    from scipy.interpolate import griddata
    V,F,N=body_mesh(); k=(N[:,2]>.10)&(V[:,1]>.95)&(V[:,2]>.6)&(np.abs(V[:,0])<.90); P=V[k]
    xs=np.linspace(-.80,.80,65);T=np.linspace(0,1,50);X=np.repeat(xs[:,None],50,1);y0=np.maximum(ws_y(0,1.0)-.13*(np.abs(xs)/.72)**2.2+.055,1.0);Y=y0[:,None]+(2.27-y0[:,None])*T[None]
    Z=griddata(P[:,:2],P[:,2],(X,Y),'linear');Zn=griddata(P[:,:2],P[:,2],(X,Y),'nearest');Z=np.where(np.isnan(Z),Zn,Z);Z=cv2.GaussianBlur(np.minimum(Z,1.047-.05*np.abs(X)**2),(0,0),1.2)
    crease=.010*np.exp(-((np.abs(X)-.46+.05*T[None])/.035)**2);Z=Z+crease
    m=mat('Bonnet',lambda q:q.n('ShaderNodeBsdfPrincipled',{'Base Color':(.085,.088,.092,1),'Metallic':.55,'Roughness':.40,'Specular IOR Level':.3,'Normal':bump(q,q.ramp(q.n('ShaderNodeTexVoronoi',{'Vector':q.n('ShaderNodeTexCoord').outputs['Object'],'Scale':85}).outputs[0],(0.,1.),(.4,0.)),.6,.004)}).outputs[0])
    n=50;i=np.arange(64*n).reshape(64,n)[:,:-1].ravel();o=obj('Bonnet',new_mesh('Bonnet',np.stack([X,Y,Z],-1).reshape(-1,3),np.stack([i,i+n,i+n+1,i+1],1),mats=[m]),col);o.parent=R
    V=[]
    for x,y,z in zip(xs,y0,Z[:,0]): yy=float(ws_y(x,.99)); V+=[(x*1.03,yy-.05,.90),(x*1.03,yy-.01,.978),(x*1.03,y-.004,z-.028),(x*1.03,y+.006,z-.012),(x*1.03,y+.02,z-.05)]
    o=obj('Cowl',new_mesh('Cowl',V,np.array([(i*5+j,(i+1)*5+j,(i+1)*5+j+1,i*5+j+1) for i in range(64) for j in range(4)]),mats=[mat('CowlBlack',flat((.006,.006,.006),.65,Specular_IOR_Level=.1))]),col);o.parent=R
def interior(sc,s):
    """cabin in car space (root at origin)"""
    screen_maps();col=world.collection('Interior');R=bpy.data.objects.new('Cabin',None);col.objects.link(R)
    dash=mat('DashSoft',m_plastic((.052,.050,.048),.50));hard=mat('DashHard',m_plastic((.034,.034,.034),.42,600,.2));fab=mat('Headliner',m_fabric);lea=mat('Leather',m_plastic((.022,.0215,.021),.36,260,.55));pia=mat('Piano',flat((.004,.004,.0045),.10));sat=mat('Satin',flat((.11,.112,.115),.30,Metallic=.85));seal=mat('Seal',flat((.006,.006,.006),.55));frit=mat('Frit',flat((.0025,.0025,.0025),.7,Specular_IOR_Level=.08))
    def dsh(x,y,z): c=np.clip((abs(x)/.74),0,1); k=np.clip((y-.40)/.6,0,1); return y-.05*c**2*k-.10*(1-k)*0, z-.028*c**3-.012*np.cos(x*6)*0
    pr=[(.44,.55),(.425,.70),(.415,.78),(.425,.835),(.455,.875),(.51,.905),(.60,.925),(.72,.934),(.85,.935),(.98,.930),(1.10,.92)]
    loft('dash',spl(pr+[(1.1,.5)],10)[:-20][::1],np.linspace(-.74,.74,61),dsh,dash,col,R)
    # moulding line + passenger trim strip + vents
    rbox('strip',(.74,.014,.020),(.33,.421,.815),sat,col,R,bev=.005)
    for x in(.06,.62): 
        rbox('vent',(.19,.03,.062),(x,.425,.868),pia,col,R,(math.radians(-28),0,0),.012)
        for k in range(4): rbox('slat',(.17,.02,.004),(x,.408+.006*k,.845+.0135*k),hard,col,R,(math.radians(-12),0,0),.0015)
    # defroster grille
    for i in range(34): rbox('defrost',(.026,.012,.004),(-.58+i*.035,.985-.05*((-.58+i*.035)/.74)**2,.9335),seal,col,R,bev=.002)
    # binnacle
    V=[];n=34
    for j,(dy,k,dz) in enumerate([(.0,1.0,0),(.02,1.03,.006),(.10,1.05,.002),(.20,1.0,-.02),(.30,.9,-.05)]):
        for a in np.linspace(0,math.pi,n): V.append((-.37+.205*k*math.copysign(abs(math.cos(a))**.7,math.cos(a)),.50+dy,.905+dz+.118*k*math.sin(a)**.75))
    F=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(4) for i in range(n-1)];o=obj('binnacle',new_mesh('binnacle',V,np.array(F),mats=[dash]),col);o.parent=R;sm=o.modifiers.new('s','SOLIDIFY');sm.thickness=.008;sm.offset=-1
    quad('cluster',.36,.135,(-.37,.605,.945),(math.radians(-14),0,0),mat('Cluster',emi_img('cluster.png',.55)),col,R)
    rbox('navcase',(.262,.018,.158),(.06,.468,.985),pia,col,R,(math.radians(-8),0,math.radians(-5)),.008);quad('nav',.245,.140,(.0592,.4575,.985),(math.radians(-8),0,math.radians(-5)),mat('Nav',emi_img('nav.png',.42)),col,R)
    # steering wheel
    W=bpy.data.objects.new('SteeringWheel',None);col.objects.link(W);W.parent=R;W.location=(-.37,.375,.955);W.rotation_euler=(math.radians(-24),0,0)
    a=np.linspace(0,2*math.pi,97);r0=.186;sweep('rim',[(r0*math.cos(q),0,r0*.985*math.sin(q)) for q in a],.0155,.0175,lea,col,W,n=24,pw=2.2)
    ell('hub',(.082,.030,.066),(0,.022,-.008),lea,col,W,pw=3.2);ell('badge',(.017,.004,.017),(0,-.0095,0),sat,col,W,pw=2.)
    for sx in(-1,1):
        sweep('spoke',[(sx*.06,.018,.004),(sx*.11,.010,.010),(sx*.150,.002,.014),(sx*.180,0,.014)],.024,.009,lea,col,W,ref=(0,1,0));rbox('buttons',(.050,.008,.030),(sx*.112,-.001,.010),pia,col,W,(0,0,sx*.08),.004)
        for k in(-1,1): rbox('btn',(.018,.006,.008),(sx*(.112+k*.012),-.006,.010),hard,col,W,bev=.002)
    sweep('spoke',[(0,.018,-.05),(0,.012,-.11),(0,.002,-.178)],.020,.008,sat,col,W,ref=(0,1,0))
    for sx in(-1,1): sweep('stalk',[(-.37+sx*.05,.45,.955),(-.37+sx*.13,.44,.965),(-.37+sx*.205,.425,.975)],.0085,.0085,hard,col,R,ref=(0,0,1),pw=2.)
    # pillars, header, headliner, visors
    for sx in(-1,1):
        pth=[(sx*(.775-.17*k),1.06-.80*k-.02*math.sin(k*3),.93+.60*k+.05*math.sin(k*math.pi)) for k in np.linspace(-.05,1.0,16)];pth+=[(sx*(.603-.004*i),.255-.075*i-.004*i*i,1.532+.022*(1-math.exp(-i*.5))) for i in range(1,13)];sweep('apillar',pth,.040,.046,fab if 0 else hard,col,R,ref=(sx,0,0));
        sweep('sealstrip',[(x+sx*.035,y+.005,z) for x,y,z in pth],.010,.010,seal,col,R,ref=(sx,0,0))
    loft('headliner',[(.37,1.535),(.34,1.553),(.24,1.566),(-.2,1.58),(-1.2,1.58)],np.linspace(-.60,.60,31),lambda x,y,z:(y-.10*(abs(x)/.60)**4,z-.05*(abs(x)/.66)**3),fab,col,R)
    for x in(-.36,.36): rbox('visor',(.43,.155,.020),(x,.255,1.538),fab,col,R,(math.radians(-9),0,0),.009)
    # frit band on glass edges, following the screen
    for z0,z1 in((1.55,1.60),(.86,1.035)):
        xs=np.linspace(-.80,.80,41) if z0<1 else np.linspace(-.50,.50,41);V=[(x,ws_y(x,z),z) for x in xs for z in np.linspace(z0,z1,5)];F=[(i*5+j,(i+1)*5+j,(i+1)*5+j+1,i*5+j+1) for i in range(40) for j in range(4)];o=obj('frit',new_mesh('frit',V,np.array(F),mats=[frit]),col);o.parent=R
    # interior mirror
    e=bpy.data.objects.new('IntMirror',None);col.objects.link(e);e.parent=R;e.location=(.03,.40,1.425);e.rotation_euler=(math.radians(4),0,math.radians(17));ell('im',(.125,.017,.036),(0,.006,0),pia,col,e,pw=3.6);ell('img',(.117,.004,.030),(0,-.0095,0),mat('IntGlass',flat((.10,.105,.108),.06,Metallic=1.)),col,e,pw=3.6);sweep('imstalk',[(.03,.41,1.44),(.02,.44,1.48),(.0,.45,1.53)],.012,.012,pia,col,R,ref=(1,0,0))
    # right door: belt, inner panel, glass seals, frame, mirror triangle
    cx=.775
    sweep('beltseal',[(cx+.045-.01*(y-.2)**2,y,1.022) for y in np.linspace(-.65,.80,20)],.010,.012,seal,col,R,ref=(0,0,1))
    loft('doortop',[(0,0),(1,1)],[0,1],lambda x,y,z:(y,z),dash,col,R).hide_render=True
    pf=[(.045,1.012),(.020,1.018),(-.015,1.008),(-.036,.975),(-.040,.93),(-.030,.86),(-.055,.80),(-.075,.78),(-.075,.75),(-.03,.70),(-.03,.50)];ps=spl(pf+[(.2,.6)],8)[:-14];ys=np.linspace(-.75,.86,40);V=np.concatenate([np.stack([cx+ps[:,0]-.012*(y-.1)**2,np.full(len(ps),y),ps[:,1]],1) for y in ys]);n=len(ps);F=[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(len(ys)-1) for j in range(n-1)];o=obj('door',new_mesh('door',V,np.array(F),mats=[dash]),col);o.parent=R
    V=[(cx+.035,.62,1.02),(cx+.035,.90,1.02),(cx-.03,.70,1.16),(cx-.035,.62,1.20)];o=obj('mirrortri',new_mesh('mirrortri',V,[(0,1,2,3)],mats=[hard],smooth=False),col);o.parent=R;sm=o.modifiers.new('s','SOLIDIFY');sm.thickness=.02
    ell('tweeter',(.006,.028,.028),(cx+.018,.70,1.065),pia,col,R,pw=2.)
    sweep('winframe',[(.80-.235*k,.66-.36*k**1.25,1.03+.47*k) for k in np.linspace(0,1,14)],.016,.020,seal,col,R,ref=(1,0,0));ell('locknob',(.007,.007,.02),(cx+.01,-.42,1.035),pia,col,R,pw=2.)
    # exterior parts seen from inside: bonnet, wing mirror
    bonnet(col,R)
    for sd in(-1,1): mirror(col,R,sd)
    g=obj('ReflGround',new_mesh('ReflGround',[(-400,-900,0),(400,-900,0),(400,-1.,0),(-400,-1.,0)],[(0,1,2,3)],mats=[mat('ReflField',lambda q:pbr(q,(.032,.036,.024),.8),False)],smooth=False),col);g.visible_camera=False;g2=obj('ReflRoad',new_mesh('ReflRoad',[(-5.3,-900,.02),(1.9,-900,.02),(1.9,-1.,.02),(-5.3,-1.,.02)],[(0,1,2,3)],mats=[mat('ReflAsph',lambda q:pbr(q,(.03,.03,.031),.25),False)],smooth=False),col);g2.visible_camera=False
    # what the door mirror sees behind the car: hazed tree lines, power poles, road edge line (reflection only)
    rr=np.random.RandomState(4)
    def back(n,V,F,c): o=obj(n,new_mesh(n,V,F,mats=[mat(n,flat(c,.9),False)],smooth=False),col);o.visible_camera=False
    for k,(y,h,c) in enumerate(((-230.,9.,(.11,.12,.12)),(-120.,7.,(.045,.05,.047)))):
        x=np.arange(-260,260,.7);z=np.zeros(len(x))
        for _ in range(70 if k==0 else 26):
            cx=rr.uniform(-250,250) if k==0 else rr.choice([-1,1])*rr.uniform(12,240);w=rr.uniform(3,9);z=np.maximum(z,h*rr.uniform(.5,1.)*np.sqrt(np.maximum(0,1-((x-cx)/w)**2)))
        z=np.maximum(z*(1+.16*rr.randn(len(x))),.7);n=len(x);V=np.concatenate([np.stack([x,0*x+y,0*x],1),np.stack([x,0*x+y,z],1)]);q=np.arange(n-1)
        back(f'ReflTrees{k}',V,np.stack([q,q+1,q+1+n,q+n],1),c)
    for j,y in enumerate((-22.,-67.,-112.)):
        x=6.4;back(f'ReflPole{j}',[(x-.14,y,0),(x+.14,y,0),(x+.10,y,9.5),(x-.10,y,9.5),(x-1.1,y,8.7),(x+1.1,y,8.7),(x+1.1,y,8.9),(x-1.1,y,8.9)],[(0,1,2,3),(4,5,6,7)],(.03,.03,.03))
    back('ReflLine',[(1.55,-300,.03),(1.70,-300,.03),(1.70,-1,.03),(1.55,-1,.03)],[(0,1,2,3)],(.32,.33,.32))
    return R
