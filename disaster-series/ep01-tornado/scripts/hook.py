"""Scene 1 (the hook): nine shots cut on the narration. usage: hook.py frames(a-b[:step],..) [scale%] [spp] [--out dir]"""
import bpy,sys,os,math,time,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));EP=os.path.dirname(HERE);TD=os.path.dirname(os.path.dirname(EP))+'/tornado-documentary/blender/scripts';sys.path[:0]=[HERE,TD]
import shots
from shots import _n,smooth
# id: first frame, last+1, storm plate shot, offset into it.  Cuts sit on: caught / tornado / your house / your car / your street / GONE / in seconds / and it all / silence
CUT={'A':(0,35,5,2),'B':(35,72,3,2),'C':(72,107,5,10),'D':(107,128,4,6),'E':(128,154,3,40),'F':(154,177,4,28),'G':(177,222,1,6),'H':(222,257,1,0),'I':(257,288,1,0)}
def which(f):
    for k,(a,b,s,o) in CUT.items():
        if a<=f<b: return k
Y0={s:shots.car(shots.SHOTS[s][0])['y'] for s in shots.SHOTS}
def look(p,q):
    d=np.array(q,float)-np.array(p,float);return math.degrees(math.atan2(d[0],d[1])),math.degrees(math.atan2(d[2],math.hypot(d[0],d[1])))
def cam(k,t):
    """pos, az (right +), el, roll, focal (36 mm tall gate)"""
    y=Y0[CUT[k][2]]; h=lambda a,s,f=1.:a*_n(t*f,s)
    if k=='A': return (1.75+h(.03,1.1),y+2.5-.10*t,4.45+h(.03,1.3)),1+h(2.0,2.1,1.3),30+4*smooth(t/.9)+h(1.8,2.3,1.5),h(2.5,2.5,1.2),21
    if k=='B':
        q=car_path(k,t)[0]; a,e=look((.4,y+2,.55),(q[0]*.55+.3,q[1]+3,q[2]*.6+1.3)); return (.4+h(.03,3),y+2-.5*t,.55+h(.02,4)),a*.6+h(.8,5,1.4),max(e*.55,7)+h(.8,6,1.4),h(1.5,7),24
    if k=='C': return (-1.6+.5*t,y+1.5*t,.85+.25*t),-1.0+h(.5,8),16+1.5*t+h(.4,9),h(.8,10),23
    if k=='D': return (1.9-.9*t,y+1.5*t,1.45),-21+2*t+h(1.2,11,1.6),10+h(1.1,12,1.6),h(1.8,13,1.4),24
    if k=='E':
        q=car_path(k,t)[0]; a,e=look((-3.2,y+1,.7),q); return (-3.2,y+1,.7+h(.02,14)),a*.85+1+h(.9,15,1.6),max(e,3)*.7+6+h(.9,16,1.6),h(1.6,17),27
    if k=='F': return (.4+h(.3,18),y+7*t,8.6+1.2*t),1.5+h(.8,19),4.0+h(.8,20),-2+3*t,24.5
    if k=='G': return (-13.2+1.3*t,y+8.6+.5*t,2.25-.15*t),7-3*t+h(.3,21),-.5+h(.25,22),h(.3,23),23
    if k=='H': return (-15,y+1.0*t,1.06+.10*t),-6,5.0,0,26
    if k=='I': return (-12.6+.10*t,y+11.6+.35*t,1.45),-2,1.5,.4,30
def cam_M(k,t):
    p,a,e,r,f=cam(k,t);R=shots.rot(-a,e,r);M=np.eye(3);M[:,0]=R[:,0];M[:,1]=R[:,2];M[:,2]=-R[:,1];return M,np.array(p,float),f
