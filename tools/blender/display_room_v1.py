"""DISPLAY-01: the object display room, made in Blender (project-built; no third-party mesh or texture).
blender -b --factory-startup -P tools/blender/display_room_v1.py -- <outdir> <layout.json> [preview|full] [samples]
Three oak cabinets of 3 x 4 niches in a quiet room: a curtained window on the left, an arch to the sandtray room on the right.
Writes room.glb (UV0 = metric wood/linen UV, UV1 = light map UV), light-cabinet.webp / light-room.webp (baked irradiance, sRGB curve,
divided by LIGHT_SCALE), room.hdr (light probe for the objects), oak/linen maps, garden.webp (the blurred view) and layout.json
(where every niche stands, in three.js axes). `preview` only renders preview.png."""
import bpy,sys,math,os,json,random
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
args=sys.argv[sys.argv.index('--')+1:];out,layout_path=os.path.abspath(args[0]),os.path.abspath(args[1]);mode=args[2] if len(args)>2 else 'full';samples=int(args[3]) if len(args)>3 else 128
os.makedirs(out,exist_ok=True);random.seed(1224)
COLS,ROWS,NW,NH,POST,RAIL,DEPTH,BASE=3,4,.42,.42,.045,.095,.36,.54   # niche size, uprights, shelf fronts (room for a name card), drawers
BW=COLS*NW+(COLS+1)*POST;TOP=BASE+ROWS*(NH+RAIL)+.03;FRONT=3.2;TURN=math.radians(26);CEIL=3.14;WALL=3.0;LIGHT_SCALE=4.0
s=bpy.context.scene
for o in list(bpy.data.objects):bpy.data.objects.remove(o)

# ---------- mesh collector ----------
class Part:
    def __init__(self):self.v=[];self.f=[];self.uv=[];self.m=[];self.smooth=[]
parts={'cabinet':Part(),'room':Part()}
MATS={'oak':((.63,.49,.34),.48),'oak-dark':((.23,.15,.09),.6),'linen':((.52,.53,.47),.95),'brass':((.72,.52,.26),.3),'plaster':((.60,.635,.545),.95),'ceiling':((.85,.82,.77),.95),
 'floor':((.40,.285,.185),.5),'rug':((.71,.66,.57),1),'curtain':((.88,.85,.78),1),'frame':((.80,.76,.69),.5),'leaf':((.13,.23,.10),.55),'stem':((.28,.20,.12),.8),'clay':((.62,.40,.28),.85),
 'glaze':((.47,.55,.50),.35),'cream':((.83,.77,.67),.5),'ink':((.16,.18,.17),.45),'cushion':((.44,.50,.42),1),'wicker':((.55,.39,.22),.8),'sand':((.80,.69,.52),1),'tray-blue':((.16,.36,.52),.6),
 'garden':((1,1,1),1),'lantern':((1,.80,.55),1)}
NAMES=list(MATS);EMIT={'garden':5.5,'lantern':7.0}
def face(part,mat,pts,uvs,smooth=False):
    p=parts[part];n=len(p.v);p.v+=[tuple(q) for q in pts];p.f.append(tuple(range(n,n+len(pts))));p.uv+=[tuple(u) for u in uvs];p.m.append(NAMES.index(mat));p.smooth.append(smooth)
def grid(part,mat,rows,uvs,smooth=True,closed=False):
    """rows of points with shared vertices, so normals are smooth across the surface"""
    p=parts[part];n=len(p.v);c=len(rows[0])
    for r in rows:p.v+=[tuple(q) for q in r]
    for i in range(len(rows)-1):
        for j in range(c-1):
            a=n+i*c+j;p.f.append((a,a+1,a+c+1,a+c));p.uv+=[uvs[i][j],uvs[i][j+1],uvs[i+1][j+1],uvs[i+1][j]];p.m.append(NAMES.index(mat));p.smooth.append(smooth)
def quad(part,mat,a,b,c,d,vertical=False,scale=1):
    a,b,c,d=map(Vector,(a,b,c,d));w=(b-a).length*scale;h=(d-a).length*scale;x,y=random.random(),random.random()
    uv=[(x,y),(x+w,y),(x+w,y+h),(x,y+h)];face(part,mat,(a,b,c,d),[(q,p) for p,q in uv] if vertical else uv)
class Frame:
    """local axes: x along the wall (as seen by the viewer), y into the wall, z up"""
    def __init__(self,x,y,turn):self.o=Vector((x,y,0));self.x=Vector((math.cos(turn),-math.sin(turn),0));self.y=Vector((math.sin(turn),math.cos(turn),0))
    def __call__(self,x,y,z):return self.o+self.x*x+self.y*y+Vector((0,0,z))
