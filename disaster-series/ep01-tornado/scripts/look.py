"""motion check: look.py out.jpg kind who [clip] -> strip of poses on grey ground"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import kit,people,motion,bpy,math,numpy as np,cv2
from mathutils import Matrix
kind,who=sys.argv[2:4];d=dict(id=50,a=0,b=36,s=1,off=0,ev=2.8,mist=0,rain=float(os.environ.get('RAIN','.9')),tint=(1,1,1),fx=None,shutter=.1,calm=True,haze=1);kit.SH[50]=d
S=kit.Stage(d,int(os.environ.get('PCT','20')),int(os.environ.get('SPP','12')));y=S.y;S.haze(4000);S.ground(lambda q:people.pbr(q,(.12,.12,.12),.7),60);D=float(os.environ.get('DIST','4.6'))
if kind=='run': p=S.runner(who,lambda t:(0,y+D-0.*t,.0),yaw=float(os.environ.get('YAW','140')),phase=.2,clip=sys.argv[4] if len(sys.argv)>4 else None,style=os.environ.get('STYLE'),trip=float(os.environ['TRIP']) if 'TRIP' in os.environ else None)
elif kind=='fly': p=S.flyer(who,lambda t:(0,y+D,1.6),float(sys.argv[4]) if len(sys.argv)>4 else 2.,spin=(1.2,1.5,.6))
else: p=S.stander(who,(0,y+D,0),float(os.environ.get('YAW','170')),clip=sys.argv[4] if len(sys.argv)>4 else None,scream=float(os.environ.get('K','0')))
S.light('SUN',(0,0,9),2.2,(1,.97,.92),.05,(math.radians(50),0,math.radians(-35)));z=float(os.environ.get('Z','1.0'))
S.cam=lambda t:((0,y,z),0,0,0,float(os.environ.get('LENS','62')))
for f in S.late: f()
c=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',c);S.sc.collection.objects.link(o);S.sc.camera=o;c.sensor_fit='VERTICAL';c.sensor_height=36;c.lens=float(os.environ.get('LENS','62'));o.location=(0,y,z);o.rotation_euler=(math.pi/2,0,0);S.sc.world.node_tree.nodes['PlateF'].inputs[1].default_value=(0,0,-1);out=[];import exr
for i in map(int,os.environ.get('FR','0,6,12,18,24,30').split(',')):
    if kind=='run' and os.environ.get('MOVE'): pass
    S.sc.frame_set(S.F(i))
    for u in S.up:u(i/30)
    S.sc.render.filepath=f'/tmp/claude-0/s/324739798780/scratchpad/lk{os.getpid()}.exr';bpy.ops.render.render(write_still=True);a=exr.read(S.sc.render.filepath)[...,:3]*[1,1,1];out.append((np.clip(a*float(os.environ.get('EV','2.2')),0,1)**.45*255).astype('uint8'))
cv2.imwrite(sys.argv[1],np.hstack(out)[...,::-1]);print('mem',__import__('resource').getrusage(0).ru_maxrss//1024)
