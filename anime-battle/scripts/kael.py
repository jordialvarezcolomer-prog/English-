"""KAEL, the storm fighter (original character)."""
import bpy,sys,os,numpy as np;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import body as B
from cel import *
from rig import *
M='macrodetails/'
MIX={M+'caucasian-male-young':.6,M+'african-male-young':.2,M+'asian-male-young':.2,M+'universal-male-young-maxmuscle-averageweight':1.,M+'proportions/male-young-maxmuscle-averageweight-idealproportions':.9,M+'height/male-young-maxmuscle-averageweight-maxheight':.25,
 'torso/torso-vshape-incr':.55,'torso/torso-muscle-dorsi-incr':1.,'torso/torso-muscle-pectoral-incr':1.,'arms/*-upperarm-shoulder-muscle-incr':1.7,'arms/*-upperarm-muscle-incr':2.0,'arms/*-upperarm-scale-depth-incr':.6,'arms/*-upperarm-scale-horiz-incr':.6,'arms/*-lowerarm-muscle-incr':1.6,'legs/*-upperleg-muscle-incr':.35,'legs/*-lowerleg-muscle-incr':.35,
 'head/head-scale-horiz-decr':.15,'head/head-fat-decr':.5,'chin/chin-triangle':.45,'chin/chin-prominent-incr':.35,'chin/chin-width-incr':.25,'cheek/*-cheek-bones-incr':.35,'cheek/*-cheek-volume-decr':.5,
 'eyes/*-eye-scale-incr':1.25,'eyes/*-eye-corner2-up':.55,'eyes/*-eye-height1-decr':.2,'eyebrows/eyebrows-trans-down':.35,'eyebrows/eyebrows-angle-down':.3,'nose/nose-scale-horiz-decr':.5,'nose/nose-volume-decr':.4,'nose/nose-point-up':.2,'nose/nose-width2-decr':.4,'mouth/mouth-scale-horiz-incr':.15,'mouth/mouth-upperlip-volume-decr':.5,'mouth/mouth-lowerlip-volume-decr':.35,'neck/neck-scale-horiz-incr':.6,'neck/neck-scale-depth-incr':.25}
EX='expression/units/caucasian/'
EXPR={'calm':{},'rage':{EX+'mouth-open':.95,EX+'mouth-retraction':.55,EX+'mouth-upward-retraction':.8,EX+'nose-left-elevation':.8,EX+'nose-right-elevation':.8,EX+'eyebrows-left-down':1.,EX+'eyebrows-right-down':1.,EX+'eye-left-opened-up':.5,EX+'eye-right-opened-up':.5},
 'grit':{EX+'mouth-retraction':.7,EX+'mouth-upward-retraction':.9,EX+'mouth-part-later':.8,EX+'nose-left-elevation':.6,EX+'nose-right-elevation':.6,EX+'eyebrows-left-down':1.,EX+'eyebrows-right-down':1.,EX+'eye-left-slit':.3,EX+'eye-right-slit':.3},'smirk':{EX+'mouth-corner-puller':.7,EX+'eyebrows-left-up':.35,EX+'eye-left-slit':.35,EX+'eye-right-slit':.35}}