W=Frame(0,0,0)
def box(part,mat,fr,x0,x1,y0,y1,z0,z1,faces='fblrtu',bevel=0):
    """f front (towards the viewer), b back, l r sides, t top, u underside; bevel softens the front edges"""
    b=bevel;P=fr
    if 'f' in faces:quad(part,mat,P(x0+b,y0,z0+b),P(x1-b,y0,z0+b),P(x1-b,y0,z1-b),P(x0+b,y0,z1-b),(z1-z0)>(x1-x0))
    if b:
        quad(part,mat,P(x0,y0+b,z1),P(x0+b,y0,z1-b),P(x1-b,y0,z1-b),P(x1,y0+b,z1));quad(part,mat,P(x0,y0+b,z0),P(x1,y0+b,z0),P(x1-b,y0,z0+b),P(x0+b,y0,z0+b))
        quad(part,mat,P(x0,y0+b,z0),P(x0+b,y0,z0+b),P(x0+b,y0,z1-b),P(x0,y0+b,z1));quad(part,mat,P(x1-b,y0,z0+b),P(x1,y0+b,z0),P(x1,y0+b,z1),P(x1-b,y0,z1-b))
    if 'b' in faces:quad(part,mat,P(x1,y1,z0),P(x0,y1,z0),P(x0,y1,z1),P(x1,y1,z1))
    if 'l' in faces:quad(part,mat,P(x0,y1,z0),P(x0,y0+b,z0),P(x0,y0+b,z1),P(x0,y1,z1),True)
    if 'r' in faces:quad(part,mat,P(x1,y0+b,z0),P(x1,y1,z0),P(x1,y1,z1),P(x1,y0+b,z1),True)
    if 't' in faces:quad(part,mat,P(x0,y0+b,z1),P(x1,y0+b,z1),P(x1,y1,z1),P(x0,y1,z1))
    if 'u' in faces:quad(part,mat,P(x0,y1,z0),P(x1,y1,z0),P(x1,y0+b,z0),P(x0,y0+b,z0))
def outline(x0,x1,z0,z1,r_top,r_bottom,seg=7):
    """counter-clockwise rounded opening, seen from the viewer"""
    pts=[]
    for cx,cz,r,a in ((x1-r_bottom,z0+r_bottom,r_bottom,-90),(x1-r_top,z1-r_top,r_top,0),(x0+r_top,z1-r_top,r_top,90),(x0+r_bottom,z0+r_bottom,r_bottom,180)):
        k=seg if r>.02 else 3
        for i in range(k+1):t=math.radians(a+90*i/k);pts.append((cx+r*math.cos(t),cz+r*math.sin(t)))
    return pts
def plate(part,mat,fr,y,rect,hole,vertical=False,origin=None):
    """a flat front with one opening"""
    x0,x1,z0,z1=rect;outer=[(x0,z0),(x1,z0),(x1,z1),(x0,z1)];flat=outer+hole;ox,oz=origin or (random.random(),random.random())
    for tri in tessellate_polygon([[Vector((a,b,0)) for a,b in outer],[Vector((a,b,0)) for a,b in hole]]):
        q=[flat[i] for i in tri];area=(q[1][0]-q[0][0])*(q[2][1]-q[0][1])-(q[2][0]-q[0][0])*(q[1][1]-q[0][1])
        if abs(area)<1e-9:continue
        if area<0:q=q[::-1]
        face(part,mat,[fr(a,y,b) for a,b in q],[(b+oz,a+ox) if vertical else (a+ox,b+oz) for a,b in q])
def opening(part,mat,fr,ring,y0,y1,bevel=.006,back=None):
    """the soft edge, the inside faces and (optionally) the back of an opening"""
    cx=sum(p[0] for p in ring)/len(ring);cz=sum(p[1] for p in ring)/len(ring);loop=ring+ring[:1]
    def inset(d):
        lo=min(p[0] for p in ring),min(p[1] for p in ring);hi=max(p[0] for p in ring),max(p[1] for p in ring);kx=1-2*d/(hi[0]-lo[0]);kz=1-2*d/(hi[1]-lo[1]);mx=(lo[0]+hi[0])/2;mz=(lo[1]+hi[1])/2
        return [(mx+(x-mx)*kx,mz+(z-mz)*kz) for x,z in loop]
    inner=inset(bevel);run=[0]
    for a,b in zip(inner,inner[1:]):run.append(run[-1]+math.hypot(b[0]-a[0],b[1]-a[1]))
    o=random.random()
    grid(part,mat,[[fr(x,y0,z) for x,z in loop],[fr(x,y0+bevel,z) for x,z in inner]],[[(o+r,o) for r in run],[(o+r,o+bevel) for r in run]])
    grid(part,mat,[[fr(x,y0+bevel,z) for x,z in inner],[fr(x,y1,z) for x,z in inner]],[[(o,o+r) for r in run],[(o+y1-y0,o+r) for r in run]])
    if back:face(part,back,[fr(x,y1,z) for x,z in inner[:-1]],[(o+x,o+z) for x,z in inner[:-1]])
def lathe(part,mat,centre,profile,seg=28,scale=1):
    rows=[];uvs=[]
    for i,(r,z) in enumerate(profile):
        rows.append([Vector(centre)+Vector((math.cos(a)*r*scale,math.sin(a)*r*scale,z*scale)) for a in [2*math.pi*j/seg for j in range(seg+1)]]);uvs.append([(j/seg*2*math.pi*max(p[0] for p in profile)*scale,i*.05) for j in range(seg+1)])
    grid(part,mat,rows,uvs)

