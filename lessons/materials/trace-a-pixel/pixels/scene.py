from pathlib import Path
import bpy as b, math, os,sys
from mathutils import Vector, Quaternion
from math import sin,cos,pi,atan2,sqrt,radians as R
args=sys.argv[sys.argv.index('--')+1:]
# Script intended only for a fresh Blender process in background mode.
if not b.app.background:
    raise RuntimeError("Use Blender --background --factory-startup.")
if len(args)!=1 or args[0] not in [p+k for p in ('','base-','rough-') for k in ('badge-on','badge-off','matte-on','fake-off','plain-on')]:
    raise RuntimeError("Example: blender --background --factory-startup --python scene.py -- base-badge-on")
siz=1152
outputs=args
samples=8 if args[0].startswith(('base-','rough-')) else 116
dst=Path(__file__).resolve().parent/'new_renders'
dst.mkdir(exist_ok=True)
if (dst/(args[0]+'.png')).exists(): raise FileExistsError('Output exists. Move the old render first.')
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
s.cycles.samples=samples
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.027
s.cycles.adaptive_min_samples=12
s.cycles.use_denoising=False
s.cycles.max_bounces=5
s.cycles.diffuse_bounces=2
s.cycles.glossy_bounces=3
s.cycles.seed=42
s.render.resolution_x=siz
s.render.resolution_y=round(siz*0.60)
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.color_depth='8'
s.render.film_transparent=False
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=b.data.worlds.new('Studio')
s.world.use_nodes=True
s.world.node_tree.nodes.get("Background").inputs["Color"].default_value=(.59,.65,.81,1)
s.world.node_tree.nodes.get("Background").inputs["Strength"].default_value=.36

def mat(name,color,rough=.3,metal=0,ior=1.5):
    m=b.data.materials.new(name); m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['IOR'].default_value=ior
    return m
red=mat('Body enamel',(.66,.009,.015),.14,0,1.54)
interior=mat('Glass',(.012,.026,.038),.12,.14,1.55)
metal=mat('Satin chrome',(.70,.77,.79),.23,.94)
rubber=mat('Tire',(.014,.016,.019),.51,0)
black=mat('Trim',(.005,.006,.007),.37,0)
base=mat('Warm porcelain',(.92,.847,.67),.22,0)
rim=mat('Machined wheel',(.71,.66,.55),.27,.68)
bezel=mat('Brass',(.59,.27,.054),.26,.71)
lamp=mat('Headlamps',(.93,.81,.54),.16,.09)
lamp.node_tree.nodes.get('Principled BSDF').inputs['Emission Color'].default_value=(1,.82,.52,1)
lamp.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=1.8
orange=mat('Orange',(.90,.16,.006),.16,.36)
tail=mat('Tail lamp',(.36,.004,.002),.17,.28)
floor=mat('Stage',(.57,.555,.50),.73)
def assign(obj,m,sm=True):
    if m:obj.data.materials.append(m)
    if hasattr(obj.data,'polygons'):
        for f in obj.data.polygons:f.use_smooth=sm
    return obj
def sphere(name,p,sc,m):
    b.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,location=p)
    o=b.context.object; o.scale=sc; o.name=name;return assign(o,m)
def cube(name,p,sc,m,bev=.0):
    b.ops.mesh.primitive_cube_add(size=1,location=p)
    o=b.context.object;o.name=name;o.dimensions=sc
    b.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bev:
        q=o.modifiers.new('edge','BEVEL');q.segments=6;q.width=bev;q.harden_normals=True
        q=o.modifiers.new('weighted','WEIGHTED_NORMAL')
    return assign(o,m,False)
def mesh(name,verts,faces,m,sub=0):
    me=b.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    o=b.data.objects.new(name,me);s.collection.objects.link(o)
    if sub:
        md=o.modifiers.new('Fit','SUBSURF');md.levels=sub;md.render_levels=sub
    return assign(o,m)
def path(name,points,r,m,cyc=False):
    cu=b.data.curves.new(name,'CURVE');cu.dimensions='3D'
    cu.bevel_depth=r;cu.bevel_resolution=4;cu.resolution_u=10;cu.use_fill_caps=True
    part=cu.splines.new('POLY');part.points.add(len(points)-1)
    for v,p in zip(part.points,points):v.co=(*p,1)
    part.use_cyclic_u=cyc
    ob=b.data.objects.new(name,cu);s.collection.objects.link(ob);return assign(ob,m)
