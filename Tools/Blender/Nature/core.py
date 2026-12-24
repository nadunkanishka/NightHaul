"""Shared tools for the Night Haul nature set: colours, distance shapes, and the Asset class that makes the
distance versions (LOD0 near ... LOD3 far), the hit boxes and the wind data together with the model."""
import bpy, bmesh, math, copy
import numpy as np, openvdb

# ---------- colours (linear). One palette picture and one material for the whole set. New colours go at the end. ----------
PAL = dict(pine=(.030,.135,.088), pine_dk=(.014,.066,.050), leaf=(.082,.200,.050), leaf_dk=(.040,.118,.038),
    willow=(.105,.180,.055), willow_dk=(.050,.100,.036), orange=(.560,.150,.028), gold=(.640,.330,.045), rust=(.300,.070,.026),
    bark=(.135,.070,.046), bark_dk=(.062,.034,.026), deadwood=(.175,.140,.122), wood=(.520,.300,.145), wood_dk=(.360,.180,.080),
    birch=(.600,.565,.520), hollow=(.013,.011,.014), rock=(.205,.196,.216), rock_dk=(.102,.093,.105), moss=(.125,.215,.036),
    snow=(.700,.745,.820), grass=(.110,.215,.045), grass_dk=(.055,.130,.036), fern=(.050,.175,.055), berry=(.807,.098,.072), cap=(.600,.330,.170),
    cactus=(.070,.200,.085), cactus_dk=(.036,.120,.056), spine=(.640,.520,.320), pink=(.620,.090,.230), pink_dk=(.360,.040,.140), agave=(.120,.230,.165), agave_dk=(.060,.130,.095),
    palm=(.070,.210,.060), palm_dk=(.030,.110,.036), palmbark=(.235,.150,.095), maize=(.095,.220,.050), maize_dk=(.050,.130,.034), cob=(.720,.420,.060), husk=(.260,.330,.100),
    wheat=(.620,.390,.115), wheat_dk=(.400,.235,.065), lily=(.060,.190,.075), lily_dk=(.026,.090,.040), petal=(.105,.170,.480), petal_dk=(.050,.085,.290), pollen=(.740,.420,.050),
    lime=(.140,.235,.055), lime_dk=(.070,.145,.038), amber=(.480,.215,.040), yucca=(.330,.300,.060), yucca_dk=(.180,.160,.036))
NAMES = list(PAL); GRID = 8

def palette():
    im = bpy.data.images.new('T_Nature_Palette', 64, 64); px = np.ones((64, 64, 4), 'f4')
    for i, n in enumerate(NAMES):
        c = np.array(PAL[n]); s = np.where(c < .0031308, c*12.92, 1.055*c**(1/2.4)-.055)
        y, x = divmod(i, GRID); px[y*8:y*8+8, x*8:x*8+8, :3] = s
    im.pixels.foreach_set(px.ravel()); im.pack(); return im

def material():
    m = bpy.data.materials.new('M_Nature'); m.use_nodes = True; nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); t = nt.nodes.new('ShaderNodeTexImage')
    t.image = palette(); t.interpolation = 'Closest'; t.location = (-320, 200)
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .8
    return m

# ---------- distance shapes: P is (N,3), result is (N,) and negative inside ----------
def smin(a, b, k):
    h = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-h*h*k*.25
def smax(a, b, k): return -smin(-a, -b, k)
def ell(P, c, r):
    q = (P-np.array(c, 'f4'))/np.array(r, 'f4'); k0 = np.linalg.norm(q, axis=1)+1e-6
    return k0*(k0-1)/(np.linalg.norm(q/np.array(r, 'f4'), axis=1)+1e-6)
SIDES = 6
def sided(q, t, n):
    """Turn a round radius q at angle t into an n-sided one with narrow corners."""
    m = math.pi/n; ph = np.abs(np.mod(t, 2*m)-m); return q*np.cos(smin(ph, np.float32(m*.95), m*.14))*(1+.55*(1-math.cos(m)))
def cone(P, a, b, ra, rb):
    """Tapered limb with flat sides and narrow rounded corners."""
    a, b = np.array(a, 'f4'), np.array(b, 'f4'); d = b-a; L = np.linalg.norm(d); ax = d/L; q = P-a; al = q@ax; t = np.clip(al/L, 0, 1)
    ref = np.array([1, 0, 0], 'f4') if abs(ax[0]) < .8 else np.array([0, 0, 1], 'f4'); u = ref-ax*(ref@ax); u /= np.linalg.norm(u); w = np.cross(ax, u)
    x, y = q@u, q@w; flat = sided(np.hypot(x, y), np.arctan2(y, x), SIDES)
    return np.hypot(flat, al-t*L)-(ra+(rb-ra)*t)
