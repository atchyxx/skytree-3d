# 東京スカイツリー建設アニメーション  1 unit = 10 m
# blender -b --factory-startup -P build_skytree.py -- build | still 100 400 | anim [start end]
import bpy, math, random, glob, os, sys
from mathutils import Vector
HERE=os.path.dirname(os.path.abspath(__file__)); S=0.1; END=960
random.seed(634)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.name="Skytree"
sc.frame_start=1; sc.frame_end=END; sc.render.fps=24

def interp(t,x):
    if x<=t[0][0]: return t[0][1]
    for (a,b),(c,d) in zip(t,t[1:]):
        if x<=c: return b+(d-b)*(x-a)/(c-a)
    return t[-1][1]
def smooth(t,x):
    if x<=t[0][0]: return t[0][1]
    for (a,b),(c,d) in zip(t,t[1:]):
        if x<=c:
            u=(x-a)/(c-a); u=u*u*(3-2*u); return b+(d-b)*u
    return t[-1][1]
# ---- timeline
BODY=[(130,0),(210,70),(430,338),(540,497)]
TOTAL=BODY+[(548,497),(565,511),(628,601),(650,634)]
def f_of(h): return interp([(b,a) for a,b in BODY],h)
DATE=[(60,2008*12+6.45),(130,2009*12+3.2),(430,2010*12+2.93),(540,2010*12+9.8),(565,2010*12+11.03),(628,2011*12+2.03),(650,2011*12+2.58),(720,2012*12+1.95),(790,2012*12+4.7)]
# ---- helpers
coll={}
def C(n):
    if n not in coll:
        coll[n]=bpy.data.collections.new(n); sc.collection.children.link(coll[n])
    return coll[n]
def mkobj(name,v,f,mat,col,smoothf=False):
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); me.update()
    if mat: me.materials.append(mat)
    if smoothf: me.polygons.foreach_set("use_smooth",[True]*len(me.polygons))
    o=bpy.data.objects.new(name,me); C(col).objects.link(o); return o
def tube(v,f,p,q,r,n=6):
    p=Vector(p);q=Vector(q);d=q-p
    if d.length<1e-5:return
    d.normalize(); a=d.orthogonal().normalized(); b=d.cross(a); i=len(v)
    for e in (p,q):
        for k in range(n):
            t=2*math.pi*k/n; v.append(tuple(e+(a*math.cos(t)+b*math.sin(t))*r))
    for k in range(n): f.append((i+k,i+(k+1)%n,i+n+(k+1)%n,i+n+k))
    f.append(tuple(i+n+k for k in range(n))); f.append(tuple(i+n-1-k for k in range(n)))
def box(v,f,c,s):
    i=len(v);x,y,z=c;a,b,h=s[0]/2,s[1]/2,s[2]/2
    v+= [(x-a,y-b,z-h),(x+a,y-b,z-h),(x+a,y+b,z-h),(x-a,y+b,z-h),(x-a,y-b,z+h),(x+a,y-b,z+h),(x+a,y+b,z+h),(x-a,y+b,z+h)]
    f+= [(i,i+3,i+2,i+1),(i+4,i+5,i+6,i+7),(i,i+1,i+5,i+4),(i+1,i+2,i+6,i+5),(i+2,i+3,i+7,i+6),(i+3,i,i+4,i+7)]
def lathe(v,f,prof,n=64,a0=0,a1=2*math.pi):
    full=abs(a1-a0-2*math.pi)<1e-6; m=n if full else n+1; i=len(v)
    for r,h in prof:
        for k in range(m):
            t=a0+(a1-a0)*k/n; v.append((r*S*math.cos(t),r*S*math.sin(t),h*S))
    for j in range(len(prof)-1):
        for k in range(n):
            k2=(k+1)%m; f.append((i+j*m+k,i+j*m+k2,i+(j+1)*m+k2,i+(j+1)*m+k))
def show(o,fr,to=None):
    o.hide_render=True;o.hide_viewport=True
    for p in ("hide_render","hide_viewport"): o.keyframe_insert(p,frame=0)
    o.hide_render=False;o.hide_viewport=False
    for p in ("hide_render","hide_viewport"): o.keyframe_insert(p,frame=fr)
    if to:
        o.hide_render=True;o.hide_viewport=True
        for p in ("hide_render","hide_viewport"): o.keyframe_insert(p,frame=to)
def key(o,p,fr,val): setattr(o,p,val); o.keyframe_insert(p,frame=fr)
# ---- materials
NIGHT=[]   # (socket, max value)
def fog_group():
    g=bpy.data.node_groups.new("Haze","ShaderNodeTree")
    g.interface.new_socket("Shader",in_out='INPUT',socket_type='NodeSocketShader')
    g.interface.new_socket("Shader",in_out='OUTPUT',socket_type='NodeSocketShader')
    N=g.nodes;L=g.links
    i=N.new("NodeGroupInput");o=N.new("NodeGroupOutput");cd=N.new("ShaderNodeCameraData")
    a=N.new("ShaderNodeMath");a.operation='DIVIDE';a.inputs[1].default_value=650
    b=N.new("ShaderNodeMath");b.operation='EXPONENT'
    c=N.new("ShaderNodeMath");c.operation='SUBTRACT';c.inputs[0].default_value=1
    e=N.new("ShaderNodeEmission");e.name="hazecol";m=N.new("ShaderNodeMixShader")
    L.new(cd.outputs["View Distance"],a.inputs[0]);sq=N.new("ShaderNodeMath");sq.operation='POWER';sq.inputs[1].default_value=2;ng=N.new("ShaderNodeMath");ng.operation='MULTIPLY';ng.inputs[1].default_value=-1
    L.new(a.outputs[0],sq.inputs[0]);L.new(sq.outputs[0],ng.inputs[0]);L.new(ng.outputs[0],b.inputs[0]);L.new(b.outputs[0],c.inputs[1])
    L.new(c.outputs[0],m.inputs[0]);L.new(i.outputs[0],m.inputs[1]);L.new(e.outputs[0],m.inputs[2]);L.new(m.outputs[0],o.inputs[0])
    return g,e