# ---------- cabinets ----------
LAYOUT={'cols':COLS,'rows':ROWS,'niche':[NW,NH,DEPTH],'rail':RAIL,'lightScale':LIGHT_SCALE,'bays':[]};lamps=[]
corner=BW/2
bays=[Frame(-corner-math.cos(TURN)*corner,FRONT-math.sin(TURN)*corner,-TURN),Frame(0,FRONT,0),Frame(corner+math.cos(TURN)*corner,FRONT-math.sin(TURN)*corner,TURN)]
to3=lambda v:[round(v.x,4),round(v.z,4),round(-v.y,4)]
for index,fr in enumerate(bays):
    slots=[]
    for row in range(ROWS):
        z0=TOP-.03-(row+1)*(NH+RAIL)+RAIL
        for col in range(COLS):
            x0=-BW/2+POST+col*(NW+POST);x1=x0+NW;ring=outline(x0,x1,z0,z0+NH,.085,.012)
            left=-BW/2 if col==0 else x0-POST/2;right=BW/2 if col==COLS-1 else x1+POST/2
            plate('cabinet','oak',fr,0,(left,right,z0-RAIL,z0+NH),ring,origin=(index*.37,index*.61));opening('cabinet','oak',fr,ring,0,DEPTH,back='linen')
            slots.append(to3(fr((x0+x1)/2,DEPTH*.47,z0+.007)));lamps.append((fr,(x0+x1)/2,z0+NH-.012))
    quad('cabinet','oak',fr(-BW/2,0,TOP-.03),fr(BW/2,0,TOP-.03),fr(BW/2,0,TOP),fr(-BW/2,0,TOP))
    # cornice: two soft steps, with the hidden strip light on top
    box('cabinet','oak',fr,-BW/2,BW/2,-.022,.30,TOP,TOP+.035,'flrtu',.006);box('cabinet','oak',fr,-BW/2,BW/2,-.045,.30,TOP+.035,TOP+.085,'flrtu',.008)
    # drawers: three wide fronts with round brass knobs over a recessed plinth
    base_top=TOP-.03-ROWS*(NH+RAIL);quad('cabinet','oak-dark',fr(-BW/2,.012,.09),fr(BW/2,.012,.09),fr(BW/2,.012,base_top),fr(-BW/2,.012,base_top))
    for col in range(COLS):
        a=-BW/2+.016+col*(BW-.032)/COLS;b=a+(BW-.032)/COLS
        for z0,z1 in ((.10,.30),(.306,base_top-.012)):
            box('cabinet','oak',fr,a+.003,b-.003,-.012,.012,z0,z1,'flrtu',.005);c=fr((a+b)/2,-.012,(z0+z1)/2)
            rows=[];uvs=[]
            for r,d in ((.005,0),(.005,.012),(.013,.016),(.0155,.022),(.013,.028),(.006,.031),(.0005,.0315)):
                rows.append([c-fr.y*d+fr.x*(math.cos(t)*r)+Vector((0,0,math.sin(t)*r)) for t in [2*math.pi*j/18 for j in range(19)]]);uvs.append([(j/18,d) for j in range(19)])
            grid('cabinet','brass',rows,uvs)
    box('cabinet','oak-dark',fr,-BW/2,BW/2,.05,.06,0,.09,'f');box('cabinet','oak',fr,-BW/2,BW/2,-.006,.05,.076,.09,'fu')
    for x in ((-BW/2,) if index==0 else (BW/2,) if index==2 else ()):
        o=1 if x>0 else -1;box('cabinet','oak',fr,min(x,x+o*.03),max(x,x+o*.03),-.02,.30,0,TOP+.085,'flrt',.006)
    # the wall above the cabinet, set back behind the strip light
    grow=.30*math.tan(TURN/2);a=-BW/2-(0 if index==0 else grow);b=BW/2+(0 if index==2 else grow)
    quad('room','plaster',fr(a,.30,TOP+.05),fr(b,.30,TOP+.05),fr(b,.30,CEIL),fr(a,.30,CEIL))
    if index==0:quad('room','plaster',fr(a,.62,TOP-.3),fr(a,.30,TOP-.3),fr(a,.30,CEIL),fr(a,.62,CEIL))
    if index==2:quad('room','plaster',fr(b,.30,TOP-.3),fr(b,.62,TOP-.3),fr(b,.62,CEIL),fr(b,.30,CEIL))
    LAYOUT['bays'].append({'centre':to3(fr(0,0,(base_top+TOP)/2)),'yaw':round(-[-TURN,0,TURN][index],5),'width':round(BW,4),'height':round(TOP-base_top,4),'slots':slots})
for x in (-corner,corner):  # a slim rounded post where two cabinets meet
    rows=[[Vector((x+.026*math.cos(t),FRONT-.004+.026*math.sin(t),z)) for t in [math.pi+math.pi*j/12 for j in range(13)]] for z in (.0,TOP+.085)]
    grid('cabinet','oak',rows,[[(z,j*.007) for j in range(13)] for z in (0,2.6)])

