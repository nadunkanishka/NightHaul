# Fails on: holes, loose bits, a view that shows the back of a surface, faces pointing inward, more than one material, base not at ground.
import bpy,bmesh,sys,glob,os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
sys.path.insert(0,os.path.abspath(os.path.dirname(os.path.abspath(__file__))+'/..'))
from model_checks import backs_seen
bad=0
def test(o):
    bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update()
    loose=sum(not v.link_faces for v in bm.verts); thin=sum(f.calc_area()<1e-8 for f in bm.faces); multi=sum(len(e.link_faces)>2 for e in bm.edges)
    seen=set();isl=[];parts=[]
    for f0 in bm.faces:
        if f0 in seen: continue
        st=[f0];seen.add(f0);fs=[]
        while st:
            f=st.pop();fs.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g);st.append(g)
        parts.append(fs);op=sum(len(e.link_faces)==1 for f in fs for e in f.edges); vol=sum(f.verts[0].co.dot(f.verts[1].co.cross(f.verts[2].co)) for f in fs)
        isl.append((len(fs),op,vol))
    # parts that touch, directly or through others, make a group; a group that does not stand on the ground is floating
    V=[v.co.copy() for v in bm.verts]; I=[[tuple(v.index for v in f.verts) for f in fs] for fs in parts]; bm.verts.index_update(); left=I[:]; groups=[]
    while left:
        g=left.pop(0)
        while left:
            rest=BVHTree.FromPolygons(V,[x for u in left for x in u]); own=[j for j,u in enumerate(left) for _ in u]; a=BVHTree.FromPolygons(V,g)
            near={own[h] for _,h in a.overlap(rest)}|{own[h[2]] for k in {k for x in g for k in x} for h in rest.find_nearest_range(V[k],.01)}
            near|={j for j,u in enumerate(left) if j not in near and any(a.find_nearest(V[k],.01)[0] for x in u for k in x)}
            if not near: break
            g=g+[x for j in near for x in left[j]]; left=[u for j,u in enumerate(left) if j not in near]
        groups.append(g)
    flo=sum(min(V[k].z for x in g for k in x)>.05 for g in groups)
    n=[c.vector for c in o.data.corner_normals]; back=sum(o.data.polygons[i//3].normal.dot(n[i])<-.2 for i in range(len(n)))
    inv=sum(v<0 and op==0 for _,op,v in isl); specks=sum(op==0 and k<14 for k,op,_ in isl); z=min(v.co.z for v in bm.verts)
    return dict(loose=loose,thin=thin,multi=multi,inward=inv,specks=specks,floating=flo,back=int(back>=len(n)*.01)),z
def box(o): v=np.array([x.co for x in o.data.vertices]); return v.min(0),v.max(0)
names = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
src = os.path.abspath(os.path.dirname(os.path.abspath(__file__))+'/../build/Nature')
files = {os.path.basename(p)[:-6]: p for p in sorted(glob.glob(src+'/*.blend')) if not os.path.basename(p).startswith('Review_')}
if not files or set(names) - set(files): sys.exit(f'Not in {src}: {sorted(set(names) - set(files)) or "any model"}')
for nm,p in files.items():
    if names and nm not in names: continue
    bpy.ops.wm.open_mainfile(filepath=p); O=bpy.data.objects; lod=sorted([o for o in O if o.name.startswith(f'SM_{nm}_LOD')],key=lambda o:o.name); col=[o for o in O if o.name.startswith(f'COL_{nm}_')]
    why=[]; tris=[len(o.data.polygons) for o in lod]
    if len(lod)+len(col)!=len(O) or len(lod)<3: why.append('objects')
    for i,o in enumerate(lod):
        r,z=test(o); why+=[f'LOD{i} {k} {v}' for k,v in r.items() if v and (i==0 or k in('loose','thin','back','inward'))]
        if i==0 and (seen:=backs_seen([o]))>1: why.append('LOD0 %.1f%% of the view is a back'%seen)
        if i==0 and not -.3<z<=.02: why.append('base %.2f'%z)
        if len(o.data.materials)!=1 or tuple(o.scale)!=(1,1,1) or o.location.length>0: why.append(f'LOD{i} material/origin')
        a,b=box(lod[0]),box(o); e=np.abs(np.r_[a[0]-b[0],a[1]-b[1]]).max()/(a[1]-a[0]).max()
        if e>.10: why.append(f'LOD{i} outline off {e:.2f}')
        if i and tris[i]>tris[i-1]*.75: why.append(f'LOD{i} not lighter')
        w=o.data.color_attributes.get('VC_Wind')
        if w: q=np.empty(len(o.data.vertices)*4,'f4'); w.data.foreach_get('color',q); q=q.reshape(-1,4)
        if w and (not np.isfinite(q).all() or q.min()<0 or q.max()>1 or q[:,0].max()<.8): why.append(f'LOD{i} wind')
    T=None
    for o in col:   # closed, bulging outwards only, light, and never far outside the model
        bm=bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
        if any(len(e.link_faces)!=2 for e in bm.edges) or len(bm.faces)>255: why.append(o.name+' open/heavy')
        v=np.array([x.co for x in bm.verts]); n=np.array([f.normal for f in bm.faces]); c=np.array([f.verts[0].co for f in bm.faces])
        if ((v[None]-c[:,None])*n[:,None]).sum(2).max()>.004: why.append(o.name+' not convex')
        def outside(x):     # follow three rays out and count skins left against skins entered; layers may overlap
            n=0
            for d in (Vector((.31,.17,.93)),Vector((-.52,.61,.60)),Vector((.77,-.62,.13))):
                d=d.normalized(); p=x.copy(); w=0
                for _ in range(60):
                    q,nq,_,s=T.ray_cast(p,d)
                    if q is None: break
                    w+=1 if d.dot(nq)>0 else -1; p=q+d*1e-4
                n+=w<=0
            return n>=2
        T=T or BVHTree.FromPolygons([x.co for x in lod[0].data.vertices],[tuple(f.vertices) for f in lod[0].data.polygons])
        far=0
        for x in [f.calc_center_median() for f in bm.faces]+[x.co for x in bm.verts]:
            q,nq,_,dist=T.find_nearest(x)
            if x.z>.02 and dist>max(far,.10) and outside(x): far=dist   # only points outside the model count
        if far>.16: why.append(o.name+' %.2f away'%far)
    bad+=bool(why); print('Q','FAIL' if why else 'ok  ',nm,tris,len(col),'boxes',', '.join(why))
print('Q FAILED',bad)
sys.exit(bad>0)