HAZE,HAZE_E=fog_group()
def mat(name,col,rough=.5,metal=0,haze=False,emit=None,night=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree
    b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    b.inputs["Base Color"].default_value=(*col,1);b.inputs["Roughness"].default_value=rough;b.inputs["Metallic"].default_value=metal
    m.diffuse_color=(*col,1)
    if emit:
        b.inputs["Emission Color"].default_value=(*emit,1);b.inputs["Emission Strength"].default_value=0
        NIGHT.append((b.inputs["Emission Strength"],night))
    if haze:
        g=nt.nodes.new("ShaderNodeGroup");g.node_tree=HAZE
        nt.links.new(b.outputs[0],g.inputs[0]);nt.links.new(g.outputs[0],out.inputs[0])
    return m
def flat(name,col,strength=1,alpha=1):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
    o=nt.nodes.new("ShaderNodeOutputMaterial");e=nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value=(*col,1);e.inputs[1].default_value=strength
    if alpha<1:
        t=nt.nodes.new("ShaderNodeBsdfTransparent");x=nt.nodes.new("ShaderNodeMixShader");x.inputs[0].default_value=alpha
        nt.links.new(t.outputs[0],x.inputs[1]);nt.links.new(e.outputs[0],x.inputs[2]);nt.links.new(x.outputs[0],o.inputs[0])
        m.surface_render_method='BLENDED'
    else: nt.links.new(e.outputs[0],o.inputs[0])
    return m
M_steel=mat("Steel_SkytreeWhite",(.72,.82,.86),.4,.15,emit=(.12,.45,1),night=.10)
M_inner=mat("Steel_Inner",(.42,.50,.55),.5,.2,emit=(.1,.5,1),night=1.3)
M_core=mat("CoreShaft",(.45,.50,.52),.6,.1,emit=(.07,.42,1),night=3.8)
M_conc=mat("Concrete",(.55,.53,.50),.9)
M_deck=mat("DeckPanel",(.80,.86,.88),.3,.3,emit=(.2,.5,1),night=.12)
M_glass=mat("DeckGlass",(.04,.09,.14),.08,.6,emit=(1,.72,.38),night=4.5)
M_gain=mat("GainTower",(.86,.88,.88),.4,.1,emit=(.55,.8,1),night=1.0)
M_gdark=mat("GainAntenna",(.38,.42,.46),.5,.2)
M_red=mat("CraneRed",(.75,.06,.03),.45)
M_white=mat("CraneWhite",(.85,.85,.82),.45)
M_net=mat("SafetyNet",(.95,.35,.03),.8)
M_yel=mat("MachineYellow",(.9,.5,.02),.5)
M_dark=mat("Dark",(.03,.03,.035),.7)
M_soil=mat("SiteSoil",(.30,.21,.13),.95)
M_plaza=mat("Plaza",(.50,.48,.45),.8)
M_ground=mat("CityGround",(.13,.135,.14),.9,haze=True)
M_river=mat("River",(.03,.10,.14),.12,haze=True)
M_tree=mat("Trees",(.06,.14,.04),.9,haze=True)
M_beacon=flat("Beacon",(1,.05,.02),12)
# buildings w/ procedural windows
def bld_mat():
    m=mat("Buildings",(.6,.6,.6),.7,haze=True);nt=m.node_tree;N=nt.nodes;L=nt.links
    b=next(n for n in N if n.type=='BSDF_PRINCIPLED')
    at=N.new("ShaderNodeAttribute");at.attribute_name="Col"
    ge=N.new("ShaderNodeNewGeometry");sp=N.new("ShaderNodeSeparateXYZ");sn=N.new("ShaderNodeSeparateXYZ")
    L.new(ge.outputs["Position"],sp.inputs[0]);L.new(ge.outputs["Normal"],sn.inputs[0])
    def M(op,a,b=None,c=None):
        n=N.new("ShaderNodeMath");n.operation=op
        for i,x in enumerate((a,b,c)):
            if x is None: continue
            if isinstance(x,(int,float)): n.inputs[i].default_value=x
            else: L.new(x,n.inputs[i])
        return n.outputs[0]
    u=M('DIVIDE',M('ADD',sp.outputs[0],sp.outputs[1]),.42);w=M('DIVIDE',sp.outputs[2],.36)
    mask=M('MULTIPLY',M('GREATER_THAN',M('FRACT',u),.38),M('GREATER_THAN',M('FRACT',w),.45))
    mask=M('MULTIPLY',mask,M('LESS_THAN',M('ABSOLUTE',sn.outputs[2]),.5))
    cb=N.new("ShaderNodeCombineXYZ");L.new(M('FLOOR',u),cb.inputs[0]);L.new(M('FLOOR',w),cb.inputs[1]);L.new(M('FLOOR',M('DIVIDE',sp.outputs[0],3.0)),cb.inputs[2])
    wn=N.new("ShaderNodeTexWhiteNoise");L.new(cb.outputs[0],wn.inputs[0])
    lit=M('MULTIPLY',mask,M('GREATER_THAN',wn.outputs["Value"],.74))
    mx=N.new("ShaderNodeMix");mx.data_type='RGBA';L.new(M('MULTIPLY',mask,.65),mx.inputs[0])
    L.new(at.outputs["Color"],mx.inputs[6]);mx.inputs[7].default_value=(.05,.08,.11,1);L.new(mx.outputs[2],b.inputs["Base Color"])
    b.inputs["Emission Color"].default_value=(1,.62,.28,1)
    st=N.new("ShaderNodeMath");st.operation='MULTIPLY';L.new(lit,st.inputs[0]);st.inputs[1].default_value=0
    NIGHT.append((st.inputs[1],1.1));L.new(st.outputs[0],b.inputs["Emission Strength"]);return m
M_bld=bld_mat()

# ---- tower outline
RV=[(0,40),(50,34),(100,29.5),(200,23),(300,17),(497,10)]
RC=[(0,25),(100,20),(200,17.5),(300,16),(350,15),(450,11.5),(497,9.5)]
def phi(t): return (math.degrees(t)%120)-60
def rho(t,h):
    tri=interp(RV,h)*.5/math.cos(math.radians(phi(t))); b=min(1,h/300)
    return tri+(interp(RC,h)-tri)*b
def start(t):
    p=abs(phi(t)); return 0 if p>=44 else 50*(1-(p/45)**2)
def P(t,h,k=1): r=rho(t,h)*k*S; return Vector((r*math.cos(t),r*math.sin(t),h*S))
NL=40; LV=[497*i/NL for i in range(NL+1)]; NC=24
A=[2*math.pi*k/NC for k in range(NC)]
def seg(v,f,t1,h1,t2,h2,r,k1=1,k2=1):
    if h1<start(t1)-.1 or h2<start(t2)-.1: return
    tube(v,f,P(t1,h1,k1),P(t2,h2,k2),r*S)
for i in range(NL):
    h0,h1=LV[i],LV[i+1]; k=1-.45*h0/497
    for c in range(6):
        v,f=[],[]; vi,fi=[],[]
        for j in range(4):
            a=A[(4*c+j)%NC];b=A[(4*c+j+1)%NC]
            seg(v,f,a,h0,a,h1,(1.15 if (4*c+j)%2==0 else .75)*k)
            if h1>=start(a) and h1>=start(b): seg(v,f,a,h1,b,h1,.5*k)
            if h0>=start(a)-13 and h0>=start(b)-13:
                if (i+j)%2: seg(v,f,a,h0,b,h1,.55*k)
                else: seg(v,f,b,h0,a,h1,.55*k)
            if j%2==0:
                b2=A[(4*c+j+2)%NC]
                seg(vi,fi,a,h0,a,h1,.6*k,.66,.66)
                if h1>=start(a) and h1>=start(b2): seg(vi,fi,a,h1,b2,h1,.4*k,.66,.66)
                if h1>=start(a): seg(vi,fi,a,h1,a,h1,.4*k,.66,1); seg(vi,fi,a,h0,a,h1,.35*k,.66,1)
        if not v: continue
        me_i=len(v); o=mkobj(f"Truss_{i:02d}_{c}",v+vi,f+[tuple(x+me_i for x in q) for q in fi],M_steel,"Tower_Truss")
        o.data.materials.append(M_inner)
        o.data.polygons.foreach_set("material_index",[0]*len(f)+[1]*len(fi))
        fa=f_of(h0); fb=f_of(h1); t0=fa+(fb-fa)*((c*5)%6)/6-9
        an=2*math.pi*(c+.5)/6; show(o,int(t0))
        key(o,"location",t0,(math.cos(an)*1.2,math.sin(an)*1.2,1.9)); key(o,"location",t0+10,(0,0,0))
    # core shaft
    v,f=[],[]
    for q in range(8):
        a=2*math.pi*q/8;b=2*math.pi*(q+1)/8;R=.56
        p=lambda t,h:(R*math.cos(t),R*math.sin(t),h*S)
        tube(v,f,p(a,h0),p(a,h1),.05,5);tube(v,f,p(a,h1),p(b,h1),.035,5);tube(v,f,p(a,h0),p(b,h1),.03,5)
    o=mkobj(f"Core_{i:02d}",v,f,M_core,"Tower_Core"); t0=f_of(h0)-6;show(o,int(t0));key(o,"location",t0,(0,0,2));key(o,"location",t0+8,(0,0,0))
# shinbashira
v,f=[],[];lathe(v,f,[(4,0),(4,375),(0,375)],24)
o=mkobj("Shinbashira",v,f,M_core,"Tower_Core",True);show(o,652);key(o,"scale",652,(1,1,.001));key(o,"scale",704,(1,1,1))
# ---- decks
def deck(name,parts,t0):
    for i,(prof,m) in enumerate(parts):
        for c in range(4):
            v,f=[],[];lathe(v,f,prof,18,c*math.pi/2,(c+1)*math.pi/2)
            o=mkobj(f"{name}_{i}_{c}",v,f,m,"Tower_Decks",True); s=t0+i*5+c*3; a=(c+.5)*math.pi/2;show(o,int(s))
            key(o,"location",s,(math.cos(a)*3,math.sin(a)*3,1.5));key(o,"location",s+12,(0,0,0))
deck("Deck350",[([(15.5,318),(18,328),(21.5,337)],M_deck),([(21.5,337),(23,341)],M_glass),([(23,341),(23.6,342.5)],M_deck),([(23.6,342.5),(25.2,347)],M_glass),([(25.2,347),(25.8,348.5)],M_deck),([(25.8,348.5),(27,353)],M_glass),([(27,353),(27.2,355),(26,356.5),(15,358)],M_deck)],452)
deck("Deck450",[([(11.5,428),(13.5,437),(15.5,443)],M_deck),([(15.5,443),(16.8,447)],M_glass),([(16.8,447),(17.2,448)],M_deck),([(17.2,448),(18,453)],M_glass),([(18,453),(18,454.5),(16,456),(11,458)],M_deck)],548)
v,f=[],[]
for i in range(97):   # 天望回廊
    a=2*math.pi*i/96;z=(444.5+6*i/96)*S
    for q in range(10):
        t=2*math.pi*q/10;r=1.84+.16*math.cos(t);v.append((r*math.cos(a),r*math.sin(a),z+.16*math.sin(t)))
    if i:
        for q in range(10):f.append((10*i-10+q,10*i+q,10*i+(q+1)%10,10*i-10+(q+1)%10))
o=mkobj("SpiralCorridor",v,f,M_glass,"Tower_Decks",True);show(o,590);key(o,"scale",590,(1.6,1.6,1));key(o,"scale",606,(1,1,1))
v,f=[],[];lathe(v,f,[(9.8,484),(11.5,487),(11.5,496),(10.5,498),(3.6,498)],48)
o=mkobj("TopRing",v,f,M_deck,"Tower_Decks",True);show(o,540);key(o,"location",540,(0,0,2));key(o,"location",550,(0,0,0))
# ---- gain tower (lifted through the shaft)
G=bpy.data.objects.new("GainTower_Lift",None);C("Tower_Gain").objects.link(G)
v,f=[],[];lathe(v,f,[(3.3,-20),(3.3,40),(2.9,41),(2.9,82),(2.4,83),(2.4,118),(1.6,119),(1.6,134),(.5,135),(.5,137),(0,137)],24)
o=mkobj("GainTower",v,f,M_gain,"Tower_Gain",True);o.parent=G;show(o,470)
v,f=[],[]
for h in range(3,132,5):
    r=interp([(0,3.9),(40,3.9),(41,3.5),(82,3.5),(83,3.0),(118,3.0),(119,2.1),(135,2.1)],h)
    if h%4!=3 or h>80:
        for q in range(8):
            a=2*math.pi*q/8;box(v,f,(r*S*math.cos(a),r*S*math.sin(a),h*S),(.12,.12,.36))
    lathe(v,f,[(r*.9,h+2.1),(r*1.15,h+2.1),(r*1.15,h+2.6),(r*.9,h+2.6)],20)
o=mkobj("GainAntennas",v,f,M_gdark,"Tower_Gain");o.parent=G;show(o,470)
v,f=[],[];box(v,f,(0,0,13.75),(.22,.22,.22));o=mkobj("TopBeacon",v,f,M_beacon,"Tower_Gain");o.parent=G;show(o,745)
GT=[(470,60),(540,480),(548,497),(565,511),(628,601),(650,634)]
for fr in range(470,652,3): key(G,"location",fr,(0,0,(interp(GT,fr)-137)*S))
key(G,"location",652,(0,0,49.7))
# ---- cranes
def lattice(v,f,p,q,w,n,r):
    p=Vector(p);q=Vector(q);d=(q-p).normalized();a=(Vector((0,1,0)) if abs(d.y)<.9 else Vector((1,0,0)));b=d.cross(a).normalized()
    cs=[(a*x+b*y)*w/2 for x,y in((1,1),(1,-1),(-1,-1),(-1,1))]
    for i in range(4):
        tube(v,f,p+cs[i],q+cs[i],r,4)
        for k in range(n):
            tube(v,f,p.lerp(q,k/n)+cs[i],p.lerp(q,(k+1)/n)+cs[(i+1)%4],r*.6,4)
TIP=(2.6,0,5.6)
def crane(name,az):
    root=bpy.data.objects.new(name,None);piv=bpy.data.objects.new(name+"_slew",None)
    for e in(root,piv):C("Cranes").objects.link(e)
    piv.parent=root;piv.location=(0,0,2.2)
    v,f=[],[];lattice(v,f,(0,0,-2.5),(0,0,2.1),.3,9,.035);o=mkobj(name+"_mast",v,f,M_white,"Cranes");o.parent=root
    v,f=[],[];box(v,f,(-.3,0,.18),(1.5,.6,.35));box(v,f,(.35,.35,.4),(.35,.25,.4));lattice(v,f,(.3,0,.3),TIP,.24,16,.03)
    tube(v,f,(-.7,0,.3),(-.5,0,2.0),.05,5);tube(v,f,(.2,0,.3),(-.5,0,2.0),.05,5);o=mkobj(name+"_jib",v,f,M_red,"Cranes");o.parent=piv
    v,f=[],[];box(v,f,(-1.1,0,.1),(.5,.7,.6));tube(v,f,(-.5,0,2.0),TIP,.012,4);tube(v,f,(TIP[0],0,TIP[2]),(TIP[0],0,1.6),.014,4)
    o=mkobj(name+"_dark",v,f,M_dark,"Cranes");o.parent=piv
    v,f=[],[];box(v,f,(TIP[0],0,1.5),(.12,1.0,.12));box(v,f,(TIP[0]+.18,0,1.5),(.12,1.0,.12));o=mkobj(name+"_load",v,f,M_steel,"Cranes");o.parent=piv
    for fr in range(60,700,6):
        h=interp(BODY,fr);r=(rho(az,h)*.62 if h>60 else 24-6*h/60)
        key(root,"location",fr,(r*S*math.cos(az),r*S*math.sin(az),(h+(25 if h<5 else 14+0))*S))
    for n,fr in enumerate(range(60,700,22)):
        key(piv,"rotation_euler",fr,(0,0,az+math.radians(random.uniform(20,60)*(1 if n%2 else -1))))
    return root
for i in range(3):
    r=crane(f"Crane{i+1}",math.radians(120*i+60)); s=658+i*10
    key(r,"scale",1,(1,1,1));key(r,"scale",s,(1,1,1));key(r,"scale",s+14,(.001,)*3)
    for o in [r]+list(r.children_recursive):
        if o.type=='MESH': show(o,60,s+15)
# work platform with safety net following the top
v,f=[],[]
for j in range(48):
    a,b=2*math.pi*j/48,2*math.pi*(j+1)/48;i=len(v)
    v+=[(math.cos(a),math.sin(a),-.35),(math.cos(b),math.sin(b),-.35),(math.cos(b),math.sin(b),.35),(math.cos(a),math.sin(a),.35)];f.append((i,i+1,i+2,i+3))
o=mkobj("SafetyNet",v,f,M_net,"Cranes");show(o,300,556)
for fr in range(300,557,5):
    h=interp(BODY,fr);r=rho(math.pi/3,h)*S*1.08;key(o,"location",fr,(0,0,h*S-.3));key(o,"scale",fr,(r,r,1))
# ---- site
v,f=[],[];box(v,f,(0,0,.02),(20,15,.04));o=mkobj("SiteYard",v,f,M_soil,"Site");show(o,1,690)
v,f=[],[];box(v,f,(0,0,.03),(20,15,.06));o=mkobj("Plaza",v,f,M_plaza,"Site");show(o,690)
v,f=[],[]
for s in(1,-1): box(v,f,(0,7.5*s,.2),(20,.06,.4));box(v,f,(10*s,0,.2),(.06,15,.4))
o=mkobj("Fence",v,f,M_white,"Site");show(o,1,690)
v,f=[],[]
for q in range(3):
    a=2*math.pi*q/3;lathe(v,f,[(0,.6),(1,.6)],6)
v,f=[],[];pts=[(4.9*math.cos(a),4.9*math.sin(a)) for a in [2*math.pi*k/3+d for k in range(3) for d in(-.22,.22)]]
v=[(x,y,.05) for x,y in pts];f=[tuple(range(6))]
o=mkobj("FoundationPit",v,f,M_dark,"Site");show(o,62);key(o,"scale",62,(.01,.01,1));key(o,"scale",88,(1,1,1))
for q in range(3):
    a=2*math.pi*q/3;v,f=[],[]
    for d in range(9):
        x=3.9*math.cos(a)+((d%3)-1)*.55;y=3.9*math.sin(a)+((d//3)-1)*.55;tube(v,f,(x,y,-1),(x,y,1.2),.13,10)
    o=mkobj(f"Piles{q}",v,f,M_conc,"Site");show(o,80+q*5);key(o,"location",80+q*5,(0,0,3));key(o,"location",112+q*3,(0,0,-1.1))
    v,f=[],[];box(v,f,(0,0,.1),(2.2,2.2,.3));o=mkobj(f"Footing{q}",v,f,M_conc,"Site");o.location=(3.8*math.cos(a),3.8*math.sin(a),0);o.rotation_euler=(0,0,a)
    show(o,108+q*4);key(o,"scale",108+q*4,(1,1,.01));key(o,"scale",126+q*3,(1,1,1))
for q in range(9): # trucks
    v,f=[],[];box(v,f,(0,0,.2),(.8,.28,.26));box(v,f,(.52,0,.17),(.24,.27,.3))
    o=mkobj(f"Truck{q}",v,f,M_yel if q%2 else M_white,"Site");y=random.choice((-6.6,-5.8,5.8,6.6));show(o,1,690);d=1 if q%2 else -1
    o.rotation_euler=(0,0,0 if d>0 else math.pi)
    for n in range(10):
        fr=1+n*76+q*7;key(o,"location",fr,(-9*d+(q%3),y,0));key(o,"location",fr+55,(9*d-(q%3),y,0));
# podium + east tower, rise during finishing works
def color_attr(me,cols):
    ca=me.color_attributes.new("Col",'FLOAT_COLOR','CORNER');d=[]
    for p,c in zip(me.polygons,cols): d+= [*c,1]*len(p.vertices)
    ca.data.foreach_set("color",d)
for n,(c,s,t) in enumerate([((-7.6,3,1.5),(4,7,3),560),((7.4,-3.6,1.2),(4,6,2.4),580),((8,4.4,7.9),(3.2,4,15.8),500)]):
    v,f=[],[];box(v,f,(0,0,s[2]/2),s);o=mkobj(f"SkytreeTown{n}",v,f,M_bld,"Site");color_attr(o.data,[(.62,.68,.72)]*6)
    o.location=(c[0],c[1],0);show(o,t);key(o,"scale",t,(1,1,.01));key(o,"scale",t+120,(1,1,1))
# ---- city
v=[(-4000,-4000,0),(4000,-4000,0),(4000,4000,0),(-4000,4000,0)];mkobj("Ground",v,[(0,1,2,3)],M_ground,"City")
def riv(y): return -62+10*math.sin(y/45)+4*math.sin(y/19)
v,f=[],[]
for i in range(181):
    y=-900+i*10;x=riv(y);v+=[(x-8,y,.03),(x+8,y,.03)]
    if i:f.append((2*i-2,2*i-1,2*i+1,2*i))
mkobj("SumidaRiver",v,f,M_river,"City")
mkobj("Canal",[(-55,-11,.025),(900,-11,.025),(900,-9,.025),(-55,-9,.025)],[(0,1,2,3)],M_river,"City")
v,f,cols=[],[],[];tv,tf=[],[]
pal=[(.62,.60,.56),(.50,.48,.45),(.70,.69,.67),(.42,.44,.47),(.58,.50,.43),(.36,.37,.40),(.66,.62,.54)]
x=-420
while x<420:
    y=-420
    while y<420:
        if math.hypot(x,y)<430:
            for dx in(0,1):
                for dy in(0,1):
                    w,d=random.uniform(1.3,2.0),random.uniform(1.3,2.0);cx=x+dx*2.15;cy=y+dy*2.15
                    if abs(cx)<11.5 and abs(cy)<9:continue
                    if abs(cx-riv(cy))<10 or (cx>-56 and abs(cy+10)<2.2):continue
                    if random.random()<.06:
                        for _ in range(4):
                            px,py=cx+random.uniform(-.8,.8),cy+random.uniform(-.8,.8);r=random.uniform(.35,.6);i=len(tv)
                            tv+=[(px+r,py,.7),(px,py+r,.7),(px-r,py,.7),(px,py-r,.7),(px,py,1.4),(px,py,.05)]
                            tf+=[(i+a,i+(a+1)%4,i+4) for a in range(4)]+[(i+(a+1)%4,i+a,i+5) for a in range(4)]
                        continue
                    h=random.choice((.8,1,1.2,1.5,1.8,2.4,3.2))*random.uniform(.8,1.2)
                    if random.random()<.03 and math.hypot(cx,cy)>48:h=random.uniform(5,10)
                    if math.hypot(cx,cy)<30:h=min(h,1.8)
                    c=random.choice(pal);k=random.uniform(.75,1.1);box(v,f,(cx,cy,h/2),(w,d,h));cols+=[tuple(q*k for q in c)]*6
                    if random.random()<.4: box(v,f,(cx+.2,cy,h+.12),(.5,.4,.24));cols+=[(.4,.4,.4)]*6
        y+=5.2
    x+=5.2
o=mkobj("CityBuildings",v,f,M_bld,"City");color_attr(o.data,cols);mkobj("CityTrees",tv,tf,M_tree,"City")
# ---- light / sky
sun=bpy.data.objects.new("Sun",bpy.data.lights.new("Sun",'SUN'));C("Lighting").objects.link(sun);sun.data.angle=.012
W=bpy.data.worlds.new("Sky");sc.world=W;W.use_nodes=True;nt=W.node_tree;N=nt.nodes;L=nt.links;N.clear()
o=N.new("ShaderNodeOutputWorld");bg=N.new("ShaderNodeBackground");tc=N.new("ShaderNodeTexCoord");sp=N.new("ShaderNodeSeparateXYZ")
L.new(tc.outputs["Generated"],sp.inputs[0])
mr=N.new("ShaderNodeMapRange");mr.inputs[1].default_value=0;mr.inputs[2].default_value=.55;L.new(sp.outputs[2],mr.inputs[0])
pw=N.new("ShaderNodeMath");pw.operation='POWER';pw.inputs[1].default_value=.6;L.new(mr.outputs[0],pw.inputs[0])
g=N.new("ShaderNodeMix");g.data_type='RGBA';L.new(pw.outputs[0],g.inputs[0]);L.new(g.outputs[2],bg.inputs[0]);HZ,ZE=g.inputs[6],g.inputs[7]
mz=N.new("ShaderNodeMath");mz.operation='MAXIMUM';mz.inputs[1].default_value=.06;L.new(sp.outputs[2],mz.inputs[0])
dv=N.new("ShaderNodeVectorMath");dv.operation='DIVIDE';cx=N.new("ShaderNodeCombineXYZ")
for i in range(3):L.new(mz.outputs[0],cx.inputs[i])
L.new(tc.outputs["Generated"],dv.inputs[0]);L.new(cx.outputs[0],dv.inputs[1])
ad=N.new("ShaderNodeVectorMath");ad.operation='ADD';L.new(dv.outputs[0],ad.inputs[0]);CL=ad.inputs[1]
nz=N.new("ShaderNodeTexNoise");nz.inputs["Scale"].default_value=.55;nz.inputs["Detail"].default_value=6;L.new(ad.outputs[0],nz.inputs["Vector"])
cr=N.new("ShaderNodeMapRange");cr.inputs[1].default_value=.52;cr.inputs[2].default_value=.78;cr.inputs[4].default_value=.8;L.new(nz.outputs[0],cr.inputs[0])
fd=N.new("ShaderNodeMapRange");fd.inputs[1].default_value=.03;fd.inputs[2].default_value=.25;L.new(sp.outputs[2],fd.inputs[0])
ml=N.new("ShaderNodeMath");ml.operation='MULTIPLY';L.new(cr.outputs[0],ml.inputs[0]);L.new(fd.outputs[0],ml.inputs[1])
cm=N.new("ShaderNodeMix");cm.data_type='RGBA';L.new(ml.outputs[0],cm.inputs[0]);L.new(g.outputs[2],cm.inputs[6]);CC=cm.inputs[7]
L.new(cm.outputs[2],bg.inputs[0]);L.new(bg.outputs[0],o.inputs[0])
SKY=[ # frame, az, el, sunE, suncol, horizon, zenith, cloud, night
 (1,-60,16,3.2,(1,.74,.5),(.85,.66,.5),(.20,.36,.62),(1,.85,.72),0),
 (110,-30,38,3.8,(1,.93,.82),(.50,.68,.88),(.06,.20,.58),(.95,.96,1),0),
 (400,40,52,4.0,(1,.96,.9),(.46,.66,.90),(.05,.18,.58),(.95,.96,1),0),
 (640,105,34,3.8,(1,.90,.76),(.54,.68,.84),(.07,.20,.54),(1,.95,.9),0),
 (715,135,7,3.0,(1,.48,.2),(.95,.38,.14),(.09,.13,.36),(1,.45,.3),.12),
 (755,145,3,.7,(1,.35,.2),(.38,.17,.20),(.03,.05,.16),(.3,.14,.18),.7),
 (795,150,30,.35,(.5,.65,1),(.035,.04,.09),(.004,.008,.03),(.03,.035,.07),1),
 (END,160,35,.35,(.5,.65,1),(.03,.035,.08),(.003,.006,.025),(.03,.035,.07),1)]
for fr,az,el,E,sc_,h,z,cl,n in SKY:
    key(sun,"rotation_euler",fr,(math.radians(90-el),0,math.radians(az)))
    key(sun.data,"energy",fr,E);key(sun.data,"color",fr,sc_)
    key(HZ,"default_value",fr,(*h,1));key(ZE,"default_value",fr,(*z,1));key(CC,"default_value",fr,(*cl,1))
    key(HAZE_E.inputs[0],"default_value",fr,(*h,1))
    for s,mx in NIGHT:key(s,"default_value",fr,mx*n)
key(CL,"default_value",1,(0,0,0));key(CL,"default_value",END,(5,2,1.2))
# ---- camera
cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera"));C("Camera").objects.link(cam);sc.camera=cam
cam.data.lens=35;cam.data.clip_start=.1;cam.data.clip_end=9000
AZ=[(1,-75),(130,-40),(430,65),(650,150),(790,215),(END,235)]
DI=[(1,430),(110,215),(210,360),(330,640),(430,760),(500,520),(560,400),(628,430),(690,1050),(780,1290),(END,1330)]
HE=[(1,150),(110,75),(210,90),(330,230),(430,330),(500,480),(560,540),(628,560),(690,330),(780,190),(END,170)]
LK=[(1,45),(110,22),(210,72),(330,165),(430,255),(500,410),(560,500),(628,530),(690,350),(780,305),(END,300)]
def cat(t,x): # smooth catmull-rom style
    if x<=t[0][0]:return t[0][1]
    for i in range(len(t)-1):
        (a,b),(c,d)=t[i],t[i+1]
        if x<=c:
            m0=(d-t[i-1][1])/(c-t[i-1][0]) if i else 0
            m1=(t[i+2][1]-b)/(t[i+2][0]-a) if i+2<len(t) else 0
            w=c-a;u=(x-a)/w
            return (2*u**3-3*u*u+1)*b+(u**3-2*u*u+u)*w*m0+(-2*u**3+3*u*u)*d+(u**3-u*u)*w*m1
    return t[-1][1]
# 足もとから見上げるカット: 開始, 終了, 方位, 距離m, 目線m, 仰角(始→終), 方位の移動
LOW=[(338,426,8,93,4,31,52,14),(762,812,-84,71,3,33,58,8)]
HR=bpy.data.objects.new("HUD_Root",None);C("HUD").objects.link(HR);HR.parent=cam
prev=None
for fr in range(1,END+1):
    lo=next((l for l in LOW if l[0]<=fr<l[1]),None)
    if lo:
        u=(fr-lo[0])/(lo[1]-lo[0]);w=u*u*(3-2*u);a=math.radians(lo[2]+lo[7]*u);d=lo[3]*S;lens=18
        p=Vector((d*math.cos(a),d*math.sin(a),lo[4]*S));e=math.radians(lo[5]+(lo[6]-lo[5])*w)
        dr=Vector((-math.cos(a)*math.cos(e),-math.sin(a)*math.cos(e),math.sin(e)))
    else:
        a=math.radians(cat(AZ,fr));d=cat(DI,fr)*S;lens=35
        p=Vector((d*math.cos(a),d*math.sin(a),cat(HE,fr)*S));dr=Vector((0,0,cat(LK,fr)*S))-p
    q=dr.to_track_quat('-Z','Y');q=q.to_euler('XYZ',prev) if prev else q.to_euler()
    prev=q.copy();key(cam,"location",fr,p);key(cam,"rotation_euler",fr,q);key(cam.data,"lens",fr,lens)
    key(HR,"scale",fr,(35/lens,35/lens,1))
# ---- HUD
font=bpy.data.fonts.load([p for p in glob.glob("/System/Library/Fonts/*W6.ttc")][0])
M_txt=flat("HUD_Text",(1,1,1),2.8);M_acc=flat("HUD_Accent",(1,.55,.08),2.4);M_pan=flat("HUD_Panel",(.01,.02,.05),1,.62)
def txt(name,body,x,y,size,m=M_txt,al='LEFT'):
    cu=bpy.data.curves.new(name,'FONT');cu.body=body;cu.font=font;cu.size=size;cu.align_x=al;cu.materials.append(m)
    o=bpy.data.objects.new(name,cu);C("HUD").objects.link(o);o.parent=HR;o.location=(x,y,-2);o.visible_shadow=False;return o
def panel(name,x0,y0,x1,y1):
    o=mkobj(name,[(x0,y0,0),(x1,y0,0),(x1,y1,0),(x0,y1,0)],[(0,1,2,3)],M_pan,"HUD");o.parent=HR;o.location=(0,0,-2.02);o.visible_shadow=False;return o
hud=[panel("HUD_panel",-.99,-.535,-.42,-.305),txt("HUD_Date","",-.955,-.375,.052),txt("HUD_Height","",-.955,-.495,.105,M_acc)]
for o in hud:show(o,60,800)
CAP=[(62,128,"着工　2008年7月","地中深く杭を打ち、基礎をつくる"),(134,250,"鉄骨の組み立て開始","三角形の足もとから、上へ上へ"),
 (290,400,"上へいくほど円形に","三角形の断面が、少しずつ丸くなる"),(428,470,"東京タワーの333mを超える","2010年3月　日本一高い塔に"),
 (474,556,"展望台の取り付け","地上350mと450mにつくられる"),(562,645,"アンテナ塔を引き上げる","内部で組み立て、中心を通して上へ"),
 (650,694,"634mに到達","2011年3月18日"),(700,756,"竣工　2012年2月29日","クレーンが去り、塔が完成")]
for i,(a,b,t1,t2) in enumerate(CAP):
    w=max(len(t1)*.062,len(t2)*.044)+.07;x0=.99-w
    g=[panel(f"CapPanel{i}",x0,-.535,.99,-.375),txt(f"Cap{i}a",t1,x0+.035,-.442,.060),txt(f"Cap{i}b",t2,x0+.035,-.510,.043)]
    for o in g:
        x,y,z=o.location;show(o,a,b);key(o,"location",a,(x+.25,y,z));key(o,"location",a+10,(x,y,z))
for o in [panel("TitlePanel",-.78,-.01,.78,.23),txt("Title1","東京スカイツリー®が できるまで",0,.115,.088,M_txt,'CENTER'),txt("Title2","2008 – 2012",0,.03,.052,M_acc,'CENTER')]:show(o,6,56)
for i,o in enumerate([txt("End1","東京スカイツリー®",-.90,.20,.080),txt("End2","634 m",-.90,.055,.13,M_acc),txt("End3","2012年5月22日 開業",-.90,-.03,.050)]):show(o,815+i*8)
for a,b,t in((815,868,"ライティング「粋」"),(876,None,"ライティング「雅」")):show(txt("Light_"+t,t,.20,.14,.052),a,b)
# 粋（青）→ 雅（紫）
for m,c in((M_steel,(.45,.10,1)),(M_inner,(.50,.12,1)),(M_core,(.62,.22,1)),(M_deck,(.55,.2,1))):
    q=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs["Emission Color"]
    q.keyframe_insert("default_value",frame=862);q.default_value=(*c,1);q.keyframe_insert("default_value",frame=884)
def hud_update(scene,*_):
    fr=scene.frame_current;m=interp(DATE,fr);h=interp(TOTAL,fr)
    bpy.data.objects["HUD_Date"].data.body=f"{int(m//12)}年{int(m%12)+1}月"
    bpy.data.objects["HUD_Height"].data.body=f"{h:.0f} m"
bpy.app.handlers.frame_change_pre.append(hud_update)
# ---- glow
cg=bpy.data.node_groups.new("Glow","CompositorNodeTree");cg.interface.new_socket("Image",in_out='OUTPUT',socket_type='NodeSocketColor')
rl=cg.nodes.new("CompositorNodeRLayers");gl=cg.nodes.new("CompositorNodeGlare");go=cg.nodes.new("NodeGroupOutput")
print("GLARE",[(i.name,getattr(i,"default_value",None)) for i in gl.inputs])
gl.inputs["Type"].default_value="Bloom";gl.inputs["Threshold"].default_value=2.9;gl.inputs["Strength"].default_value=.55;gl.inputs["Size"].default_value=.45
cg.links.new(rl.outputs["Image"],gl.inputs["Image"]);cg.links.new(gl.outputs["Image"],go.inputs[0]);sc.compositing_node_group=cg
# ---- render
r=sc.render;r.engine='BLENDER_EEVEE';r.resolution_x=1920;r.resolution_y=1080
e=sc.eevee;e.taa_render_samples=24;e.use_raytracing=False;e.use_shadows=True;e.shadow_ray_count=1;e.use_fast_gi=True
try: sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
except Exception as x: print("VIEW",x)
print("VIEWT",sc.view_settings.view_transform,sc.view_settings.look)
r.image_settings.file_format='JPEG';r.image_settings.quality=95
if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:];sc.frame_set(1)
    if a[0]=="build": bpy.ops.wm.save_as_mainfile(filepath=HERE+"/skytree.blend")
    elif a[0]=="still":
        import time
        for x in a[2:]:
            sc.frame_set(int(x));r.filepath=f"{a[1]}/s{int(x):04d}.jpg";t=time.time();bpy.ops.render.render(write_still=True);print("T",x,round(time.time()-t,2))
    else:
        sc.frame_start,sc.frame_end=int(a[1]),int(a[2]);r.use_overwrite=False;r.filepath=HERE+"/frames/f_####";bpy.ops.render.render(animation=True)