# ---------- room shell ----------
XO=corner+math.cos(TURN)*BW+.06;SIDE=4.3;REAR=-3.6
quad('room','floor',(-SIDE,REAR,0),(SIDE,REAR,0),(SIDE,FRONT+.6,0),(-SIDE,FRONT+.6,0));quad('room','ceiling',(-SIDE,FRONT+.7,CEIL),(SIDE,FRONT+.7,CEIL),(SIDE,REAR,CEIL),(-SIDE,REAR,CEIL))
quad('room','plaster',(-SIDE,REAR,0),(-SIDE,WALL,0),(-SIDE,WALL,CEIL),(-SIDE,REAR,CEIL));quad('room','plaster',(SIDE,WALL,0),(SIDE,REAR,0),(SIDE,REAR,CEIL),(SIDE,WALL,CEIL))
def arch(x0,x1,z0,z1,seg=20):
    r=(x1-x0)/2;cx=(x0+x1)/2;pts=[(x0,z0),(x1,z0)]
    return pts+[(cx+r*math.cos(math.pi*i/seg),z1-r+r*math.sin(math.pi*i/seg)) for i in range(seg+1)]
win=arch(-3.22,-2.34,.78,2.50);door=arch(2.36,3.34,.02,2.44);lo,hi=XO-.02,SIDE
plate('room','plaster',W,WALL,(-hi,-lo,0,CEIL),win);opening('room','plaster',W,win,WALL,WALL+.26,.012)
plate('room','plaster',W,WALL,(lo,hi,0,CEIL),door);opening('room','plaster',W,door,WALL,WALL+.34,.012)
for a,b in ((-SIDE,-XO),(XO,2.36),(3.34,SIDE)):box('room','frame',W,a,b,WALL-.014,WALL,0,.10,'flrt',.004)   # skirting
# window: garden light behind thin bars, a sill, and two linen curtains
face('room','garden',[(-3.3,WALL+.25,.72),(-2.26,WALL+.25,.72),(-2.26,WALL+.25,2.56),(-3.3,WALL+.25,2.56)],[(0,0),(1,0),(1,1),(0,1)])
for x in (-2.78,):box('room','frame',W,x-.014,x+.014,WALL+.19,WALL+.235,.78,2.5,'flr',.003)
for z in (1.22,1.64,2.06):box('room','frame',W,-3.22,-2.34,WALL+.195,WALL+.235,z-.012,z+.012,'ftu',.003)
box('room','oak',W,-3.29,-2.27,WALL-.07,WALL+.2,.745,.785,'flrtu',.006)
rail=2.72
rows=[];uvs=[]
for k in range(2):
    rows.append([Vector((-3.62+(j/40)*1.72,WALL-.10,rail))+Vector((0,.011*math.cos(math.pi*2*k/2),0)) for j in range(2)])
box('room','brass',W,-3.66,-2.22,WALL-.112,WALL-.094,rail-.009,rail+.009,'fbtulr')
for x0,x1,gather in ((-3.62,-3.10,1),(-2.62,-2.25,-1)):
    n=72;rows=[];uvs=[]
    for i in range(13):
        t=i/12;z=rail-.015-t*(rail-.05);row=[];spread=1-.10*math.sin(math.pi*t)
        for j in range(n+1):
            q=j/n;x=(x0 if gather>0 else x1)+(q if gather>0 else -q)*(x1-x0)*spread;ph=q*math.pi*2*6.5
            row.append(Vector((x,WALL-.103+(.030+.012*t)*math.sin(ph+.5*math.sin(3*t))+.006*math.sin(ph*2.3+1),z)))
        rows.append(row if gather>0 else row[::-1]);uvs.append([(j/n*.9,z) for j in range(n+1)])
    grid('room','curtain',rows,uvs)
# rug: a round woven rug with a raised, slightly uneven edge
seg=96;rings=[];uvs=[]
for r,z in ((1.36,.0),(1.365,.010),(1.35,.018),(1.30,.020),(1.0,.019),(.6,.019),(.02,.019)):
    rings.append([Vector((math.cos(a)*(r+.006*math.sin(a*9)),1.0+math.sin(a)*(r+.006*math.sin(a*9)),z)) for a in [2*math.pi*j/seg for j in range(seg+1)]]);uvs.append([(p.x*1.6,p.y*1.6) for p in rings[-1]])
grid('room','rug',rings,uvs)
# stool with a cushion, a wicker basket, a tall plant in a clay pot
sx,sy=1.86,1.98
lathe('room','oak',(sx,sy,0),((.0,.40),(.165,.40),(.172,.408),(.172,.424),(.165,.432),(0,.432)))
lathe('room','cushion',(sx,sy,.432),((.150,0),(.170,.014),(.172,.030),(.155,.048),(.10,.056),(.001,.058)),32)
for k in range(3):
    a=math.radians(90+120*k);top=Vector((sx+.10*math.cos(a),sy+.10*math.sin(a),.405));foot=Vector((sx+.155*math.cos(a),sy+.155*math.sin(a),0));rows=[]
    for t,r in ((0,.012),(1,.016)):c=foot.lerp(top,t);rows.append([c+Vector((math.cos(q)*r,math.sin(q)*r,0)) for q in [2*math.pi*j/10 for j in range(11)]])
    grid('room','oak',rows,[[(t*.4,j*.008) for j in range(11)] for t in (0,1)])