def path(P, pts, rad, k=.05):
    d = None
    for i in range(len(pts)-1):
        e = cone(P, pts[i], pts[i+1], rad[i], rad[i+1]); d = e if d is None else smin(d, e, k)
    return d
def curve(ctrl, n):
    """Catmull-Rom through control rows (x,y,z,r); returns points and radii."""
    c = np.array(ctrl, float); c = np.vstack([2*c[0]-c[1], c, 2*c[-1]-c[-2]]); out = []
    for i in range(1, len(c)-2):
        for t in np.linspace(0, 1, n, endpoint=False):
            p0, p1, p2, p3 = c[i-1:i+3]
            out.append(.5*(2*p1+(p2-p0)*t+(2*p0-5*p1+4*p2-p3)*t*t+(3*p1-p0-3*p2+p3)*t**3))
    out = np.array(out+[c[-2]]); return out[:, :3], np.maximum(out[:, 3], .01)
def grad(f, P, e=.004):
    return np.stack([f(P+o)-f(P-o) for o in np.eye(3, dtype='f4')*e], 1)/(2*e)
def unit(v): v = np.asarray(v, float); return v/(np.linalg.norm(v)+1e-12)
def frame(ax):
    ax = unit(ax); u = unit(np.cross(ax, [0, 0, 1] if abs(ax[2]) < .9 else [1, 0, 0])); return u, np.cross(ax, u)
def ngon(n, turn=0): a = np.arange(n)*2*math.pi/n+turn; return np.stack([np.cos(a), np.sin(a)], 1)

Q = (1, .45, .17, .055)          # triangles kept in each distance version
CRISP = (24, 28, 36, 45)         # edges sharper than this many degrees stay hard

def islands(F, nv):
    """Group id of every triangle; triangles that share a point share a group."""
    g = np.arange(nv)
    while True:
        m = g[F].min(1); h = g.copy(); [np.minimum.at(h, F[:, i], m) for i in range(3)]; h = h[h]
        if (h == g).all(): return g[F[:, 0]]
        g = h