def cyl(name,ctr,rad,d,m,n=(0,1,0),be=0):
    b.ops.mesh.primitive_cylinder_add(vertices=72,radius=rad,depth=d,location=ctr)
    ob=b.context.object;ob.name=name
    ob.rotation_mode='QUATERNION';ob.rotation_quaternion=Vector(n).to_track_quat('Z','Y')
    for f in ob.data.polygons:f.use_smooth=(len(f.vertices)==4)
    ob.data.materials.append(m)
    if be:
        q=ob.modifiers.new('edge','BEVEL');q.width=be;q.segments=5;q.harden_normals=True
        q=ob.modifiers.new('weighted','WEIGHTED_NORMAL')
    return ob
def torus(name,p,major,minor,m,n=(0,1,0)):
    b.ops.mesh.primitive_torus_add(major_segments=68,minor_segments=14,major_radius=major,minor_radius=minor,location=p)
    ob=b.context.object;ob.name=name
    ob.rotation_mode='QUATERNION';ob.rotation_quaternion=Vector(n).to_track_quat('Z','Y')
    return assign(ob,m)
def powr(x,k):return abs(x)**k*(1 if x>=0 else -1)
def loft(rings,m,name,sub=2):
    n=len(rings[0]);v=sum(rings,[]);faces=[]
    for j in range(len(rings)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n
            faces.append((a,b,b+n,a+n))
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple(range(len(v)-n,len(v))))
    return mesh(name,v,faces,m,sub)
def bc_ring(x,w,low,high,k=.58):
    return [(x,w*powr(cos(a),k),(high+low)*.5+(high-low)*.5*powr(sin(a),k)) for a in [i*pi/32 for i in range(64)]]
def cab_ring(z,x0,x1,w,k=.42):
    return [((x0+x1)*.5+(x1-x0)*.5*powr(cos(a),k),w*powr(sin(a),k),z) for a in [i*pi/48 for i in range(96)]]
def cab(data,m,name,sub=2):return loft([cab_ring(*q) for q in data],m,name,sub)
cube('chassis',(0,0,.417),(3.55,1.82,.27),black,.115)
data=[(-2.01,.33,.55,.855),(-1.995,.7,.412,.971),(-1.912,.955,.327,1.088),(-1.747,1.026,.30,1.166),(-1.37,1.061,.294,1.214),(-.932,1.051,.294,1.226),(-.33,1.008,.294,1.215),(.2,1.005,.294,1.199),(.72,1.04,.297,1.224),(1.21,1.082,.292,1.271),(1.655,1.069,.297,1.278),(1.893,.969,.331,1.201),(1.955,.74,.405,1.092),(1.972,.34,.571,1.004)]
body=loft([bc_ring(*q) for q in data],red,'Coachwork',2)
cab([(1.123,-.915,1.655,.90),(1.205,-.83,1.635,.90),(1.488,-.62,1.50,.873),(1.811,-.365,1.291,.798),(1.886,-.27,1.19,.771)],interior,'Window glass')
cab([(1.151,-.89,1.668,.914),(1.167,-.916,1.674,.921),(1.19,-.884,1.661,.918),(1.201,-.869,1.652,.91)],metal,'Chromed window line')
cab([(1.809,-.379,1.294,.804),(1.828,-.407,1.307,.824),(1.919,-.315,1.25,.807),(1.975,-.153,1.104,.695),(2.007,.04,.91,.49),(2.011,.29,.67,.23)],red,'Roof',2)
for j in (1,-1):
    lines=[(1.159,-.849,1.66,.91),(1.31,-.752,1.59,.89),(1.54,-.571,1.47,.862),(1.745,-.414,1.334,.812),(1.872,-.316,1.242,.799)]
    for i,r in [(39,.046),(9,.075),(20,.024)]:
        pts=[cab_ring(*t)[i] for t in lines];pts=[(px,py*j,z) for px,py,z in pts];path('Window pillars',pts,r,red if i!=20 else black)
    path('Rocker trim',[(-1.22,j*.946,.406),(-.43,j*.932,.392),(.53,j*.934,.392),(1.17,j*.937,.396)],.023,metal)
    cube('Door grip',(.544,j*.993,.983),(.27,.055,.056),metal,.026)
    path('Mirror stem',[(-.555,j*.85,1.225),(-.6,j*1.058,1.33)],.031,black)
    sphere('Mirror casing',(-.568,j*1.09,1.352),(.096,.143,.081),red)
    sphere('Mirror',(-.52,j*1.092,1.352),(.058,.132,.068),metal)
    for xx in (-1.249,1.246):
        pos=(xx,j*1.017,.501)
        cyl('Wheel well',(xx,j*.972,.535),.538,.186,black,(0,1,0),.067)
        cyl('Tire',pos,.50,.455,rubber,(0,1,0),.118)
        for dy in [-.079,-.032,.032,.079]:torus('Groove',(xx,j*1.017+dy,.501),.497,.004,black)
        torus('Tire trim',(xx,j*1.238,.501),.411,.006,black)
        torus('Tire trim',(xx,j*1.244,.501),.362,.005,rubber)
        cyl('Rim',(xx,j*1.237,.501),.33,.036,rim,(0,1,0),.012)
        torus('Trim ring',(xx,j*1.256,.501),.304,.022,metal)
        cyl('Ceramic wheel',(xx,j*1.256,.501),.283,.031,base,(0,1,0),.01)
        for i in range(12):
            a=i*pi/6;cyl('Air vent',(xx+.228*cos(a),j*1.273,.501+.228*sin(a)),.026,.007,black)
        cyl('Center hub',(xx,j*1.274,.501),.169,.055,metal,(0,1,0),.019)
        cyl('Center cap',(xx,j*1.305,.501),.112,.013,black,(0,1,0),.004)
        cyl('Emblem',(xx,j*1.316,.501),.055,.017,bezel,(0,1,0),.006)
    # lenses
    normal=Vector((-1,j*.26,.31)).normalized();v=Vector((-1.86,j*.681,.90))
    for name,off,rr,dep,mm in [('housing',0,.227,.116,red),('black edge',.064,.211,.036,black),('chrome',.086,.198,.036,metal),('gold',.105,.175,.023,bezel),('light',.125,.158,.047,lamp)]:
        cyl(name,v+normal*off,rr,dep,mm,normal,.01)
    torus('Lamp ring',v+normal*.148,.135,.008,base,normal)
    cyl('Signal',(-1.964,j*.675,.601),.054,.062,orange,(-1,j*.25,.03),.014)
    cyl('Stop',(1.904,j*.735,.832),.107,.14,tail,(1,j*.2,.01),.028)
    sphere('Stop lens',(1.966,j*.751,.834),(.047,.100,.100),tail)