prof=[];n=16
for i in range(n+1):t=i/n;prof.append((.125+.05*math.sin(math.pi*(.18+t*.62))+(.004 if i%2 else 0),t*.27))
lathe('room','wicker',(-1.80,1.84,0),prof+[(.150,.262),(.140,.10),(.001,.09)],36)
for k in range(4):lathe('room',('cream','glaze','cushion','cream')[k],(-1.80+(.055,-.06,.01,-.01)[k],1.84+(.02,.03,-.06,.04)[k],(.20,.21,.205,.27)[k]),[(.05*math.sin(math.pi*i/10)+.0005,-.05*math.cos(math.pi*i/10)) for i in range(11)],20)
px,py=-2.12,2.20
lathe('room','clay',(px,py,0),((.001,.004),(.105,.004),(.125,.03),(.150,.24),(.165,.255),(.165,.285),(.150,.288),(.145,.262),(.001,.258)),36)
def leaf(base,direction,length,width):
    d=direction.normalized();side=d.cross(Vector((0,0,1)));side=side.normalized() if side.length>.05 else Vector((1,0,0));up=side.cross(d);rows=[];uvs=[]
    for i in range(7):
        t=i/6;w=width*math.sin(math.pi*min(1,t*.96+.03))**.75;c=base+d*(length*t)-Vector((0,0,1))*(.42*length*t*t);rows.append([c-side*w+up*w*.35,c,c+side*w+up*w*.35]);uvs.append([(0,t),(.5,t),(1,t)])
    grid('room','leaf',rows,uvs)
for k in range(5):
    a=math.radians(72*k+20);lean=Vector((math.cos(a)*.16,math.sin(a)*.16-.03,1));h=.95+.22*((k*37)%5)/4;rows=[];uvs=[]
    for i in range(9):
        t=i/8;c=Vector((px,py,.26))+lean*(h*t)+Vector((math.cos(a),math.sin(a),0))*(.10*t*t);r=.010*(1-.55*t);rows.append([c+Vector((math.cos(q)*r,math.sin(q)*r,0)) for q in [2*math.pi*j/8 for j in range(9)]]);uvs.append([(j/8,t) for j in range(9)])
        if i>=2:
            for m in range(2):
                q=a+2.4*(i*2+m)+k;leaf(c,Vector((math.cos(q),math.sin(q),.45+.5*t)),.19+.07*math.sin(i*1.7+k),.040+.008*math.sin(i+m))
    grid('room','stem',rows,uvs)
# quiet things on top of the cabinets (above the niches, so nobody takes them for objects to choose)
def on_top(bay,x,mat,profile,scale=1):lathe('room',mat,bays[bay](x,.10,TOP+.085),profile,28,scale)
vase=((.001,0),(.05,.0),(.075,.05),(.080,.10),(.060,.16),(.030,.20),(.028,.23),(.036,.245),(.030,.245),(.022,.22))
bowl=((.001,0),(.04,.0),(.045,.012),(.09,.05),(.115,.085),(.110,.087),(.085,.055),(.001,.02));jar=((.001,0),(.055,0),(.07,.03),(.07,.13),(.055,.155),(.045,.16),(.045,.17),(.058,.175),(.05,.195),(.012,.202),(.014,.215),(.001,.222))
on_top(0,-.38,'glaze',vase);on_top(0,-.20,'cream',jar,.8);on_top(1,.44,'cream',vase,1.12);on_top(1,.25,'ink',bowl,.85);on_top(1,-.50,'clay',jar,1.0);on_top(2,.10,'glaze',bowl,1.1);on_top(2,.42,'cream',jar,1.05)
# the sandtray room beyond the arch: two trays on a table under a paper lantern
R0,R1,RY=1.7,4.6,WALL+3.0
quad('room','floor',(R0,WALL+.3,.001),(R1,WALL+.3,.001),(R1,RY,.001),(R0,RY,.001));quad('room','plaster',(R0,RY,0),(R1,RY,0),(R1,RY,CEIL),(R0,RY,CEIL));quad('room','ceiling',(R0,RY,2.9),(R1,RY,2.9),(R1,WALL+.33,2.9),(R0,WALL+.33,2.9))
quad('room','plaster',(R0,WALL+.3,0),(R0,RY,0),(R0,RY,CEIL),(R0,WALL+.3,CEIL));quad('room','plaster',(R1,RY,0),(R1,WALL+.3,0),(R1,WALL+.3,CEIL),(R1,RY,CEIL))
tx,ty=3.02,WALL+1.55;T=Frame(tx,ty,.0)
box('room','oak',T,-.72,.72,-.36,.36,.70,.74,'fblrtu',.006)
for x in (-.66,.60):
    for y in (-.31,.25):box('room','oak',T,x,x+.06,y,y+.06,0,.70,'fblr')
for x in (-.35,.35):
    box('room','oak',T,x-.31,x+.31,-.25,-.235,.74,.83,'fbtlr');box('room','oak',T,x-.31,x+.31,.235,.25,.74,.83,'fbt');box('room','oak',T,x-.31,x-.295,-.235,.235,.74,.83,'lrt');box('room','oak',T,x+.295,x+.31,-.235,.235,.74,.83,'lrt')
    rows=[[T(x-.295+.59*i/16,-.235+.47*j/12,.785+.022*math.sin(i*.55+x*9)*math.cos(j*.6)) for i in range(17)] for j in range(13)];grid('room','sand',rows,[[(i/16,j/12) for i in range(17)] for j in range(13)])