def build(expr='calm'):
    k=Fighter({**MIX,**EXPR[expr]},'kael');v=k.v;H=k.H;C=lambda n:v[B.GV[n]].mean(0)
    # ---- colours
    skin=dict(base='#bf7f55',shade='#824736',hi='#dba172',spec=.95,rimw=.28,rim=srgb('#ffdcb8'));GAR=dict(base='#7d1f2e',shade='#441426',hi='#a3323c',spec=.965,rimw=.5,rim=srgb('#d96a62'));TRO=dict(base='#33343f',shade='#1b1b27',hi='#484a58',spec=.965,rimw=.45,rim=srgb('#7d8496'))
    WR=dict(base='#a9a8a6',shade='#66646f',rimw=.5);ST=dict(base='#8b95a3',shade='#474d60',hi='#e6eef5',spec=.93,rimw=.8);HA=dict(base='#d3c095',shade='#8d7258',hi='#f0e6c8',spec=.955,rimw=.6,rim=srgb('#fff4da'))
    # ---- skin with carved muscle lines
    keep=lambda c,w:~((c[:,2]<.98)&(np.abs(c[:,0])<.40))            # legs live inside trousers
    V,F,Wt,N=k.dense(k.faces('body',keep),2);x=np.abs(V[:,0]);z=V[:,2];P2=np.stack([x,0*x,z],1);front=smooth(-N[:,1],.15,.5);back=smooth(N[:,1],.15,.5);torso=(x<.21+.1*smooth(z,1.40,1.5))
    def groove(L,w,d,mask):
        nonlocal V
        D=seg_dist(P2,[(a,0,b) for a,b in L]);V=V-N*(d*np.exp(-(D/w)**2)*mask)[:,None]
    ft=front*torso;bt=back*torso
    groove([(0,1.54),(0,1.36)],.008,.010,ft);groove([(0,1.36),(0,1.06)],.007,.007,ft);groove([(0,1.355),(.05,1.345),(.11,1.355),(.165,1.40),(.19,1.45)],.011,.011,ft)
    for zz,xx in ((1.290,.072),(1.228,.070),(1.165,.066)): groove([(0,zz),(xx,zz+.012)],.007,.006,ft)
    groove([(.082,1.33),(.086,1.22),(.076,1.10),(.05,1.03)],.010,.007,ft)
    for i in range(4): groove([(.105+.006*i,1.315-.034*i),(.150-.004*i,1.345-.034*i)],.007,.006,ft)
    groove([(0,1.60),(0,1.08)],.010,.011,bt);groove([(.02,1.47),(.10,1.42),(.16,1.47)],.010,.007,bt);groove([(.02,1.24),(.09,1.30),(.15,1.38)],.010,.006,bt)
    groove([(.012,1.565),(.10,1.585),(.17,1.578)],.006,.006,front*(z>1.5))
    groove([(.015,1.575),(.045,1.64),(.066,1.70)],.007,.005,front*(z<1.70)*(z>1.55))
    v1=k.v;v0=B.to_bl(B.shape(MIX));v0[:,2]-=v0[B.GV['body'],2].min();k.v=v0;Vp,Fp,_,_=k.dense(k.faces('body',keep),2);k.v=v1;assert len(Vp)==len(V)
    # face paint done in the shader: shaved scalp, scar, lips
    ex=C('helper-l-eye')
    def skincol(a,scalp,scar,lip):
        def f(q):
            p=q.n('ShaderNodeAttribute',attribute_name='paint').outputs['Color'];s_=q.n('ShaderNodeSeparateColor',{0:p}).outputs
            c=q.mix(q.step(s_[0],.45,.55),srgb(a),srgb(scalp));c=q.mix(q.step(s_[1],.4,.6),c,srgb(scar));al=q.t.nodes[-1] if False else next(n for n in q.t.nodes if n.type=='ATTRIBUTE' and n.attribute_name=='paint').outputs['Alpha'];c=q.mix(q.m('MULTIPLY',q.step(s_[2],.3,.7),.8),c,srgb(lip));return q.mix(q.step(al,.35,.65),srgb('#3d1419'),c)
        return f
    sk=dict(skin);sk['base']=skincol('#bf7f55','#a8855f','#e2a68b','#a55f4a');sk['shade']=skincol('#824736','#6d4d3f','#a9665a','#6a352f')
    o=k.add('skin',V,F,cel('k_skin',**sk),Wt,0);V_,V=V,Vp;x=np.abs(V[:,0]);z=V[:,2];yb=V[:,1];hz=1.838-.25*np.clip(yb+.10,0,.05)-.50*np.clip(yb+.03,0,.2);ear=np.linalg.norm(V-np.array([0,-.035,1.785])-np.stack([V[:,0],0*z,0*z],1),axis=1)<.040
    sf=lambda d,w=.007:np.clip(.5+d/w,0,1);sc=np.maximum(np.minimum(sf(z-hz),sf(yb+.118-.25*np.clip(x-.03,0,.1))),np.minimum(sf(yb-.012),sf(z-1.725)))*(1-sf(.043-np.linalg.norm(V-np.array([0,-.035,1.785])-np.stack([V[:,0],0*z,0*z],1),axis=1)))*(z>1.70)
    scarL=[(.054,0,1.852),(.046,0,1.825),(.042,0,1.812)],[(.040,0,1.786),(.034,0,1.758)];xs=np.stack([V[:,0],0*z,z],1);sd=np.minimum(seg_dist(xs,scarL[0]),seg_dist(xs,scarL[1]));sr=np.clip(1-(sd-.0010)/.0032,0,1)*(yb<-.08)
    lipd=np.sqrt((V[:,0]/.026)**2+((z-1.7365)/.0065)**2);lp=np.clip(1.6-lipd,0,1)*(yb<-.13)
    from mathutils.bvhtree import BVHTree
    tp=BVHTree.FromPolygons(Vp.tolist(),Fp);inn=np.zeros(len(V))
    for i in np.where((x<.0245)&(z>1.685)&(z<1.775)&(yb<.0)&(yb>-.17))[0]:
        h=tp.ray_cast(Vector((V[i,0],-.4,z[i])),Vector((0,1,0)))[0]
        if h is None or h[1]<yb[i]-.007: inn[i]=1
    lp=np.where(inn>0,0,lp);V=V_
    at=o.data.attributes.new('paint','FLOAT_COLOR','POINT');at.data.foreach_set('color',np.stack([sc,sr,lp,1-inn],1).astype(np.float32).ravel())
    # ---- eyes
    for sd_,g in ((1,'l'),(-1,'r')):
        e=v[B.GV[f'helper-{g}-eye']];c=(e.max(0)+e.min(0))/2;R=(e[:,1].max()-e[:,1].min())/2
        def f(q,c=c,R=R,sg=sd_,dk=1.):
            a=q.n('ShaderNodeAttribute',attribute_name='rest').outputs['Vector'];d=q.n('ShaderNodeVectorMath',{0:a,1:tuple(c+np.array([sg*.0012,0,-.0005]))},operation='SUBTRACT').outputs[0];s_=q.n('ShaderNodeSeparateXYZ',{0:d}).outputs;r=q.m('SQRT',q.m('ADD',q.m('POWER',q.m('DIVIDE',s_[0],R*.50),2.),q.m('POWER',q.m('DIVIDE',s_[2],R*.60),2.)))
            col=q.mix(q.step(r,.93,1.03),q.mix(q.step(s_[2],-R*.25,R*.35),srgb('#52e6dc'),srgb('#0f7f93')),srgb('#f7f3ea'));col=q.mix(q.m('MULTIPLY',q.step(r,.80,.86),q.m('SUBTRACT',1.,q.step(r,1.03,1.09))),col,srgb('#0b3040'));col=q.mix(q.m('SUBTRACT',1.,q.step(r,.38,.44)),col,srgb('#071720'))
            h=q.m('SQRT',q.m('ADD',q.m('POWER',q.m('SUBTRACT',s_[0],-R*.20),2.),q.m('POWER',q.m('SUBTRACT',s_[2],R*.22),2.)));col=q.mix(q.m('SUBTRACT',1.,q.step(h,R*.12,R*.15)),col,(1,1,1,1));return q.mix(1-dk,col,(.16,.2,.32,1))
        eo=k.add('eye'+g,v,k.faces(f'helper-{g}-eye'),cel('k_eye'+g,f,lambda q,f=f:f(q,dk=.72),idn='eye'),f'eye.{g.upper()}',0);at=eo.data.attributes.new('rest','FLOAT_VECTOR','POINT');co=np.zeros(len(eo.data.vertices)*3);eo.data.vertices.foreach_get('co',co);at.data.foreach_set('vector',co)
    ink_=cel('k_ink','#140d12','#140d12')
    # upper lash line and brows: ribbons laid on the face
    from mathutils.bvhtree import BVHTree
    tr=BVHTree.FromPolygons(V.tolist(),F)
    def onface(x,z): h=tr.ray_cast(Vector((x,-.4,z)),Vector((0,1,0)));return np.array(h[0]) if h[0] else np.array([x,-.13,z])
    def ribbon(name,L,w,mat,bone,off=.0025,side=1,prof=None):
        L=np.array([[a,0,b] for a,b in L],float);S=spline(L,18);T=np.gradient(S,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);Nn=np.stack([-T[:,2],0*T[:,0],T[:,0]],1);u=np.linspace(0,1,18);pr=prof(u) if prof else np.sin(np.pi*np.clip(u*.92+.06,0,1))**.6;R_=[]
        for a in (-1,-.4,.4,1): R_.append([onface(side*p[0],p[2])+np.array([0,-off-.0035*(1-a*a),0]) for p in S+Nn*(a*w*pr)[:,None]])
        R_=np.array(R_).transpose(1,0,2).reshape(-1,3);k.add(name,R_,[[i*4+j,i*4+j+1,(i+1)*4+j+1,(i+1)*4+j] for i in range(17) for j in range(3)],mat,bone,1)
    br=cel('k_brow','#7d5f3f','#4d372c')
    for sg,g in ((1,'L'),(-1,'R')):
        Bz=[(.0100,1.8120),(.025,1.8195),(.042,1.8325),(.0610,1.8290)]
        if sg==1: ribbon('browa',[(.0100,1.8120),(.025,1.8195),(.0425,1.8325)],.0068,br,'head',side=sg,prof=lambda u:np.minimum(.55+u,1.)*(1-.9*u**8));ribbon('browb',[(.0490,1.8335),(.0550,1.8325),(.0620,1.8280)],.0044,br,'head',side=sg,prof=lambda u:1-.85*u**1.5)
        else: ribbon('brow',Bz,.0068,br,'head',side=sg,prof=lambda u:np.minimum(.55+u*1.5,1.)*(1-.9*u**3))
    for g in 'lr':
        for n_ in '2': k.add(f'lash{g}{n_}',v,k.faces(f'helper-{g}-eyelashes-{n_}'),ink_,W0,1,thick=.0012 if n_=='2' else .0004)
    k.add('teethu',v,k.faces('helper-upper-teeth'),cel('k_teeth','#efe9dd','#a8a0a8'),W0,1);k.add('teethl',v,k.faces('helper-lower-teeth'),bpy.data.materials['k_teeth'],W0,1);k.add('tongue',v,k.faces('helper-tongue'),cel('k_tongue','#a2453f','#5e2430'),W0,1)
    # ---- trousers: loose, folded, tucked into the boots
    TF=k.faces('helper-tights',lambda c,w:(c[:,2]<1.115)&(c[:,2]>.30)&(np.abs(c[:,0])<.36));n=k.nrm(k.faces('helper-tights'));z=v[:,2];p=v.copy();lo=smooth(z,.36,.50)*(1-smooth(z,.96,1.06));rng=np.random.default_rng(4);ph=np.arctan2(v[:,1]+.02,np.abs(v[:,0])-.15)
    fold=.010*np.sin(z*46+ph*2.)*np.exp(-((z-.58)/.10)**2)+.010*np.sin(z*70+ph*1.)*np.exp(-((z-.42)/.05)**2)+.006*np.sin(ph*5+z*9)
    p+=n*(.008+(.012+.020*(1-smooth(z,.50,.78)))*lo+fold*lo*.8)[:,None];k.v=p;Vt,Ft,Wt2,_=k.dense(TF,2);k.v=v;k.add('trousers',Vt,Ft,cel('k_trouser',**TRO),Wt2,0)
    # ---- boots: metal plates over a dark shaft
    BF=k.faces('helper-tights',lambda c,w:c[:,2]<.44);bn=n.copy();p=v+bn*(.014+.012*smooth(z,.36,.43))[:,None];foot=(z<.10)&(np.abs(v[:,0])<.36);p[:,2]=np.where(z<.012,-.004,p[:,2]);k.v=p;Vb,Fb,Wb,Nb=k.dense(BF,3);k.v=v
    def bootcol(a,b):
        def f(q): s_=q.n('ShaderNodeAttribute',attribute_name='steel').outputs['Fac'];return q.mix(q.step(s_,.45,.55),srgb(a),srgb(b))
        return f
    shin=(Nb[:,1]<-.05)&(Vb[:,2]>.115)&(Vb[:,2]<.425);toe=(Vb[:,1]<-.112)&(Vb[:,2]<.10);heel=(Vb[:,1]>.045)&(Vb[:,2]<.075);cuff=(Vb[:,2]>.395);st=shin|toe|heel|cuff;sole=Vb[:,2]<.016
    ridge=.010*np.clip(1-np.abs(np.abs(Vb[:,0])-(.175+.10*np.clip(.30-Vb[:,2],0,.3)))/.03,0,1)*shin;Vb+=Nb*(.007*st+ridge)[:,None]
    bo=k.add('boots',Vb,Fb,cel('k_boot',bootcol('#2a2529','#8b95a3'),bootcol('#141118','#474d60'),hi='#dfe8f0',spec=.945,rimw=.7),Wb,0);at=bo.data.attributes.new('steel','FLOAT','POINT');at.data.foreach_set('value',(st&~sole).astype(np.float32))
    for sg in (1,-1):                                          # knee guards
        kc=k.J['lowerleg01.'+('L' if sg==1 else 'R')]
        def kg(u,t,kc=kc): a=u*1.15;r=1-t*t*.25;return kc+np.array([math.sin(a)*.072*r,-math.cos(a)*.088*r-.006-.018*(1-abs(u))*(1-t*t),t*.075*(1-.55*abs(u)**2)+(.022*(1-abs(u)) if t>0 else -.030*(1-abs(u)))*abs(t)-.005])
        Vk,Fk=grid(kg,np.linspace(-1,1,13),np.linspace(-1,1,9));k.add(f'knee{sg}',Vk,[f[::-1] for f in Fk],cel('k_steel',**ST) if sg==1 else bpy.data.materials['k_steel'],'lowerleg01.'+('L' if sg==1 else 'R'),1,thick=.010)
    # ---- wraps on forearms and hands
    for sg,g in ((1,'L'),(-1,'R')):
        ii=[BN.index(b+'.'+g) for b in ('lowerarm01','lowerarm02','wrist','metacarpal1','metacarpal2','metacarpal3','metacarpal4')];a=k.J['lowerarm01.'+g];b=k.J['wrist.'+g];ax=(b-a)/np.linalg.norm(b-a);Lw=np.linalg.norm(b-a)
        def sel(c,w): t=(c-a)@ax/Lw;return (w[:,ii].sum(1)>.55)&(t>.20)&(np.sign(c[:,0])==sg)
        Vw,Fw,Ww,Nw=k.dense(k.faces('body',sel),2);t=(Vw-a)@ax;r=Vw-a-t[:,None]*ax;e1=np.cross(ax,[0,0,1]);e1/=np.linalg.norm(e1);e2=np.cross(ax,e1);an=np.arctan2(r@e2,r@e1)/(2*np.pi);h=(t/.030+an)%1.;Vw+=Nw*(.0035+.0050*h**1.5)[:,None];k.add('wrap'+g,Vw,Fw,cel('k_wrap',**WR) if sg==1 else bpy.data.materials['k_wrap'],Ww,0)
        # upper arm steel band
    # ---- coat: sleeveless, open front, high collar, split tails
    zc=lambda x_:0
    open_=lambda c:(np.abs(c[:,0])<.050+.055*smooth(c[:,2],1.12,1.52))&(c[:,1]<.0)
    TFc=k.faces('helper-tights',lambda c,w:(c[:,2]>1.02)&(c[:,2]<1.66)&(np.abs(c[:,0])<.33))
    p=v+n*(.015+.006*smooth(z,1.25,1.10))[:,None];k.v=p;Vc,Fc,Wc,Nc=k.dense(TFc,3);k.v=v
    arm_=lambda P:np.abs(P[:,0])-(.196+.055*smooth(P[:,2],1.38,1.52)-.02*smooth(P[:,2],1.42,1.34))          # shoulder cut
    Cc=Vc[np.array(Fc)].mean(1);ok=(Cc[:,2]>1.100)&(Cc[:,2]<1.600)&(arm_(Cc)<0)&~open_(Cc);Fc=[f for f,o in zip(Fc,ok) if o]
    coat=cel('k_coat',**GAR);LOOPS=[]
    # border trim along open edges
    from collections import Counter
    cnt=Counter(tuple(sorted((f[i],f[(i+1)%len(f)]))) for f in Fc for i in range(len(f)));ed=[e for e,c in cnt.items() if c==1];nb={}
    for a,b in ed: nb.setdefault(a,[]).append(b);nb.setdefault(b,[]).append(a)
    seen=set();trim=cel('k_trim','#1d1a22','#0f0d14',hi='#3a3643',spec=.95)
    for s0 in list(nb):
        if s0 in seen: continue
        loop=[s0];seen.add(s0);c=s0
        while True:
            nx=[q for q in nb[c] if q not in seen]
            if not nx: break
            c=nx[0];seen.add(c);loop.append(c)
        if len(loop)<20: continue
        L_=Vc[loop];No=Nc[loop];m_=len(loop)
        for _ in range(40): L_=.5*L_+.25*(np.roll(L_,1,0)+np.roll(L_,-1,0))
        LOOPS.append((loop,L_))
        T=np.roll(L_,-1,0)-np.roll(L_,1,0);T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9;S=np.cross(T,No);an=np.linspace(0,2*np.pi,8,endpoint=False);Vr=(L_[:,None]+No[:,None]*.005+No[:,None]*(np.cos(an)[None,:,None]*.008)+S[:,None]*(np.sin(an)[None,:,None]*.011)).reshape(-1,3)
        k.add('trim',Vr,[[i*8+j,i*8+(j+1)%8,((i+1)%m_)*8+(j+1)%8,((i+1)%m_)*8+j] for i in range(m_) for j in range(8)],trim,np.repeat(Wc[loop],8,0),0)
    for l_,L_ in LOOPS: Vc[l_]=L_
    k.add('coat',Vc,Fc,coat,Wc,0,thick=.009)
    def collar(u,t):                                           # u angle (0 = back), t height
        a=u*2.25;rx=.098+.034*t;ry=.088+.034*t;return np.array([math.sin(a)*rx,-.004+math.cos(a)*ry,1.592+.118*t*(1-.28*abs(u)**3)-.040*abs(u)**2.2+.004])
    Vq,Fq=grid(collar,np.linspace(-1,1,29),np.linspace(0,1,8));k.add('collar',Vq,Fq,coat,'spine01',1,thick=.010);ce=np.array([collar(u,1.) for u in np.linspace(-1,1,40)]);Vr,Fr=lock(ce,np.array([0,0,1.]),.009,.007,60,8,.9,1.);k.add('collartrim',Vr,Fr,trim,'spine01',0)
    pw=np.zeros(NB);pw[BN.index('spine05')]=1
    def tail(a0,a1,L,nm,flare,seed):
        r_=np.random.default_rng(seed);f0=r_.random()*6
        def f(u,t): a=a0+(a1-a0)*u;R0=1+flare*t;w_=.020*t**.7*math.sin(u*(a1-a0)*6.5+f0)+.010*t*math.sin(u*17+f0);return np.array([math.sin(a)*(.205*R0+w_),-.012+math.cos(a)*(.172*R0+w_)+.02*t,1.085-L*t*(1-.10*math.cos(u*2*math.pi)*t)])
        Vv,Ff=grid(f,np.linspace(0,1,25),np.linspace(0,1,15));d=np.clip((1.05-Vv[:,2])/.5,0,1)*.55;W_=np.zeros((len(Vv),NB));lf=smooth(Vv[:,0],-.08,.08);W_[:,BN.index('root')]=1-d;W_[:,BN.index('upperleg02.L')]=d*lf;W_[:,BN.index('upperleg02.R')]=d*(1-lf);k.add('tail'+nm,Vv,Ff,coat,W_,1,thick=.008)
        e=np.array([f(u,1.) for u in np.linspace(0,1,40)]);sL=np.array([f(0,t) for t in np.linspace(.02,1,24)]);sR=np.array([f(1,t) for t in np.linspace(1,.02,24)]);E_=np.concatenate([sL,e[1:-1],sR]);Vr,Fr=lock(E_,np.array([0,0,1.])+0*E_[:1]*0 if False else np.array([.3,.8,.5]),.009,.009,120,6,.9,1.);d=np.clip((1.05-Vr[:,2])/.5,0,1)*.55;W_=np.zeros((len(Vr),NB));lf=smooth(Vr[:,0],-.08,.08);W_[:,BN.index('root')]=1-d;W_[:,BN.index('upperleg02.L')]=d*lf;W_[:,BN.index('upperleg02.R')]=d*(1-lf);k.add('tailtrim'+nm,Vr,Fr,trim,W_,0)
    tail(.05,1.15,.62,'bl',.55,1);tail(-1.15,-.05,.62,'br',.55,2);tail(1.22,2.45,.46,'fl',.62,3);tail(-2.45,-1.22,.46,'fr',.62,4)
    # belt with a storm buckle
    def belt(u,t): a=u*2*math.pi;return np.array([math.sin(a)*(.192+.006*math.cos(t*1.5)),-.012+math.cos(a)*(.160+.006*math.cos(t*1.5)),1.083+.034*t])
    Vv,Ff=grid(belt,np.linspace(0,1,48,endpoint=False),np.linspace(-1,1,5),True);k.add('belt',Vv,Ff,cel('k_belt','#3a2a26','#1e1518',hi='#5c4438',spec=.95),'root',1,thick=.010)
    zig=[(-.012,.050),(.022,.050),(.006,.010),(.030,.010),(-.016,-.055),(-.002,-.010),(-.028,-.010)];Z=np.array([[a*1.15,y,1.083+b*1.05] for y in (-.202,-.180) for a,b in zig]);m_=len(zig);k.add('buckle',Z,[list(range(m_))[::-1],list(range(m_,2*m_))]+[[i,(i+1)%m_,m_+(i+1)%m_,m_+i] for i in range(m_)],cel('k_buckle','#3fd6d0','#157a8c',hi='#d8fffb',spec=.9),'root',0,False)
    # ---- hair: swept-back crest into a long warrior braid
    hair=cel('k_hair',**HA);R=np.random.default_rng(11);L=[];tr2=BVHTree.FromPolygons(V.tolist(),F)
    def scalp(a,xo):                                           # a: 0 = hairline, 1 = nape, over the crown
        th=-1.02+a*2.78;d=Vector((xo*3.2,math.sin(th),math.cos(th))).normalized();c=Vector((0,-.045,1.815));h=tr2.ray_cast(c+d*.4,-d);return np.array(h[0]),np.array(d)
    knot=np.array([0,.098,1.800])
    for row,(n_,a0) in enumerate(((13,.0),(12,.07),(12,.16),(11,.27),(10,.38),(9,.50),(8,.60))):
        for i in range(n_):
            f=np.clip((i/(n_-1)-.5)*2+.05*R.normal(),-1,1);xo=f*(.185-.008*row);p0,d0=scalp(a0+.05*f*f+.02*R.random(),xo);p1,d1=scalp(a0+.20,xo*.97);p2,d2=scalp(min(a0+.46,.82),xo*.66);h_=(.030-.0025*row)*(1-.55*f*f)*(.75+.5*R.random());e=knot+np.array([f*.020,.004*R.normal(),.010*R.normal()])
            P=[p0-d0*.004,p0+d0*h_*.75+np.array([0,.006,0]),p1+d1*h_*1.15,p2+d2*h_*.75,e];up=spline(np.array([d0,d0,d1,d2,[0,1,.2]]),16);L.append(lock(P,up,.0118*(.8+.4*R.random()),.0058,16,6,.10,.08,.9))
    for i in range(0):                                         # flyaway tips lifting off the crest
        a_=.10+.6*R.random();f=R.uniform(-.8,.8);p0,d0=scalp(a_,f*.15);t_=np.array([f*.02,.032,-.004]);L.append(lock([p0+d0*.012,p0+d0*.036+t_*.5,p0+d0*.044+t_*1.3,p0+d0*.050+t_*2.0+[0,0,.004]],d0,.0075,.004,12,6,.02,.6))
    for f,ln in ((-.75,.030),(.55,.052),(.80,.026)):            # loose strands over the forehead
        p0,d0=scalp(.0,f*.16);L.append(lock([p0,p0+d0*.016+[f*.004,-.010,.006],p0+[f*.020,-.034,-.012],p0+[f*.050,-.026,-.012-ln]],np.array([0,-1.,.3]),.0055,.0035,12,6,.04,.6))
    Vh,Fh=join(L);k.add('hair',Vh,Fh,hair,'head',1)
    n_=150;t=np.linspace(0,1,n_);cen=spline([[0,.095,1.80],[0,.135,1.765],[.010,.140,1.66],[.030,.165,1.50],[.022,.200,1.34],[-.02,.235,1.18]],n_);A=[]
    for j in range(3):
        ph=2*np.pi*(t*6.+j/3);am=.024*(1-.40*t);q=cen+np.stack([np.sin(ph)*am,np.sin(2*ph)*am*.42,0*t],1);A.append((q,j))
    Lb=[lock(q,np.array([0,1.,0.]),0.0165,.0125,n_,8,.55,.8,2.) for q,j in A];wB=[]
    Vb_,Fb_=join(Lb)
    def bw(P): W_=np.zeros((len(P),NB));a=smooth(P[:,2],1.52,1.70);W_[:,BN.index('head')]=a;W_[:,BN.index('spine01')]=(1-a)*smooth(P[:,2],1.2,1.45);W_[:,BN.index('spine03')]=1-W_.sum(1);return W_
    k.add('braid',Vb_,Fb_,hair,bw(Vb_),0)
    q,j=A[1];s0,s1=62,104;glow=cel('k_streak','#59e0d6','#1f8a99',hi='#d8fffb',spec=.93)
    Vv,Ff=lock(cen[-1]+np.array([[0,0,.02],[.004,.010,-.05],[.0,.012,-.11],[.012,.02,-.18]]),np.array([0,1.,0]),.020,.014,12,8,.03,.8);k.add('tuft',Vv,Ff,glow,bw(Vv),1)
    for c_ in (cen[8],cen[-3]):
        def ring(u,t,c_=c_): a=u*2*math.pi;return c_+np.array([math.sin(a)*(.027+.003*math.cos(t*1.5)),math.cos(a)*(.024+.003*math.cos(t*1.5)),t*.015])
        Vv,Ff=grid(ring,np.linspace(0,1,20,endpoint=False),np.linspace(-1,1,4),True);k.add('ring',Vv,Ff,bpy.data.materials['k_steel'],bw(Vv),1,thick=.004)
    k.arm.pose.bones['head'].scale=(1.09,)*3;return k
