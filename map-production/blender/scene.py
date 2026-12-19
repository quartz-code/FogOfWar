import bpy as b, numpy as np, math, random as r,os,time
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1])
r.seed(44)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
s.cycles.samples=int(os.getenv('SAMPLES','4'))
s.cycles.max_bounces=2
s.cycles.use_denoising=False
s.render.resolution_x=s.render.resolution_y=int(os.getenv('SIZE','2200'))
s.render.resolution_percentage=100
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=b.data.worlds.new('Overcast')
s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.57,.69,.85,1)
s.world.node_tree.nodes.get('Background').inputs[1].default_value=.82
b.ops.object.light_add(type='SUN',rotation=(.76,-.55,-.34))
sun=b.context.object
sun.data.energy=4
sun.data.angle=.14
b.ops.object.camera_add(location=(0,0,500))
s.camera=b.context.object
s.camera.data.type='ORTHO'
s.camera.data.ortho_scale=1100
s.camera.data.clip_end=1200
def mat(c,name='pigment',tex=None):
 m=b.data.materials.new(name)
 m.use_nodes=True
 n=m.node_tree.nodes
 link=m.node_tree.links.new
 bs=n.get('Principled BSDF')
 bs.inputs[0].default_value=(*c,1)
 bs.inputs['Roughness'].default_value=.82
 if tex:
    a=n.new('ShaderNodeTexImage')
    a.image=b.data.images.load(str(Path('render/'+tex+'.png').resolve()))
    uv=n.new('ShaderNodeTexCoord')
    link(uv.outputs['Generated'],a.inputs[0])
    link(a.outputs[0],bs.inputs[0])
    if tex=='land':
        mul=n.new('ShaderNodeVectorMath');mul.operation='SCALE';mul.inputs['Scale'].default_value=57
        link(uv.outputs['Generated'],mul.inputs[0])
        for ch in ['disp','rough']:
            im=n.new('ShaderNodeTexImage');im.image=b.data.images.load(str(Path('assets/aerial_grass_rock_'+ch+'_1k.jpg').resolve()));im.image.colorspace_settings.name='Non-Color'
            link(mul.outputs[0],im.inputs[0])
            if ch=='rough':link(im.outputs[0],bs.inputs['Roughness'])
            else:
                bump=n.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.12
                link(im.outputs[0],bump.inputs['Height']);link(bump.outputs[0],bs.inputs['Normal'])
    else:bs.inputs['Roughness'].default_value=.31
 return m
def mesh(name,v,f,m,indices=[]):
 g=b.data.meshes.new(name)
 g.from_pydata(v,[],f)
 for a in m:g.materials.append(a)
 if len(indices):g.polygons.foreach_set('material_index',np.int32(indices))
 return g
def put(g,p=(0,0,0),angle=0,k=1):
 o=b.data.objects.new(g.name,g)
 s.collection.objects.link(o);o.location=p;o.rotation_euler.z=angle;o.scale=(k,k,k)
 return o
data=np.load('render/site.npz')
h=data['height']
def z(x,y):return h[min(549,int((550-y)/2)),min(549,int((x+550)/2))]
ys,xs=np.indices(h.shape)
ids=np.arange(h.size).reshape(h.shape)[:-1,:-1].flatten()
g=mesh('Escarpment',np.stack([xs*2-550,550-ys*2,h],2).reshape(-1,3).tolist(),(ids[:,None]+[0,550,551,1]).tolist(),[mat((1,1,1),'Soil','land')])
g.polygons.foreach_set('use_smooth',np.ones(len(ids),bool));put(g)
put(mesh('Narew',[(-550,-550,73),(550,-550,73),(550,550,73),(-550,550,73)],[(0,1,2,3)],[mat((0,0,0),'Channel','river')]))
timber=mat((.102,.062,.032))
def face(points,i):
 j=len(v);v.extend(points);f.append(tuple(range(j,len(v))));idx.append(i)
