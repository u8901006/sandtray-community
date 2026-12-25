"""OPT-01: the room around the tray, made in Blender (project-built; no third-party mesh or texture).
blender -b --factory-startup -P tools/blender/tray_room_v1.py -- <outdir>
Writes room.hdr (equirect light probe of a therapy room, rendered with Cycles), and tileable wood / table / sand maps."""
import bpy,sys,math,os
import numpy as np
out=sys.argv[sys.argv.index('--')+1];os.makedirs(out,exist_ok=True)
rng=np.random.default_rng(20261222)

# ---------- light probe ----------
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete()
def mat(name,color,rough=.8,emit=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=rough
    if emit:b.inputs['Emission Color'].default_value=(*color,1);b.inputs['Emission Strength'].default_value=emit
    return m
def box(name,loc,size,m):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.scale=size;o.data.materials.append(m);return o
wall=mat('wall',(.78,.72,.62));floor=mat('floor',(.36,.21,.11),.45);ceil=mat('ceil',(.86,.84,.80));oak=mat('oak',(.48,.29,.15),.5)
day=mat('day',(.82,.92,1.0),1,14);lamp=mat('lamp',(1.0,.72,.42),1,16);sage=mat('sage',(.28,.38,.30));frame=mat('frame',(.9,.88,.84),.4);dark=mat('dark',(.12,.10,.09))
W,D,H=7,6,2.9
box('floor',(0,0,-.05),(W,D,.1),floor);box('ceil',(0,0,H+.05),(W,D,.1),ceil)
box('n',(0,D/2,H/2),(W,.1,H),wall);box('s',(0,-D/2,H/2),(W,.1,H),wall);box('e',(W/2,0,H/2),(.1,D,H),wall);box('w',(-W/2,0,H/2),(.1,D,H),wall)
# A wide window (three tall panes with bars) to the front right and a second, smaller one on the left: long clean highlights.
for k in range(3):
    box(f'pane{k}',(3.42,-1.7+k*1.25,1.55),(.02,1.1,1.75),day)
    box(f'bar{k}',(3.39,-1.7+k*1.25,1.55),(.03,.045,1.75),frame);box(f'rail{k}',(3.39,-1.7+k*1.25,1.75),(.03,1.1,.045),frame)
box('paneL',(-2.1,2.92,1.6),(1.1,.02,1.3),day);box('barL',(-2.1,2.89,1.6),(.045,.03,1.3),frame)
# Toy shelves, a sofa, a floor lamp and a pendant: dark and coloured shapes give reflections something to hold.
for y in (.5,1.0,1.5,2.0):box(f'shelf{y}',(.7,2.75,y),(2.8,.35,.04),oak)
palette=[(.65,.22,.16),(.85,.62,.22),(.20,.42,.42),(.30,.45,.26),(.80,.76,.66),(.35,.28,.45)]
toys=[mat(f'toy{i}',c,.55) for i,c in enumerate(palette)]
for y in (.5,1.0,1.5,2.0):
    x=-.6
    while x<2.0:
        s=rng.uniform(.10,.24);h=rng.uniform(.14,.34);box('toy',(x,2.72,y+.02+h/2),(s*.8,.18,h),toys[rng.integers(6)]);x+=s+rng.uniform(.02,.09)
box('sofa',(-2.6,-1.2,.3),(1.0,2.2,.55),sage);box('back',(-3.0,-1.2,.7),(.25,2.2,.7),sage);box('door',(1.6,-2.93,1.05),(.95,.04,2.1),oak)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.2,location=(-2.9,1.6,1.65));bpy.context.object.data.materials.append(lamp);box('pole',(-2.9,1.6,.75),(.03,.03,1.5),dark)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.17,location=(.4,.5,2.45));bpy.context.object.data.materials.append(lamp)
box('table',(0,0,.68),(1.9,1.0,.04),oak)
cam=bpy.data.cameras.new('probe');co=bpy.data.objects.new('probe',cam);bpy.context.collection.objects.link(co);co.location=(0,0,.95);co.rotation_euler=(math.pi/2,0,0)
cam.type='PANO';cam.panorama_type='EQUIRECTANGULAR'
s=bpy.context.scene;s.camera=co;s.render.engine='CYCLES';s.cycles.samples=192;s.cycles.use_denoising=True;s.cycles.max_bounces=8;s.cycles.sample_clamp_indirect=6
s.world=bpy.data.worlds.new('w');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[1].default_value=0
s.render.resolution_x=512;s.render.resolution_y=256;s.render.resolution_percentage=100
s.render.image_settings.file_format='HDR';s.render.filepath=os.path.join(out,'room.hdr');bpy.ops.render.render(write_still=True)
s.render.image_settings.file_format='PNG';bpy.data.images['Render Result'].save_render(os.path.join(out,'room-preview.png'))

# ---------- tileable maps (periodic, so no seams) ----------
def noise(n,fx,fy,seed):
    """periodic value noise with fx by fy cells per tile"""
    g=np.random.default_rng(seed).random((fy,fx));y,x=np.mgrid[0:n,0:n]/n;x=x*fx;y=y*fy
    i=x.astype(int);j=y.astype(int);u=x-i;v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v)
    a=g[j%fy,i%fx];b=g[j%fy,(i+1)%fx];c=g[(j+1)%fy,i%fx];d=g[(j+1)%fy,(i+1)%fx]
    return (a*(1-u)+b*u)*(1-v)+(c*(1-u)+d*u)*v