cube('Grille',(-1.984,0,.708),(.1,.88,.208),black,.06)
for z in [.656,.704,.752]:
    cube('Grille bar',(-2.037,0,z),(.014,.773,.012),metal,.005)
path('Bumper',[(-1.82-.23*cos(t),.924*sin(t),.496+.012*cos(2*t)) for t in [i*pi/56 for i in range(-26,27)]],.053,metal)
for y in (-.45,.45):cube('Bumper stop',(-2.028,y,.503),(.11,.061,.149),rubber,.029)
b.ops.mesh.primitive_plane_add(size=200,location=(0,0,.0));assign(b.context.object,floor,False)
def light(name,p,where,power,sc,color=(1,1,1),roll=0):
    li=b.data.lights.new(name,'AREA');li.energy=power;li.shape='RECTANGLE';li.size=sc[0];li.size_y=sc[1];li.color=color
    ob=b.data.objects.new(name,li);s.collection.objects.link(ob);ob.location=p
    ob.rotation_euler=((Vector(where)-Vector(p)).to_track_quat('-Z','Y') @ Quaternion((0,0,1),R(roll))).to_euler()
    return ob
light('Front softbox',(-4.5,-3.2,5.4),(0,0,0),340,(4.3,3.8),(1,.914,.80))
light('Back ribbon',(1.85,4.6,3.9),(-1.25,0,1.2),325,(4.35,.43),(.925,.958,1))
light('Large bounce',(4.5,-2,5.4),(1,0,1.2),285,(2.6,2.9),(.76,.865,1))
light('Hood highlight',(-2.95,4.1,4.8),(-1.35,0,1.2),285,(3.47,.72),(1,.995,.956),-16)
light('Lower reflection',(-4.8,1.9,1.7),(-1.35,0,1.2),78,(.55,2.8),(1,.958,.89))
cam=b.data.cameras.new('Hero');c=b.data.objects.new('Hero',cam);s.collection.objects.link(c);s.camera=c
c.location=(-6.25,-7.5,4.55);c.rotation_euler=(Vector((-.035,0,.736))-c.location).to_track_quat('-Z','Y').to_euler()
cam.lens=64.8;cam.clip_start=.01
from bpy_extras.object_utils import world_to_camera_view
basepath=Path(__file__).resolve().parents[1]/'images'
b.context.view_layer.update()
uv=body.data.uv_layers.new(name='FixedHoodProjection')
for loop in body.data.loops:
    v=body.matrix_world @ body.data.vertices[loop.vertex_index].co
    p=world_to_camera_view(s,c,v)
    uv.data[loop.index].uv=((p.x*1152-217)/258, (p.y*691-(691-353))/62)