def beam(p,q,w,i):
 a=np.array(p);d=np.array(q)-a
 u=np.cross(d,[.1,1,.1]);u*=w/np.linalg.norm(u)
 t=np.cross(d,u);t*=w/np.linalg.norm(t)
 ring=[a+u,a+t,a-u,a-t]
 for j,b0 in enumerate(ring):
    c=ring[j-1];face([c,b0,b0+d,c+d],i)
trees=[]
for variant in range(24):
 green=variant%4==0
 col=np.array(r.choice([(.37,.19,.035),(.26,.26,.06),(.47,.32,.052),(.32,.107,.026),(.16,.18,.046)])) if not green else np.array([.037,.091,.044])
 v=[];f=[];idx=[]
 beam([0,0,0],[.1,0,13],.27,0)
 for j in range(40):
    a=j*2.4
    level=j/40
    rad=(1-level)*3.3 if green else 4*math.sin(1.05+level*2)
    rad*=r.uniform(.45,1.1)
    p=np.array([rad*math.sin(a),rad*math.cos(a),4+level*12 if green else 7+level*7])
    beam((0,0,p[2]-2),p,.084,0)
    for k in range(23):
        center=p+np.array([r.gauss(0,.66),r.gauss(0,.69),r.gauss(0,.73)])
        face([center+[r.uniform(-.91,.91),r.uniform(-.91,.91),r.uniform(-.91,.91)] for l in range(3)],r.randint(1,4))
 trees.append(mesh('Crown',v,f,[timber]+[mat(col*t) for t in [.5,.86,1.23,1.55]],idx))
mask=data['trees']
for i in range(17040):
 x,y=r.uniform(-544,544),r.uniform(-544,544)
 m=mask[int((550-y)/1.5),int((550+x)/1.5)]
 if m>r.random():
    put(r.choice(trees),(x,y,z(x,y)-1),r.random()*6.28,r.uniform(.22,1.23) if m<.7 else r.uniform(.72,1.36))
tiles=[mat(c) for c in [(.29,.085,.043),(.12,.102,.08),(.44,.19,.075),(.17,.18,.16),(.38,.255,.118)]]
lime=mat((.61,.51,.34))
for x,y,t,l,w,j in data['houses']:
 v=[];f=[];idx=[]
 a=l/2;d=w/2;u=3 if not j else 2.5
 for k in [-1,1]:
    face([(a*k,-d,-2),(a*k,d,-2),(a*k,d,u),(a*k,0,u+2),(a*k,-d,u)],1)
    face([(-a,d*k,-2),(a,d*k,-2),(a,d*k,u),(-a,d*k,u)],1)
    edge=d*k*1.14;ridge=a+.4
    face([(-ridge,edge,u),(ridge,edge,u),(ridge,0,u+2.25),(-ridge,0,u+2.25)],2)
    for m in np.arange(-a+1,a,2.4):
        face([(m,d*k*1.01,1),(m+1,d*k*1.01,1),(m+1,d*k*1.01,2.2),(m,d*k*1.01,2.2)],0)
    for m in np.arange(-a,a,.81):beam([m,edge,u],[m,0,u+2.25],.045,0)
 beam([-ridge,0,u+2.25],[ridge,0,u+2.25],.14,0)
 if j==0:
    beam([a/2,.61,3],[a/2,.61,6.1],.57,1)
    for m in range(-10,11,2):beam([m,-8,-1],[m,-8,1.4],.11,0)
    for m in [.4,1]:beam([-10,-8,m],[10,-8,m],.1,0)
 put(mesh('Zagroda',v,f,[timber,lime if j==0 else timber,r.choice(tiles)],idx),(x,y,z(x,y)),math.radians(t))
b.ops.file.pack_all()
b.ops.wm.save_as_mainfile(filepath=str(Path('render/Serock.blend').resolve()),compress=True)
s.render.filepath=str(Path('render/orthographic.png').resolve())
b.ops.render.render(write_still=True)
