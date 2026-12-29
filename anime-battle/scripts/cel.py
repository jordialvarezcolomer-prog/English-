"""Cel shading inside Cycles: light, cast shadow, rim and hatch are computed in an emission shader (noise-free); ink lines come from the id/normal/depth passes."""
import bpy,math,numpy as np,cv2,os
from mathutils import Vector
def srgb(h): h=h.lstrip('#');c=[int(h[i:i+2],16)/255 for i in (0,2,4)];return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)+(1.,)
class Q:
    def __init__(s,t): s.t=t
    def n(s,ty,inp={},**k):
        x=s.t.nodes.new(ty)
        for a,b in k.items(): setattr(x,a,b)
        for a,b in inp.items():
            if hasattr(b,'is_output') or isinstance(b,bpy.types.NodeSocket): s.t.links.new(b,x.inputs[a])
            else: x.inputs[a].default_value=b
        return x
    def m(s,op,a,b=0.,c=None): return s.n('ShaderNodeMath',{0:a,1:b,**({2:c} if c is not None else {})},operation=op).outputs[0]
    def dot(s,a,b): return s.n('ShaderNodeVectorMath',{0:a,1:b},operation='DOT_PRODUCT').outputs['Value']
    def step(s,x,a,b): return s.n('ShaderNodeMapRange',{0:x,1:a,2:b},interpolation_type='SMOOTHSTEP').outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        x=s.n('ShaderNodeMix',data_type='RGBA',blend_type=mode,clamp_factor=True)
        for i,v in ((0,f),(6,a),(7,b)):
            if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,x.inputs[i])
            else: x.inputs[i].default_value=v
        return x.outputs[2]
SUN=Vector((-.45,-.62,.64)).normalized();RIM=Vector((.75,.55,.25)).normalized()
IDS={}
def cel(name,base,shade,hi=None,spec=0.,rim=(1,1,1,1),rimw=.0,detail=None,emit=None,idn=None,soft=.02,mid=.0):
    """base/shade/hi: srgb hex or a function(q)->socket. detail(q) -> (colour multiplier socket or None, bump height socket or None, light offset)"""
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();q=Q(t);col=lambda c: c(q) if callable(c) else srgb(c)
    geo=q.n('ShaderNodeNewGeometry');N=geo.outputs['Normal'];off=0.
    if detail:
        h,off=detail(q)
        if h is not None: N=q.n('ShaderNodeBump',{'Strength':1.,'Distance':.004,'Height':h,'Normal':N}).outputs[0]
    L=q.n('ShaderNodeVectorMath',{0:tuple(SUN)},operation='NORMALIZE').outputs[0]
    nl=q.m('ADD',q.dot(N,L),off);ray=q.n('ShaderNodeRaycast',{'Position':q.n('ShaderNodeVectorMath',{0:geo.outputs['Position'],1:q.n('ShaderNodeVectorMath',{0:geo.outputs['True Normal'],'Scale':.004},operation='SCALE').outputs[0]}).outputs[0],'Direction':L,'Length':6.})
    lit=q.m('MULTIPLY',q.step(nl,.10-soft,.10+soft),q.m('SUBTRACT',1.,ray.outputs['Is Hit']))
    a,b=col(base),col(shade);c=q.mix(lit,b,a)
    deep=q.step(nl,-.42,-.50);c=q.mix(q.m('MULTIPLY',deep,.30),c,(.05,.02,.07,1))
    if hi:
        H=(SUN+Vector((0,-1,.1))).normalized();c=q.mix(q.m('MULTIPLY',lit,q.step(q.dot(N,tuple(H)),spec-.012,spec+.012)),c,col(hi))
    if rimw:
        V=q.n('ShaderNodeLayerWeight',{'Blend':.5,'Normal':N}).outputs['Facing'];r=q.m('MULTIPLY',q.step(V,.70,.74),q.step(q.dot(N,tuple(RIM)),.15,.2));c=q.mix(q.m('MULTIPLY',r,rimw),c,rim)
    e=q.n('ShaderNodeEmission',{'Color':c,'Strength':1.})
    o=q.n('ShaderNodeOutputMaterial',{0:e.outputs[0]})
    IDS.setdefault(idn or name,len(IDS)+1)
    q.n('ShaderNodeOutputAOV',{'Value':float(IDS[idn or name])},aov_name='pid');q.n('ShaderNodeOutputAOV',{'Color':geo.outputs['Normal']},aov_name='nrm')
    return m
def setup(w,h,spp=8,bg=(.62,.66,.74)):
    s=bpy.context.scene;r=s.render;r.engine='CYCLES';s.cycles.samples=spp;s.cycles.use_denoising=False;s.cycles.use_adaptive_sampling=False;s.cycles.max_bounces=0;s.cycles.transparent_max_bounces=16;s.cycles.pixel_filter_type='BOX';s.cycles.filter_width=1.
    r.resolution_x=w;r.resolution_y=h;r.resolution_percentage=100;r.film_transparent=True;s.view_settings.view_transform='Standard'
    vl=s.view_layers[0];vl.use_pass_z=True
    for n,t in (('pid','VALUE'),('nrm','COLOR')):
        if n not in vl.aovs: a=vl.aovs.add();a.name=n;a.type=t
    r.image_settings.media_type='MULTI_LAYER_IMAGE';r.image_settings.file_format='OPEN_EXR_MULTILAYER';r.image_settings.color_depth='32';return s
def camera(loc,look,lens=70,roll=0):
    s=bpy.context.scene;c=s.camera
    if not c: c=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));s.collection.objects.link(c);s.camera=c
    c.location=loc;c.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler();c.data.lens=lens;c.data.sensor_fit='VERTICAL';c.data.sensor_height=36;c.data.clip_start=.02;return c