def car_path(k,t):
    """airborne car: position of its centre, euler"""
    y=Y0[CUT[k][2]]
    if k=='B':
        T=1.23;u=t/T;s=.35*u+.65*u*u; return np.array([3.8-3.3*s,y+27-24.6*s,3.0+2.6*math.sin(math.pi*min(u*.80+.12,1))-1.7*s]),(-.30-.75*u,.15+1.0*u,math.pi-.55+.5*u)
    T=.87;u=t/T; x=7.5-13.5*u; z=1.35+1.9*abs(math.cos(math.pi*(u*1.15+.02)))**.8*(1-.45*u); return np.array([x,y+13.5-1.5*u,z]),(-.15-4.9*u,.16+.1*math.sin(5*u),math.pi/2+.30)
def build(k,pct,spp):
    import world,render_scene as RS,carmodel,wreck
    from mathutils import Matrix
    a,b,s,off=CUT[k];n=b-a;bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';C=sc.cycles;sc.render.fps=30
    C.samples=spp;C.use_adaptive_sampling=False;C.use_denoising=True;C.denoiser='OPENIMAGEDENOISE';C.denoising_input_passes='RGB_ALBEDO_NORMAL';C.denoising_prefilter='FAST'
    C.max_bounces=5;C.diffuse_bounces=3 if k=='A' else 2;C.glossy_bounces=3;C.transmission_bounces=4;C.transparent_max_bounces=7;C.caustics_reflective=False;C.caustics_refractive=False;C.sample_clamp_indirect=2
    r=sc.render;r.resolution_x=1080;r.resolution_y=1920;r.resolution_percentage=pct;r.image_settings.file_format='OPEN_EXR';r.image_settings.color_depth='16';r.use_persistent_data=True;r.use_motion_blur=True;r.motion_blur_shutter=.34;sc.view_settings.view_transform='Raw'
    vv=RS.storm_world(sc);sc.world.cycles.sampling_method='MANUAL';sc.world.cycles.sample_map_resolution=256
    cd=bpy.data.cameras.new('cam');cd.clip_end=20000;cd.clip_start=.04;cd.sensor_fit='VERTICAL';cd.sensor_height=36;cd.sensor_width=20.25;co=bpy.data.objects.new('ShotCamera',cd);sc.collection.objects.link(co);sc.camera=co;co.rotation_mode='QUATERNION';pq=None
    f0=shots.SHOTS[s][0]+off
    for i in range(-1,n+2):
        M,p,foc=cam_M(k,i/30);m=np.eye(4);m[:3,:3]=M;m[:3,3]=p;L,Q,_=Matrix(m.tolist()).decompose()
        if pq and pq.dot(Q)<0:Q.negate()
        pq=Q;co.location=L;co.rotation_quaternion=Q;co.keyframe_insert('location',frame=f0+i);co.keyframe_insert('rotation_quaternion',frame=f0+i)
    cd.lens=foc
    if k in'HI': shots_side=1
    world.build(sc,s);world.key_animation(s)
    for nm in('Grass','Trees','Terrain'):
        for o in bpy.data.collections[nm].objects:o.cycles.use_motion_blur=False
    if k=='F': g=world.haze_group().nodes;g['HazeL'].outputs[0].default_value=620;g['HazeCol'].inputs[0].default_value=(.085,.090,.084,1)
    X=world.collection('Wreck');y=Y0[s];W=[]
    def clear(x,yy,rad,cols=('Trees',),half=None):
        for c in cols:
            for o in list(bpy.data.collections[c].objects):
                if o.name.startswith('src_') or o.location.z<-3: continue
                dx,dy=o.location.x-x,o.location.y-yy
                if (math.hypot(dx,dy)<rad if half is None else(abs(dx)<half[0] and abs(dy)<half[1])): bpy.data.objects.remove(o)
    if k=='A':
        w=wreck.attic(3,X,(1.75,y+1.6,3.1));clear(1.75,y+6,16,('Trees','Roadside') if False else ('Trees',));w.dyn((-13,9,19),.42,(1.4,3.4),7.,.50);z0=3.1
        w.release(lambda c:.10+np.clip(9.4-(c[:,1]-y),0,9)*.058+np.clip(7.4-c[:,2],0,9)*.05,.06);low=w.c[:,2]<4.2;w.tr[low]+=.30;w.tr[w.c[:,2]<3.2]=1e9;w.floor=-50;W.append(w);l=bpy.data.lights.new('Bulb','POINT');l.energy=55;l.color=(1,.70,.42);l.shadow_soft_size=.05;lo=bpy.data.objects.new('Bulb',l);X.objects.link(lo);lo.location=(1.2,y+4.6,5.35)
        for i,e in((0,55),(5,60),(6,20),(8,58),(11,8),(12,40),(15,0)): l.energy=e;l.keyframe_insert('energy',frame=f0+i)
        
    if k=='C':
        w=wreck.farmhouse(5,X,(-9.5,y+33,-.05),math.radians(24));clear(-9,y+28,17);clear(-6,y+12,9);clear(-9.5,y+33,0,('Grass',),(5.5,5.));w.dyn((-20,6,15),.4,(1.2,3.),8.,.5);w.release(lambda c:.35+np.clip(9.0-c[:,2],0,9)*.16+(-(c[:,0]+9.5)+5)*.03,.12);W.append(w)
    if k=='D':
        w=wreck.farmhouse(6,X,(-7.6,y+17.5,-.05),math.radians(32));clear(-7,y+15,20);clear(-7.6,y+17.5,0,('Grass',),(6,6));w.dyn((-10,-22,8),.45,(1.3,3.2),7.,.38)
        w.release(lambda c:.0+np.clip(8.6-c[:,2],0,9)*.055+np.clip(y+21-c[:,1],0,9)*.030,.05);w.tr[w.c[:,2]<.56]=1e9;W.append(w)
    if k=='F':
        clear(0,y+70,0,('Trees',),(27,72))
        for i in range(12):
            sd=-1 if i%2 else 1;yy=y+20+(i//2)*19+(3 if sd>0 else 0);x=sd*(12.6+(i%3)*.7);w=wreck.farmhouse(20+i,X,(x,yy,-.05),math.radians(-90*sd+(i*37%11-5)),porch=i%4!=1);clear(x,yy,0,('Grass',),(5,5.5));w.dyn((-24 if sd>0 else -8,-6,17),.45,(1.6,3.6),9.,.5)
            w.release(lambda c,yy=yy:(yy-y)*-.0050+.50+np.clip(9.-c[:,2],0,9)*.045,.06);w.tr[w.c[:,2]<.56]=1e9;W.append(w)
    if k=='G':     # what is left: slab, porch steps, pipes, chimney stump, settled boards
        ox,oy=-11.8,y+17.5;clear(ox,oy,15);clear(ox,oy,0,('Grass',),(5.4,4.9));g=wreck.Wreck(9);r_=g.r
        for i in range(6):
            for j in range(5): g.box((-3.75+i*1.5,-3.+j*1.5,.10),(1.494,1.494,.38),wreck.CO)
        for i in range(3): g.box((0,-3.95-.30*i,.12-.12*i),(1.8,.32,.16),wreck.CO)
        for x_,y_,hh in((1.1,.4,.55),(1.35,.45,.35),(-2.2,1.5,.7),(-2.0,1.62,.42)): g.box((x_,y_,.29+hh/2),(.05,.05,hh),wreck.PN)
        for i in range(9): g.box((2.6+r_.normal(0,.02),1.2+r_.normal(0,.02),.36+i*.14),(.8-.03*i*(r_.rand()),.8-.05*i*r_.rand(),.135),wreck.BR)
        for i in range(520):
            u=r_.rand();rad=4.2*r_.rand()**.5 if u<.35 else 3.8+9*r_.rand()**1.6;an=r_.uniform(0,6.283);x_,y_=rad*math.cos(an)*1.15,rad*math.sin(an);on=abs(x_)<4.4 and -3.7<y_<3.7; m=r_.choice([wreck.CL,wreck.RW,wreck.RW,wreck.SH,wreck.PL,wreck.FL,wreck.TR],p=[.26,.22,.12,.18,.10,.07,.05]);d={wreck.CL:(r_.uniform(.4,2.4),.17,.016),wreck.RW:(r_.uniform(.4,2.6),.09,.045),wreck.SH:(r_.uniform(.3,1.),.26,.01),wreck.PL:(r_.uniform(.2,.8),r_.uniform(.2,.7),.014),wreck.FL:(r_.uniform(.15,.4),.25,.07),wreck.TR:(r_.uniform(.4,1.4),.09,.03)}[m]
            tl=r_.normal(0,.13);R=wreck.rotm(np.array([[0,0,1.]]),np.array([r_.uniform(0,6.28)]))[0]@wreck.rotm(np.array([[r_.randn(),r_.randn(),0]]),np.array([tl]))[0]; g.box((x_,y_,(.31 if on else .04)+abs(math.sin(tl))*d[0]*.35+r_.uniform(0,.05)),d,m,R)
        W.append(g.finish('Remains',X,(ox,oy,-.02),math.radians(18)))
    if k=='H':
        import random
        wv=[];gold=world.mat('Wheat',m_wheat)
        for i in range(5):
            V,F,U=world.grass_patch(i+80,150,.92,.42);V=np.array(V);me=world.new_mesh(f'wheat{i}',V,F,U,[gold]);wv.append(me)
        r_=np.random.RandomState(4);G=bpy.data.collections['Grass'];clear(-24,y+30,0,('Trees','Grass'),(16,40))
        for i in range(15000):
            q=r_.rand();yy=y+2.3+(q**1.7)*75;x=-15-math.tan(math.radians(6))*(yy-y)+(r_.rand()-.5)*(3+(yy-y)*.85);sc_=(1+(yy-y)*.012)*r_.uniform(.85,1.1);world.obj('w',wv[i%5],G,(x,yy,-.05),(r_.normal(0,.05),r_.normal(0,.05),r_.uniform(0,6.28)),(sc_,sc_,r_.uniform(.88,1.06)))
        w=wreck.farmhouse(5,X,(-24.5,y+66,-.05),math.radians(20));W.append(w)
    if k=='I':     # a swing under the oak, dead still
        clear(-12,y+20,12);clear(-12.5,y+14.4,0,('Grass',),(2.6,3.6));[bpy.data.objects.remove(o) for o in list(bpy.data.collections['Roadside'].objects) if o.name.startswith(('post','fwire'))]
        t0=[o for o in bpy.data.meshes if o.name.startswith('oak_large')][0];world.obj('t',t0,bpy.data.collections['Trees'],(-15.4,y+19.6,-.1),(0,0,.6),(12,12,12))
        w=wreck.Wreck(2)
        w.box((0,0,.62),(.62,.21,.035),wreck.RW)
        for sx in(-.27,.27): w.box((sx,0,2.75),(.016,.016,4.3),wreck.RW);w.box((sx,0,.60),(.04,.04,.05),wreck.RW)
        w=w.finish('Swing',X,(-12.75,y+16.4,.15),math.radians(20));W.append(w)
        h=wreck.farmhouse(5,X,(-13.8,y+62,-.05),math.radians(20));W.append(h)
    CARO=None
    if k in'BE':
        carmodel.place_exterior(sc,3);root=bpy.data.objects['CarRoot'];bd=bpy.data.objects['CarBodyRoot'];root.animation_data_clear();bd.animation_data_clear();bd.rotation_euler=(0,0,0);bd.location=(0,0,-.75)
        for wl in carmodel.WHEELS: wl.location.z-=.75
        root.rotation_mode='XYZ'
        for i in range(-1,n+2): p,e=car_path(k,i/30);root.location=p;root.rotation_euler=e;root.keyframe_insert('location',frame=f0+i);root.keyframe_insert('rotation_euler',frame=f0+i)
        for o in list(sc.objects):
            if o.type=='LIGHT' : o.data.energy*=.6
        # loose timber and iron travelling with the car
        w=wreck.Wreck(8);r_=w.r
        for i in range(260):
            m=r_.choice([wreck.CL,wreck.RW,wreck.SH,wreck.TR]);w.box((r_.uniform(-9,16),y+r_.uniform(5,34),r_.uniform(.3,8)),(r_.uniform(.2,1.9),r_.uniform(.05,.25),r_.uniform(.01,.05)),m)
        w.finish('Loose',X);w.dyn((-22,-8,1) if k=='E' else(-9,-18,1),.4,(9,14),11.,1.);w.tr[:]=-.35;W.append(w)
    if k in'HI':
        for o in list(bpy.data.collections['Debris'].objects): o.hide_render=True
    return sc,vv,W,f0
def m_wheat(q):
    import world
    r=q.n('ShaderNodeObjectInfo').outputs['Random'];u=q.n('ShaderNodeSeparateXYZ',{0:q.n('ShaderNodeUVMap').outputs[0]});c=q.mix(u.outputs[0],(.20,.145,.060,1),(.36,.27,.125,1));c=q.mix(q.m('SUBTRACT',1.,u.outputs[1]),c,(.07,.055,.022,1));return q.n('ShaderNodeMixShader',{0:.3,1:world.pbr(q,c,.5),2:q.n('ShaderNodeBsdfTranslucent',{0:c}).outputs[0]}).outputs[0]
def dust(W,t,k):
    """splinter dust thrown off by breaking pieces: world positions for the compositor"""
    P=[]
    for wi,w in enumerate(W):
        if not (w.tr<50).any() or k in'BE': continue
        r=np.random.RandomState(wi+7);g=np.where(w.tr<50)[0];g=g[r.rand(len(g))<min(1,420/len(g))];age=t-w.tr[g];ok=(age>0)&(age<1.1)
        g=g[ok];age=age[ok]
        if len(g): K=3.0;e=(1-np.exp(-K*age))/K;U=w.U[g]*.55;p=w.c[g]+U*(age-e)[:,None];P.append(np.c_[p,age,g%10,np.full(len(g),(2.2 if k=='F' else 1.5))])
    return np.concatenate(P) if P else np.zeros((0,6))
def main():
    import world,render_scene as RS
    a=sys.argv[1:];out=EP+'/renders/scene'
    if '--out' in a:i=a.index('--out');out=a[i+1];del a[i:i+2]
    os.makedirs(out,exist_ok=True);fr=[];pct=int(a[1]);spp=int(a[2]);cur=None
    for p in a[0].split(','):
        if '-' in p:x,st=(p.split(':')+['1'])[:2];l,h=map(int,x.split('-'));fr+=range(l,h+1,int(st))
        else:fr.append(int(p))
    for f in fr:
        fn=f'{out}/{f:04d}.exr'
        if os.path.exists(fn) and not os.environ.get('FORCE'):continue
        k=which(f);t0=time.time()
        if k!=cur:sc,vv,W,f0=build(k,pct,spp);cur=k
        i=f-CUT[k][0];s=CUT[k][2];bf=f0+i;sc.frame_set(bf);world.update(bf,s);RS.set_plate(sc,min(bf,shots.SHOTS[s][1]-1),vv);sc.cycles.seed=f
        if k in'HI':
            sc.world.node_tree.nodes['PlateF'].inputs[1].default_value=(0,0,-1)
            for sk,seed,gain in world.SK:
                for b in sk.key_blocks[1:]: b.value*=.04
        for w in W:w.set(i/30)
        np.savez(fn[:-4]+'.npz',P=dust(W,i/30,k));sc.render.filepath=fn;t1=time.time();bpy.ops.render.render(write_still=True);print(f'HOOK {k} {f} prep {t1-t0:.1f} render {time.time()-t1:.1f}',flush=True)
if __name__=='__main__':main()