def with_texture(badge,paint):
    m=red.copy()
    m.name='BodyFinish'
    net=m.node_tree; nodes=net.nodes
    bs=nodes['Principled BSDF']
    inp=bs.inputs['Base Color']
    rgb=nodes.new('ShaderNodeRGB')
    rgb.outputs[0].default_value=(.61,.006,.011,1)
    last=rgb.outputs[0]
    def point(output,input):net.links.new(output,input)
    coord=nodes.new('ShaderNodeTexCoord')
    def scaleoff(pin,scale,offset):
        n=nodes.new('ShaderNodeMath');n.operation='MULTIPLY_ADD';n.inputs[1].default_value=scale;n.inputs[2].default_value=offset
        point(pin,n.inputs[0]);return n.outputs[0]
    def stamp(name,uv,back):
        t=nodes.new('ShaderNodeTexImage')
        t.image=b.data.images.load(str(basepath/name),check_existing=True)
        t.extension='CLIP'
        point(uv,t.inputs['Vector'])
        mix=nodes.new('ShaderNodeMixRGB')
        point(t.outputs['Alpha'],mix.inputs[0]);point(back,mix.inputs[1]);point(t.outputs['Color'],mix.inputs[2])
        return mix.outputs[0]
    if badge:
        sep=nodes.new('ShaderNodeSeparateXYZ');point(coord.outputs['Object'],sep.inputs[0])
        combine=nodes.new('ShaderNodeCombineXYZ')
        point(scaleoff(sep.outputs[0],1/.565,.5-.035/.565),combine.inputs[0])
        point(scaleoff(sep.outputs[2],1/.565,.5-.768/.565),combine.inputs[1])
        last=stamp('T_07.png',combine.outputs[0],last)
    if paint: last=stamp('T_WhiteMark.png',coord.outputs['UV'],last)
    point(last,inp)
    return m
def render(k):
    on=not k.endswith('-off')
    badge=not k.startswith('plain')
    fake=k.startswith('fake')
    rough=.70 if 'matte' in k else .10
    b.data.lights['Back ribbon'].energy=325 if on else 0
    bs=red.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=(.61,.006,.011,1)
    bs.inputs['Roughness'].default_value=rough
    body.data.materials[0]=with_texture(badge,fake) if badge or fake else red
    print("TRIAL",k,"Light",b.data.lights['Back ribbon'].energy,"Roughness",rough,"Textures",[n.image.name for n in body.data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE'])
    s.render.filepath=str(dst/(k+'.png'));b.ops.render.render(write_still=True)


b.context.view_layer.update()
def get_uv(x,y):
    frame=cam.view_frame(scene=s)
    u=(x+.5)/1152
    v=(y+.5)/691
    target=(frame[3]*(1-u)+frame[0]*u)*(1-v)+(frame[2]*(1-u)+frame[1]*u)*v
    dv=(c.matrix_world.to_quaternion()@target).normalized()
    hit,world,norm,i,obj,mtx=s.ray_cast(b.context.evaluated_depsgraph_get(),c.location,dv)
    pos=mtx.inverted()@world
    uv=((pos.x-.035)/.565+.5,.5-(pos.z-.768)/.565)
    return dict(pt=[x,y],mesh=obj.name,uv=list(uv),texel=[math.floor(t*512) for t in uv],norm=list(norm))
measure=[get_uv(x,y) for x,y in [(345,320),(724,356),(706,382),(689,362),(658,416),(703,399),(714,381),(754,372),(739,370),(750,410),(721,388)]]
print('Pixels P, Q, R',measure[:3])


if samples==116:
    render(outputs[0])
else:
    typ,style,light=outputs[0].split('-')
    b.data.lights['Back ribbon'].energy=0 if light=='off' else 325
    bs=red.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=(.61,.006,.011,1)
    bs.inputs['Roughness'].default_value=.70 if style=='matte' else .10
    body.data.materials[0]=with_texture(True,style=='fake') if style!='plain' else red
    for material in b.data.materials:
        if not material.use_nodes or 'Principled BSDF' not in material.node_tree.nodes:continue
        nt=material.node_tree
        slot=nt.nodes['Principled BSDF'].inputs['Base Color' if typ=='base' else 'Roughness']
        output=nt.nodes['Material Output']
        em=nt.nodes.new('ShaderNodeEmission')
        if slot.is_linked:nt.links.new(slot.links[0].from_socket,em.inputs[0])
        else:
            val=slot.default_value
            em.inputs[0].default_value=(val,val,val,1) if typ!='base' else val
        nt.links.new(em.outputs[0],output.inputs['Surface'])
    s.cycles.max_bounces=0
    s.cycles.use_adaptive_sampling=False
    s.render.dither_intensity=0
    s.view_settings.look='None'
    s.view_settings.view_transform='Standard' if typ=='base' else 'Raw'
    s.render.filepath=str(dst/(outputs[0]+'.png'))
    b.ops.render.render(write_still=True)