lathe('room','lantern',(tx,ty-.1,1.86),[(.17*math.sin(math.pi*i/14)+.0005,-.14*math.cos(math.pi*i/14)) for i in range(15)],28)

# ---------- meshes and materials ----------
mats=[]
for name,(color,rough) in MATS.items():
    m=bpy.data.materials.new(name);m.use_nodes=True;m.use_backface_culling=False;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=rough
    if name=='brass':b.inputs['Metallic'].default_value=0 if mode!='preview' else 1
    if name in EMIT:b.inputs['Emission Color'].default_value=(*color,1);b.inputs['Emission Strength'].default_value=EMIT[name]
    mats.append(m)
objects={}
for key,p in parts.items():
    me=bpy.data.meshes.new(key);me.from_pydata(p.v,[],p.f);uv=me.uv_layers.new(name='UVMap');uv.data.foreach_set('uv',[c for q in p.uv for c in q])
    for m in mats:me.materials.append(m)
    me.polygons.foreach_set('material_index',p.m);me.polygons.foreach_set('use_smooth',p.smooth);me.validate();me.update();o=bpy.data.objects.new(key,me);bpy.context.collection.objects.link(o);objects[key]=o
    print('MESH',key,len(me.vertices),len(me.polygons))
# closes the room behind the viewer for the bake; never exported
shell=bpy.data.meshes.new('rear');shell.from_pydata([(SIDE,REAR,0),(-SIDE,REAR,0),(-SIDE,REAR,CEIL),(SIDE,REAR,CEIL)],[],[(0,1,2,3)]);shell.materials.append(mats[NAMES.index('plaster')]);rear=bpy.data.objects.new('rear',shell);bpy.context.collection.objects.link(rear)

# ---------- light ----------
def area(loc,direction,size,power,color,up='Y'):
    l=bpy.data.lights.new('area','AREA');l.shape='RECTANGLE';l.size,l.size_y=size;l.energy=power;l.color=color;o=bpy.data.objects.new('area',l);bpy.context.collection.objects.link(o);o.location=loc;o.rotation_euler=Vector(direction).to_track_quat('-Z',up).to_euler();return o
WARM,DAY=(1,.87,.72),(1,.97,.93)
for fr,x,z in lamps:
    o=area(fr(x,.035,z),fr.y*.45+Vector((0,0,-1)),(.30,.02),1.8,WARM);o.rotation_euler=(Vector((-fr.y*.45)+Vector((0,0,1)))).to_track_quat('Z','Y').to_euler()
    m=o.matrix_basis.to_3x3();x_axis=fr.x;zz=(-fr.y*.45+Vector((0,0,1))).normalized();yy=zz.cross(x_axis).normalized()
    from mathutils import Matrix
    o.rotation_euler=Matrix((x_axis,yy,zz)).transposed().to_euler()
for fr in bays:
    zz=(fr.y*-.35+Vector((0,0,-1))).normalized();yy=zz.cross(fr.x).normalized();o=area(fr(0,.12,TOP+.10),(0,0,1),(BW*.96,.03),5.5,WARM);o.rotation_euler=Matrix((fr.x,yy,zz)).transposed().to_euler()
area((-2.78,WALL+.2,1.62),(.35,-1,-.25),(.8,1.6),80,DAY)
area((0,REAR+.05,1.75),(0,1,-.06),(5.2,1.9),42,(.94,.97,1))        # tall windows behind the viewer: broad, soft, no hard shadow
area((0,-.4,CEIL-.03),(0,0,-1),(3.4,2.4),9,(1,.94,.86))
area((tx,ty-.1,1.68),(0,0,-1),(.3,.3),16,(1,.76,.5));area((tx,ty-.1,2.05),(0,0,1),(.3,.3),7,(1,.76,.5))
s.world=bpy.data.worlds.new('w');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[1].default_value=0

# ---------- Cycles ----------
s.render.engine='CYCLES';prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='HIP';prefs.get_devices()
    for d in prefs.devices:d.use=d.type=='HIP'
    s.cycles.device='GPU' if any(d.use for d in prefs.devices) else 'CPU'
except Exception as e:print('CPU',e)
print('DEVICE',s.cycles.device)
s.cycles.max_bounces=10;s.cycles.diffuse_bounces=8;s.cycles.sample_clamp_indirect=8;s.cycles.use_light_tree=True;s.cycles.caustics_reflective=False;s.cycles.caustics_refractive=False
def camera(name,loc,target,fov,w,h):
    c=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler();c.sensor_fit='VERTICAL';c.angle_y=math.radians(fov);s.camera=o;s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=100
def shoot(name,n):
    s.cycles.samples=n;s.cycles.use_denoising=True;s.render.image_settings.file_format='PNG';s.render.filepath=os.path.join(out,name);bpy.ops.render.render(write_still=True)
if mode=='preview':
    s.view_settings.view_transform='AgX';camera('wide',(0,-1.7,1.52),(0,3.2,1.50),40,1280,760);shoot('preview.png',48)
    camera('tall',(0,-1.9,1.5),(0,3.2,1.46),40,420,860);shoot('preview-tall.png',48);sys.exit()