def fist(k,g,c=1.):
    s=1 if g=='L' else -1
    for f in range(2,6):
        for j in range(1,4):
            b=f'finger{f}-{j}.{g}';h=k.J[f'finger{f}-1.{g}'];t=k.J[f'finger{f}-3.{g}'];d=t-h;side=k.J[f'finger2-1.{g}']-k.J[f'finger5-1.{g}'];side/=np.linalg.norm(side);k.rot(b,(side*s,c*{1:62,2:88,3:62}[j]))
    d=k.J[f'finger1-3.{g}']-k.J[f'finger1-1.{g}'];side=k.J[f'finger2-1.{g}']-k.J[f'finger5-1.{g}'];pal=np.cross(side,k.J[f'finger3-1.{g}']-k.J[f'wrist.{g}']);ax=np.cross(d,pal*s);ax/=np.linalg.norm(ax)
    for j,a in ((2,30),(3,45)): k.rot(f'finger1-{j}.{g}',(ax,a*c))
def stand(k):
    for g,s in (('L',1),('R',-1)):
        k.rot('upperarm01.'+g,((0,1,0),s*26),((0,0,1),-s*6));k.rot('lowerarm01.'+g,((1,0,0),8));fist(k,g,.95);k.rot('upperleg01.'+g,((0,1,0),-s*2))