class Asset:
    def __init__(s, seed, lods=4):
        s.rng = np.random.default_rng(seed); s.parts = [[] for _ in range(lods)]; s.hulls = []; s.flut = None; s.n = 0; s.late, s.moss = [], []    # late: snow, moss: moss; laid on a copy when a version wants it
    def copy(s): b = copy.copy(s); b.parts = [list(p) for p in s.parts]; b.hulls = list(s.hulls); return b
    def wind(s, f=None):
        """How much the next parts flutter: f(points) gives 0 (still) to 1 (tip). None is stiff wood."""
        s.flut = f; s.n += 1
    def add(s, v, faces, col, L=0, crisp=None):
        if L >= len(s.parts) or not len(faces): return
        crisp = CRISP[L] if crisp is None else crisp
        v = np.asarray(v, float); F = np.asarray(faces); fn = np.cross(v[F[:, 1]]-v[F[:, 0]], v[F[:, 2]]-v[F[:, 0]]); un = fn/(np.linalg.norm(fn, axis=1)[:, None]+1e-12)
        at = [[] for _ in v]; [at[i].append(k) for k, t in enumerate(F) for i in t]; lim = min(math.cos(math.radians(crisp)), .999); N = np.zeros((len(F), 3, 3))
        for k, t in enumerate(F):
            for c, i in enumerate(t): g = np.array(at[i]); N[k, c] = fn[g[un[g]@un[k] >= lim]].sum(0)
        N = (N/(np.linalg.norm(N, axis=2)[..., None]+1e-12)).reshape(-1, 3)
        w = np.zeros((len(v), 2)); w[:, 1] = (s.n*.618) % 1
        if s.flut: 
            with np.errstate(invalid='ignore'): w[:, 0] = np.nan_to_num(np.clip(s.flut(v), 0, 1))     # below the start of a curve there is no flutter
        s.parts[L].append((v, F, N, col, w))
    def solid(s, f, lo, hi, vox, tris, col, last=9, speck=0, base=None):
        """Turn a distance shape into light meshes: sample, thin out, snap back on the surface; then thin again for each distance."""
        lo = np.array(lo, 'f4')-2*vox; dim = np.ceil((np.array(hi)+2*vox-lo)/vox).astype(int)+1
        B = 8; nb = -(-dim//B); mid = np.stack(np.meshgrid(*[lo[i]+(np.arange(nb[i], dtype='f4')*B+(B-1)/2)*vox for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
        dm = np.concatenate([f(q) for q in np.array_split(mid, max(1, len(mid)//200000))]); full = np.repeat(np.repeat(np.repeat(dm.reshape(nb), B, 0), B, 1), B, 2)[:dim[0], :dim[1], :dim[2]]; near = np.abs(full) < B*vox*1.8
        ix = np.argwhere(near); P = lo+ix.astype('f4')*vox; D = full.astype('f4').copy()
        D[near] = np.concatenate([f(q) for q in np.array_split(P, max(1, len(P)//200000))])
        b = min(D[0].min(), D[-1].min(), D[:, 0].min(), D[:, -1].min(), D[:, :, 0].min(), D[:, :, -1].min())
        assert b > 0, f'shape leaves its box ({b:.2f})'
        g = openvdb.FloatGrid(9.); g.copyFromArray(D); p, _, q = g.convertToPolygons(0., 0.); v, fs = lo+p*vox, q
        for L in range(min(len(s.parts), last+1)):
            v, fs = s.thin(v, fs, max(12, tris*Q[L]))
            if L < 2:
                for _ in range(3): G = grad(f, v); v = v-(np.clip(f(v), -vox, vox)/np.maximum((G*G).sum(1), .2))[:, None]*G
            v, fs = s.clean(v, fs, vox*.05)
            if L == 0:
                G = grad(f, v); fn = np.cross(v[fs[:, 1]]-v[fs[:, 0]], v[fs[:, 2]]-v[fs[:, 0]])
                if (fn*G[fs].mean(1)).sum() < 0: fs = fs[:, ::-1]
            g = islands(fs, len(v)); k, c = np.unique(g, return_counts=True); ok = c >= max(4, speck*(L == 0))
            for j in np.flatnonzero(ok):    # drop flakes that turned inside out, and snow that floats above its base or is buried in it
                t = v[fs[g == k[j]]].astype(float); t -= t.mean((0, 1)); ok[j] = np.einsum('ij,ij', t[:, 0], np.cross(t[:, 1], t[:, 2])) > 0 and (base is None or np.ptp(np.clip(base(v[np.unique(fs[g == k[j]])].astype('f4')), -.012, .012)) > .0239)
            keep = np.isin(g, k[ok]); used, inv = np.unique(fs[keep], return_inverse=True)
            v, fs = v[used], inv.reshape(-1, 3); s.add(v, fs, col, L)
            if not len(fs): break
    def thin(s, v, faces, tris):
        me = bpy.data.meshes.new('t'); me.from_pydata(np.asarray(v).tolist(), [], np.asarray(faces).tolist()); o = bpy.data.objects.new('t', me)
        bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, tris/(len(faces)*(len(faces[0])-2)))
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        v = np.array([x.co for x in e.vertices], 'f4'); fs = np.array([(x.vertices[0], x.vertices[i], x.vertices[i+1]) for x in e.polygons for i in range(1, len(x.vertices)-1)])
        bpy.data.objects.remove(o); bpy.data.meshes.remove(me); return v, fs
    def clean(s, v, fs, dist):
        _, i, c = np.unique(np.sort(fs, 1), axis=0, return_inverse=True, return_counts=True); fs = fs[c[i.ravel()] == 1]    # two faces on the same points: a pinched flake, drop both
        bm = bmesh.new(); bv = [bm.verts.new(x) for x in v.tolist()]; [bm.faces.new([bv[i] for i in t]) for t in fs.tolist()]
        bmesh.ops.dissolve_degenerate(bm, dist=dist, edges=bm.edges); bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len(e.link_faces) > 2]); bm.verts.index_update()    # surfaces that only touch along an edge come apart
        v = np.array([x.co for x in bm.verts], 'f4'); fs = np.array([[x.index for x in t.verts] for t in bm.faces]); bm.free(); return v, fs
    def loft(s, rings, col, start=None, end=None, closed=True, out=None, core=None, crisp=None, on=(0,)):
        """Skin over rings of points; start/end close the shape with a point. Faces turn towards `out`, else away from `core`. `on` lists the distance versions it joins."""
        R = np.asarray(rings, float); nr, ns = R.shape[:2]; v = list(R.reshape(-1, 3)); fs = []
        for i in range(nr-1):
            for j in range(ns if closed else ns-1):
                a, b = i*ns+j, i*ns+(j+1) % ns; fs += [(a, b, b+ns), (a, b+ns, a+ns)]
        if start is not None: v.append(start); fs += [(len(v)-1, (j+1) % ns, j) for j in range(ns if closed else ns-1)]
        if end is not None: v.append(end); o = (nr-1)*ns; fs += [(len(v)-1, o+j, o+(j+1) % ns) for j in range(ns if closed else ns-1)]
        v = np.array(v); F = np.array(fs); fn = np.cross(v[F[:, 1]]-v[F[:, 0]], v[F[:, 2]]-v[F[:, 0]])
        keep = np.linalg.norm(fn, axis=1) > 1e-9; F, fn = F[keep], fn[keep]
        if out is not None: flip = (fn@np.asarray(out, float)).sum() < 0
        else: c = R[0 if start is None else -1].mean(0) if core is None else np.asarray(core); flip = ((v[F].mean(1)-c)*fn).sum() < 0
        if flip: F = F[:, ::-1]
        for L in on: s.add(v, F, col, L, crisp)
    def leaf(s, rings, col, end, up):
        """Thin leaf from rings of side, top, side, bottom: two skins, so its edge stays crisp. Far away it becomes one bent diamond."""
        R = np.asarray(rings, float); up = np.asarray(up, float); top, bot = col if isinstance(col, tuple) else (col, col)
        wide = 1+int(np.argmax(np.linalg.norm(R[1:, 0]-R[1:, 2], axis=1))) if len(R) > 1 else 0
        for L, q in ((0, R), (1, R[sorted({0, wide})] if len(R) < 8 else R[[0, 1, *range(3, len(R), 4)]])):
            if L > s.last: return
            s.loft(q[:, :3], top, end=end, closed=False, out=up, on=(L,)); s.loft(q[:, [2, 3, 0]], bot, end=end, closed=False, out=-up, on=(L,))
        m = R[wide].mean(0); k = np.clip(.032/np.linalg.norm(R[wide, 0]-m), .72, 1.3)    # narrow leaves widen, or they break into dots on the screen
        v = np.array([R[0].mean(0), m+(R[wide, 0]-m)*k, end, m+(R[wide, 2]-m)*k]); F = np.array([(0, 1, 3), (1, 2, 3)])
        if np.cross(v[1]-v[0], v[3]-v[0])@up < 0: F = F[:, ::-1]
        for L in range(2, min(3, s.last)+1): s.add(v, F, top, L, 80); s.add(v, F[:, ::-1], bot, L, 80)
    def blade(s, P, W, sd, col, us, th=.012, fold=.25):
        """Leaf along the line P(u) with half width W(u); fold lifts the edges (or drops them when negative)."""
        R, up = [], np.zeros(3); sd = unit(sd)
        for u in us:
            t = unit(np.asarray(P(u+.01))-P(max(0, u-.01))); n = np.cross(t, sd); n = unit(n); c, w = np.asarray(P(u), float), W(u); up += n
            R.append([c+sd*w+n*fold*w, c+n*th*.4, c-sd*w+n*fold*w, c-n*th])
        s.leaf(R, col, np.asarray(P(1), float), up)
    def ball(s, c, r, col, seg=8, crisp=80):
        for L, n, ts in ((0, seg, (.6, 1.25, 1.9, 2.55)), (1, 5, (1.05, 2.1))):
            a = np.arange(n)*2*math.pi/n
            s.loft([[(c[0]+r*math.sin(t)*math.cos(x), c[1]+r*math.sin(t)*math.sin(x), c[2]-r*math.cos(t)) for x in a] for t in ts], col, (c[0], c[1], c[2]-r), (c[0], c[1], c[2]+r), crisp=crisp, on=(L,))
    def rings(s, c, ax, r, col=('wood', 'wood_dk'), seg=20):
        """Sawn wood face with growth rings, facing along ax. Far away it is one plain disc."""
        ax = unit(ax); u, w = frame(ax); c = np.array(c, float); edge = [1, .74, .64, .38, .28]
        circ = lambda q, n: [c+q*r*(math.cos(x)*u+math.sin(x)*w) for x in np.arange(n)*2*math.pi/n]
        for i in range(4): s.loft([circ(edge[i], seg), circ(edge[i+1], seg)], col[i % 2], out=ax)
        s.loft([circ(.28, seg)], col[0], end=c, out=ax); s.loft([circ(1, 8)], col[0], end=c, out=ax, on=(1, 2))
    def tube(s, p, r, col, sec=6, cap=(0, 0), on=(0,), crisp=None):
        """Skin around a line. sec: number of sides, or (N,2) outline. cap: how far each end point sticks out, in radii."""
        p = np.asarray(p, float); sec = ngon(sec) if isinstance(sec, int) else np.asarray(sec); T = np.gradient(p, axis=0); u, w = frame(T[0]); R = []
        for i in range(len(p)): t = unit(T[i]); u = unit(u-t*(u@t)); w = np.cross(t, u); R.append(p[i]+r[i]*(sec[:, :1]*u+sec[:, 1:]*w))
        s.loft(R, col, p[0]-unit(T[0])*r[0]*cap[0], p[-1]+unit(T[-1])*r[-1]*cap[1], on=on, crisp=crisp)
    def stem(s, p, r, col, sides=6, cap=(0, .5)):
        """A thin stem in every distance version, with fewer rings and sides each time.
        `least` is the smallest radius: a far stem thinner than a pixel breaks into dashes on the screen."""
        for L, (k, n, least) in enumerate(((1, sides, 0), (.6, max(4, sides-2), .008), (.3, 3, .014), (0, 3, .022))):
            i = np.unique(np.linspace(0, len(p)-1, max(2, int(len(p)*k))).round().astype(int)); s.tube(np.asarray(p)[i], np.maximum(np.asarray(r)[i], least), col, n, cap, (L,))
    def hull(s, pts): s.hulls.append(np.asarray(pts, float))
    def post(s, p, r, step=1, grow=1.):
        """Hit boxes that follow a bent limb: one flat-sided block for each stretch."""
        p, r = np.asarray(p, float), np.asarray(r, float); i = list(range(0, len(p)-1, step))+[len(p)-1]
        for a, b in zip(i, i[1:]):
            u, w = frame(p[b]-p[a]); g = ngon(8, math.pi/8); s.hull(np.vstack([p[k]+grow*r[k]*(g[:, :1]*u+g[:, 1:]*w) for k in (a, b)]))
    def build(s, name, mat, cmap={}):
        sc = bpy.context.scene; cl = [bpy.data.collections.new(n) for n in ('LODs', 'Hitboxes')]; [sc.collection.children.link(c) for c in cl]; out = []; H = max(p[0][:, 2].max() for p in s.parts[0])
        for L, parts in enumerate(s.parts):
            k = np.cumsum([0]+[len(p[0]) for p in parts]); v = np.vstack([p[0] for p in parts]); F = np.vstack([p[1]+o for p, o in zip(parts, k)])
            me = bpy.data.meshes.new(f'SM_{name}_LOD{L}'); me.from_pydata(v.tolist(), [], F.tolist()); uv = me.uv_layers.new(name='UVMap')
            c = np.concatenate([np.full(len(p[1])*3, NAMES.index(cmap.get(p[3], p[3]))) for p in parts])
            uv.data.foreach_set('uv', np.stack([(c % GRID+.5)/GRID, (c//GRID+.5)/GRID], 1).astype('f4').ravel())
            if s.sway:   # red: bend with height, green: flutter, blue: each clump's own timing
                w = np.vstack([p[4] for p in parts]); vc = me.color_attributes.new('VC_Wind', 'FLOAT_COLOR', 'POINT')
                vc.data.foreach_set('color', np.column_stack([np.clip(v[:, 2]/H, 0, 1)**1.6, w, np.ones(len(v))]).astype('f4').ravel())
            me.shade_smooth(); me.normals_split_custom_set(np.vstack([p[2] for p in parts]).tolist()); me.materials.append(mat); me.validate()
            o = bpy.data.objects.new(me.name, me); cl[0].objects.link(o); o.hide_viewport = o.hide_render = L > 0; out.append(o)
        for i, pts in enumerate(s.hulls):
            bm = bmesh.new(); [bm.verts.new(p) for p in pts]; h = bmesh.ops.convex_hull(bm, input=bm.verts)
            bmesh.ops.delete(bm, geom=list({x for x in h['geom_interior']+h['geom_unused'] if isinstance(x, bmesh.types.BMVert)}), context='VERTS')
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(f'COL_{name}_{i+1:02d}'); bm.to_mesh(me); bm.free()
            o = bpy.data.objects.new(me.name, me); cl[1].objects.link(o); o.display_type = 'WIRE'; o.hide_viewport = o.hide_render = True
        return out
    sway = True; last = 9    # last: farthest distance version that still shows the next leaves