# ---------- light map UVs ----------
BAKES=(('cabinet',2048),('room',2048))
for key,size in BAKES:
    o=objects[key];bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
    lm=o.data.uv_layers.new(name='Light');o.data.uv_layers.active=lm
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.remove_doubles(threshold=1e-5,use_sharp_edge_from_normals=False);bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(50),island_margin=.0016,area_weight=0,correct_aspect=False,scale_to_bounds=False)
    bpy.ops.uv.average_islands_scale();bpy.ops.uv.pack_islands(rotate=True,margin_method='ADD',margin=.0011);bpy.ops.object.mode_set(mode='OBJECT')
    o.data.uv_layers['UVMap'].active_render=True

# ---------- glTF ----------
for o in bpy.data.objects:o.select_set(o in objects.values())
bpy.ops.export_scene.gltf(filepath=os.path.join(out,'room.glb'),export_format='GLB',use_selection=True,export_yup=True,export_apply=False,export_materials='EXPORT',export_image_format='NONE',export_texcoords=True,export_normals=True,export_animations=False,export_skins=False,export_morph=False)
open(layout_path,'w',encoding='utf-8',newline='\n').write(json.dumps(LAYOUT)+'\n')

# ---------- tileable maps ----------
def noise(n,fx,fy,seed):
    g=np.random.default_rng(seed).random((fy,fx));y,x=np.mgrid[0:n,0:n]/n;x=x*fx;y=y*fy
    i=x.astype(int);j=y.astype(int);u=x-i;v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v)
    return (g[j%fy,i%fx]*(1-u)+g[j%fy,(i+1)%fx]*u)*(1-v)+(g[(j+1)%fy,i%fx]*(1-u)+g[(j+1)%fy,(i+1)%fx]*u)*v
def fbm(n,fx,fy,octaves,seed):
    t=0;a=.5;w=0
    for o in range(octaves):t=t+a*noise(n,fx<<o,fy<<o,seed+o);w+=a;a*=.5
    return t/w
def normal(h,k):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*k;dy=(np.roll(h,-1,0)-np.roll(h,1,0))*k;l=np.sqrt(dx*dx+dy*dy+1);return np.stack([.5-dx/l/2,.5+dy/l/2,.5+.5/l],-1)
def save(name,a,quality=88):
    a=np.clip(a,0,1);n,w=a.shape[:2];im=bpy.data.images.new(name,w,n,alpha=False);im.colorspace_settings.name='Non-Color';q=np.ones((n,w,4),np.float32);q[...,:3]=a[::-1];im.pixels.foreach_set(q.ravel())
    s.view_settings.view_transform='Raw';s.render.image_settings.file_format='WEBP';s.render.image_settings.quality=quality;s.render.image_settings.color_mode='RGB';p=os.path.join(out,name+'.webp');im.save_render(p,scene=s);print('MAP',name,os.path.getsize(p))
mix=lambda a,b,t:np.asarray(a)*(1-t[...,None])+np.asarray(b)*t[...,None]
n=1024;yy,xx=np.mgrid[0:n,0:n]/n
# rift-cut oak: nearly straight grain, fine pores, pale rays (sRGB values)
warp=fbm(n,1,3,4,7)-.5;v=yy+warp*.05;ring=.5+.5*np.sin(2*np.pi*(29*v+1.5*fbm(n,1,9,3,27)));ring=ring**1.3;streak=fbm(n,2,128,3,47);pore=np.clip((noise(n,28,420,67)-.78)*4.5,0,1)*(.4+.6*ring);tone=fbm(n,1,5,3,87)
c=mix((.870,.775,.645),(.790,.675,.530),np.clip(ring*.34+streak*.62-.08,0,1));c=mix(c,(.560,.430,.310),np.clip(pore*.42+(tone-.5)*.26+.04,0,1));save('oak',c);save('oak-n',normal(-.35*pore-.08*ring+.10*streak,1.8),88)
n=512;yy,xx=np.mgrid[0:n,0:n]/n;t=48
wx=.5+.5*np.cos(2*np.pi*t*xx);wy=.5+.5*np.cos(2*np.pi*t*yy);over=((np.floor(xx*t)+np.floor(yy*t))%2);h=np.where(over>0,wx**.6*(.7+.3*wy),wy**.6*(.7+.3*wx));slub=fbm(n,6,96,2,5)*.5+fbm(n,96,6,2,9)*.5
g=.80+.13*h+.16*(slub-.5);save('linen',np.repeat(np.clip(g,0,1)[...,None],3,-1));save('linen-n',normal(h+.6*slub,1.1),88)
# the view: an out-of-focus garden, morning light through leaves
h,w=512,256;yy,xx=np.mgrid[0:h,0:w];yy=yy/h;xx=xx/w;rng=np.random.default_rng(12)
im=mix((.62,.72,.50),(1.0,.97,.86),np.clip(1.15-yy*1.25,0,1)**1.2)
for k in range(230):
    cx,cy,r=rng.random(),rng.random()**.8,rng.uniform(.03,.13);col=np.array([(.40,.55,.30),(.66,.74,.42),(.93,.93,.70),(.30,.44,.27),(.80,.84,.62)][rng.integers(5)]);d=np.hypot(xx-cx,(yy-cy)*2);a=np.clip((r-d)/.03,0,1)*rng.uniform(.10,.30);im=mix(im,col,a)if False else im*(1-a[...,None])+col*a[...,None]