def hero(k):
    """storm lunge: left hand reaching at the enemy, right fist loaded"""
    p=Pose(k);p.rootpos=Vector((0,.02,-.235));p.world('root',Quaternion((0,0,1),math.radians(-38))@Quaternion((1,0,0),math.radians(12)))
    for b,a in (('spine05',-6),('spine04',-6),('spine03',-6),('spine02',-6)): p.turn(b,((0,0,1),a),((1,0,0),4))
    p.world('neck01',Quaternion((0,0,1),math.radians(-22))@Quaternion((1,0,0),math.radians(6)));p.world('head',Quaternion((0,0,1),math.radians(-4))@Quaternion((1,0,0),math.radians(4)))
    p.turn('shoulder01.L',((0,0,1),-14));p.turn('shoulder01.R',((0,0,1),-16),((0,1,0),6))
    p.limb('upperarm01.L','lowerarm01.L','wrist.L',(.10,-.90,1.24),(.7,.1,-.7));p.limb('upperarm01.R','lowerarm01.R','wrist.R',(-.44,.02,1.03),(-.45,.9,.05))
    p.limb('upperleg01.L','lowerleg01.L','foot.L',(.22,-.50,.082),(.15,-1,.1));p.limb('upperleg01.R','lowerleg01.R','foot.R',(-.36,.52,.12),(-.55,-.8,.1))
    p.world('foot.L',Quaternion((0,0,1),math.radians(4)));p.world('foot.R',Quaternion((0,0,1),math.radians(-52))@Quaternion((1,0,0),math.radians(10)))
    p.fist('L',(.12,.42,.35),7);p.fist('R',1.12);p.apply();return p
def cam_views(H): return dict(f=((0,-7,1.0),(0,0,.97),112),s=((-7,0,1.),(0,.03,.97),112),b=((0,7,1.),(0,0,.97),112),q=((-3.8,-5.9,1.15),(0,0,.97),112),h=((-.62,-1.4,H-.08),(0,-.02,H-.11),112),hf=((0,-1.6,H-.10),(0,0,H-.11),112),hs=((-1.6,0,H-.1),(0,.02,H-.1),112))
if __name__=='__main__':
    # kael.py views(comma) expression pose [full]
    import ink
    vs,ex,po=sys.argv[1:4];full='full' in sys.argv;bpy.ops.wm.read_factory_settings(use_empty=True);k=build(ex);H=k.H
    (hero if po=='hero' else stand)(k);setup(*((2160,3840,8) if full else (720,1280,5)))
    for n in vs.split(','):
        if n=='hero': camera((-1.45,-3.25,.55),(.06,-.14,.90),44)
        else: camera(*cam_views(H)[n])
        ink.shot(f'cache/k_{n}_{ex}_{po}')