def fbm(n,fx,fy,octaves,seed):
    t=0;a=.5;w=0
    for o in range(octaves):t=t+a*noise(n,fx<<o,fy<<o,seed+o);w+=a;a*=.5
    return t/w
def sample(img,x,y):
    n=img.shape[0];x=np.mod(x,1)*n;y=np.mod(y,1)*n;i=x.astype(int);j=y.astype(int);u=x-i;v=y-j
    return (img[j%n,i%n]*(1-u)+img[j%n,(i+1)%n]*u)*(1-v)+(img[(j+1)%n,i%n]*(1-u)+img[(j+1)%n,(i+1)%n]*u)*v
def normal(h,k):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*k;dy=(np.roll(h,-1,0)-np.roll(h,1,0))*k;l=np.sqrt(dx*dx+dy*dy+1)
    return np.stack([.5-dx/l/2,.5+dy/l/2,.5+.5/l],-1)
def save(name,a,quality=88):
    a=np.clip(a,0,1)
    if a.ndim==2:a=np.repeat(a[...,None],3,-1)
    n=a.shape[0];im=bpy.data.images.new(name,n,n,alpha=False);im.colorspace_settings.name='Non-Color'
    px=np.ones((n,n,4),np.float32);px[...,:3]=a[::-1];im.pixels.foreach_set(px.ravel())
    s.view_settings.view_transform='Raw';s.render.image_settings.file_format='WEBP';s.render.image_settings.quality=quality;s.render.image_settings.color_mode='RGB'
    p=os.path.join(out,name+'.webp');im.save_render(p,scene=s);print('MAP',name,os.path.getsize(p))
mix=lambda a,b,t:np.asarray(a)*(1-t[...,None])+np.asarray(b)*t[...,None]
n=1024;yy,xx=np.mgrid[0:n,0:n]/n
def wood(seed,light,mid,deep,rings):
    """grain runs along x; growth rings bend round a few knots; pores are fine dashes along the grain"""
    warp=fbm(n,2,3,4,seed)-.5;v=yy+warp*.11
    for kx,ky,r in ((.23,.31,.05),(.71,.78,.038)):
        dx=(xx-kx+.5)%1-.5;dy=(yy-ky+.5)%1-.5;v=v+.035*np.exp(-(dx*dx/(r*r*6)+dy*dy/(r*r)))*np.sign(dy+1e-9)
    ring=.5+.5*np.sin(2*np.pi*(rings*v+1.6*fbm(n,2,6,3,seed+20)));ring=ring**1.7
    streak=fbm(n,3,96,3,seed+40);pore=np.clip((noise(n,40,400,seed+60)-.80)*5,0,1)*(.35+.65*ring);tone=fbm(n,2,5,3,seed+80)
    c=mix(light,mid,np.clip(ring*.75+streak*.35-.12,0,1));c=mix(c,deep,np.clip(pore*.55+(tone-.5)*.35+.06,0,1))
    h=-.35*pore-.10*ring+.10*streak
    return c,h,np.clip(.52+.20*ring+.18*pore-.10*(streak-.5),0,1)
c,h,r=wood(11,(.66,.43,.25),(.50,.29,.15),(.27,.14,.07),7);save('tray-wood',c);save('tray-wood-n',normal(h,2.2),90);save('tray-wood-r',r,80)
c,h,r=wood(97,(.80,.68,.52),(.70,.56,.40),(.48,.35,.23),5)
# table: six planks per tile, each a shifted cut of the same board, with a shallow groove between them
planks=6;p=np.floor(yy*planks).astype(int);local=yy*planks-p;shift=np.random.default_rng(5).random((planks,2));edge=np.minimum(local,1-local)
tx=xx+shift[p,0];ty=yy*.55+shift[p,1];groove=np.clip(1-edge/.012,0,1);tint=(1+(np.random.default_rng(6).random(planks)-.5)*.10)[p]
c=np.stack([sample(c[...,k],tx,ty) for k in range(3)],-1)*tint[...,None]*(1-.45*groove[...,None]);h2=sample(h,tx,ty)-1.1*groove
save('table',c);save('table-n',normal(h2,1.6),90);save('table-r',np.clip(sample(r,tx,ty)+.12+.3*groove,0,1),80)
# sand: grains (two sizes), soft drifts, faint wind ripples; a few dark and pale grains so it reads as sand up close
grain=rng.random((n,n));g2=noise(n,512,512,301);drift=fbm(n,4,4,4,310);rip=.5+.5*np.sin(2*np.pi*(5*yy+.55*np.sin(2*np.pi*xx)*.5+.9*(fbm(n,2,2,3,330)-.5)))
h=.30*grain+.55*g2+.9*drift+.85*rip
c=mix((.905,.835,.700),(.780,.690,.545),np.clip(.35*g2+.35*drift+.18*(1-rip),0,1));speck=rng.random((n,n))
c=np.where((speck<.012)[...,None],c*.72,c);c=np.where((speck>.988)[...,None],np.minimum(c*1.14,1),c)
# the emotion spray divides by the sand texture's average (#d2c2a1, sandtray-surface SAND_AVERAGE): keep that average exactly
c=c*(np.array([210,194,161])/255/c.reshape(-1,3).mean(0));print('SAND_MEAN',c.reshape(-1,3).mean(0));save('sand',c,86);save('sand-n',normal(h,.9),88)