for _ in range(10):im=(im+np.roll(im,1,0)+np.roll(im,-1,0)+np.roll(im,2,1)+np.roll(im,-2,1))/5
save('garden',im,86)
# ---------- light probe (from the middle of the cabinets, so objects are lit like the shelves) ----------
c=bpy.data.cameras.new('probe');co=bpy.data.objects.new('probe',c);bpy.context.collection.objects.link(co);co.location=(0,2.1,1.55);co.rotation_euler=(math.pi/2,0,0);c.type='PANO';c.panorama_type='EQUIRECTANGULAR';s.camera=co
s.render.resolution_x=512;s.render.resolution_y=256;s.cycles.samples=256;s.cycles.use_denoising=True;s.view_settings.view_transform='Standard';s.render.image_settings.file_format='HDR';s.render.filepath=os.path.join(out,'room.hdr');bpy.ops.render.render(write_still=True)

# ---------- bake (last: the slow part) ----------
s.cycles.samples=samples;s.cycles.use_denoising=False;s.render.bake.use_pass_direct=True;s.render.bake.use_pass_indirect=True;s.render.bake.use_pass_color=False;s.render.bake.margin=0;s.render.bake.use_clear=True
def denoise(rgb):
    """Blender's own denoiser (Open Image Denoise) through a one-node compositor"""
    n=rgb.shape[0];im=bpy.data.images.new('noisy',n,n,alpha=False,float_buffer=True);im.colorspace_settings.name='Non-Color';q=np.ones((n,n,4),np.float32);q[...,:3]=rgb;im.pixels.foreach_set(q.ravel());im.update()
    sc=bpy.data.scenes.new('denoise');g=bpy.data.node_groups.new('denoise','CompositorNodeTree');sc.compositing_node_group=g;g.interface.new_socket('Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    i=g.nodes.new('CompositorNodeImage');i.image=im;k=g.nodes.new('CompositorNodeDenoise');o=g.nodes.new('NodeGroupOutput');g.links.new(i.outputs[0],k.inputs[0]);g.links.new(k.outputs[0],o.inputs[0])
    cam=bpy.data.objects.new('dn',bpy.data.cameras.new('dn'));sc.collection.objects.link(cam);sc.camera=cam;sc.render.engine='BLENDER_WORKBENCH';sc.render.resolution_x=sc.render.resolution_y=n;sc.render.resolution_percentage=100;sc.render.use_compositing=True
    sc.render.image_settings.file_format='OPEN_EXR';sc.render.image_settings.color_depth='16';path=os.path.join(out,'denoised.exr');sc.render.filepath=path;bpy.ops.render.render(write_still=True,scene=sc.name)
    r=bpy.data.images.load(path);p=np.empty(n*n*4,np.float32);r.pixels.foreach_get(p);bpy.data.scenes.remove(sc);bpy.data.images.remove(r);os.remove(path);return np.maximum(p.reshape(n,n,4)[...,:3],0)
def spread(px,filled,steps):
    """grow every island outwards after denoising, so filtering never picks up a neighbour or the background"""
    px=px*filled[...,None];have=filled.copy()
    for _ in range(steps):
        acc=np.zeros_like(px);w=np.zeros(have.shape,np.float32)
        for dy,dx in ((0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)):h=np.roll(have,(dy,dx),(0,1));acc+=np.roll(px,(dy,dx),(0,1))*h[...,None];w+=h
        new=(~have)&(w>0);px[new]=acc[new]/w[new][:,None];have|=new
    px[~have]=px[filled].mean(0);return px
for key,size in BAKES:
    o=objects[key];bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;o.data.uv_layers.active=o.data.uv_layers['Light']
    img=bpy.data.images.new('bake-'+key,size,size,alpha=True,float_buffer=True);img.colorspace_settings.name='Non-Color'
    for m in mats:
        t=m.node_tree.nodes.get('bake') or m.node_tree.nodes.new('ShaderNodeTexImage');t.name='bake';t.image=img;m.node_tree.nodes.active=t
    bpy.ops.object.bake(type='DIFFUSE');px=np.empty(size*size*4,np.float32);img.pixels.foreach_get(px);px=px.reshape(size,size,4);filled=px[...,3]>.5
    lit=px[...,:3][filled];print('BAKE',key,'filled',round(float(filled.mean()),3),'mean',lit.mean(0),'p99.5',np.percentile(lit,99.5),'max',lit.max(),flush=True)
    rgb=spread(denoise(px[...,:3]),filled,6);a=np.clip(rgb/LIGHT_SCALE,0,1);a=np.where(a<=.0031308,a*12.92,1.055*np.power(np.maximum(a,1e-9),1/2.4)-.055)
    save('light-'+key,a[::-1],94)
print('DONE',{f:os.path.getsize(os.path.join(out,f)) for f in sorted(os.listdir(out))})
