"""Pine, common tree, birch, willow, their bare versions, and bushes."""
import math
import numpy as np
from core import smin, smax, ell, path, cone, curve, grad, unit

V = lambda *x: np.array(x, float)
def roots(r, n, rng, reach=2.1, z=.45, at=(0, 0)):
    a0 = rng.uniform(0, 6.28); out = []; o = V(*at, 0)
    for i in range(n):
        a = a0+i*6.283/n+rng.uniform(-.25, .25); L = r*reach*rng.uniform(.8, 1.15); d = V(math.cos(a), math.sin(a), 0)
        out.append((np.vstack([d*r*.35+[0, 0, z], d*L*.62+[0, 0, z*.22], d*L+[0, 0, -.12]])+o, [r*.52, r*.36, r*.17]))
    return out
def wood(limbs, rts=(), k=.11, cut=None):
    B = [(np.min(p-np.max(r), 0)-.3, np.max(p+np.max(r), 0)+.3) for p, r in limbs]
    def f(P):
        d = np.full(len(P), 9., 'f4')
        for (p, r), (a, b) in zip(limbs, B):    # each limb only matters near itself; far off a rough distance is enough
            out = np.linalg.norm(np.maximum(np.maximum(a-P, P-b), 0), axis=1); m = out < .25; e = (out+.25).astype('f4')
            if m.any(): e[m] = path(P[m], p, r)
            d = smin(d, e, k)
        for p, r in rts: d = smin(d, path(P, p, r), k*1.3)
        d = smax(d, -.15-P[:, 2], .03)
        return cut(P, d) if cut else d
    return f
def gem(P, c, r, k=.03, n=11):
    """A lump made of flat cuts with narrow bevels; the cuts are turned differently for every lump."""
    c, r = np.array(c, 'f4'), np.array(r, 'f4'); q = (P-c)/r; a0 = float(abs(c@np.array([12.99, 78.2, 37.7]))) % 6.28; d = None
    for i in range(n):
        z = 1-2*(i+.5)/n; s = math.sqrt(1-z*z); t = a0+i*2.39996; e = q@np.array([s*math.cos(t), s*math.sin(t), z], 'f4')-(.88+.07*math.sin(a0*7+i*2.1)); d = e if d is None else smax(d, e, k)
    return d*r.min()
def lobes(c, r, n, rng, sub=.54, low=-.35):
    """One leafy clump: a core with lumps set over it."""
    c, r = np.array(c, float), np.array(r, float); out = [(c, r*.86)]; a0 = rng.uniform(0, 6.28)
    for i in range(n):
        z = 1-(1-low)*(i+.5)/n; a = a0+i*2.39996; s = math.sqrt(1-z*z); d = np.array([s*math.cos(a), s*math.sin(a), z])
        q = sub*rng.uniform(.82, 1.18); out.append((c+d*r*(1.02-q*.62), r.mean()*q*np.array([1, 1, .86])))
    return out
def cloud(ls, k=.09, floor=None):
    def f(P):
        d = None
        for c, r in ls: e = gem(P, c, r); d = e if d is None else smin(d, e, k)
        return d if floor is None else smax(d, floor-P[:, 2], .12)
    return f
def span(items, pad=.12):
    """Box around limbs (points, radii) or lumps (centre, radii)."""
    lo = np.min([np.min(np.asarray(p)-np.max(r), 0) if np.ndim(p) > 1 else np.asarray(p)-r for p, r in items], 0); hi = np.max([np.max(np.asarray(p)+np.max(r), 0) if np.ndim(p) > 1 else np.asarray(p)+r for p, r in items], 0)
    return lo-pad, hi+pad
def snow_on(a, f, lo, hi, h, vox, tris, low=.30, speck=14):
    """Snow lies where the shape looks up: lift the shape, keep only what then sticks out, and let it sink in a little."""
    up = np.array([0, 0, h], 'f4')
    a.solid(lambda P: smax(f(P-up)+h*low, -f(P)-h*low*.85, .008), lo, np.asarray(hi)+[0, 0, h], vox, tris, 'snow', speck=speck, base=f)
def limb_boxes(a, limbs, n, rmin=.085, top=5.5):
    """Hit boxes for the trunk and every limb that is thick enough and low enough to touch the truck."""
    for i, (p, r) in enumerate(limbs):
        if i and (np.max(r) < rmin or p[0][2] > top): continue
        k = len(p)-1 if i == 0 else int(np.sum(np.asarray(r) >= rmin*.7)); a.post(p[:k+1], r[:k+1], n if i == 0 else max(2, -(-k//3)), 1.0)

# ---------- pine ----------
PINES = {1: dict(), 2: dict(H=13.2, tiers=7, R=2.25, gap=.9), 3: dict(H=10.4, tiers=7, R=2.5, z0=1.7), 4: dict(H=10.8, tiers=4, R=2.0, z0=4.6, bend=((0, 0), (.55, .1), (-.05, .05))), 5: dict(H=8.4, tiers=4, R=2.35, z0=2.7, bend=((0, 0), (-.18, .05), (.1, 0)))}
def pine(a, H=11.5, tiers=6, R=2.7, z0=2.25, gap=0, bend=None):
    rng = a.rng; b = bend or ((0, 0), (.06, .03), (0, .02)); p, r = curve([(*b[0], -.1, .40), (*b[1], H*.35, .30), (*b[2], H*.9, .08)], 4); f = wood([(p, r)], roots(.40, 5, rng)); lo, hi = span([(p, r)], .85)
    a.wind(); a.solid(f, (lo[0], lo[1], -.2), hi, .07, 420, 'bark'); a.post(p, r, 3 if bend else 4)
    if not bend: T = .10+.0115*R; a.stem([(0, .02, H*.9-.3), (0, .02, H-1.74+gap*.35+2.05*.82**1.45-2.2*T)], [.07, .05], 'bark', 5)    # the trunk ends below the top tier; this carries it
    for i in range(tiers):
        t = i/(tiers-1); rad = R*(1-t)**.85*.80+R*.23; h = 1.55+.75*(1-t)+.5*(i == tiers-1); z = z0+(H-1.85-z0)*t**.93+gap*(i == tiers-1)*.35
        n = max(6, 9-i//2); lengths, ti, off = rng.uniform(.86, 1.14, n), rng.uniform(-.05, .05, 2), V(0, 0)
        if bend: off = V(np.interp(z, p[:, 2], p[:, 0]), np.interp(z, p[:, 2], p[:, 1]))
        T = .10+.05*rad; a.wind(lambda v, o=off, q=rad: (np.hypot(v[:, 0]-o[0], v[:, 1]-o[1])/q)**1.5)
        def skirt(K, us, L, i=i, rad=rad, h=h, z=z, off=off, ti=ti):
            """One layer of boughs with K points for each bough."""
            S = n*K; th = np.arange(S)*2*math.pi/S+i*1.1; ph = (np.arange(S) % K)/K; ln = np.repeat(lengths, K); c = (1-np.abs(2*ph-1))*ln if K > 1 else ln*.6; one = np.ones(S)
            def surf(u, up=0.):
                q = rad*u**.9*(1+u*u*(-.24+.34*c)); x, y = q*np.cos(th), q*np.sin(th)
                return np.stack([x+off[0], y+off[1], z+h*(1-u)**1.45-.30*rad*.55*c*u**3+ti[0]*x+ti[1]*y+up], 1)
            top = [surf(one*u) for u in us]; tip = surf(one*.12).mean(0)+[0, 0, .10*h]; e = surf(one); hem = [e*[1, 1, 1]-[0, 0, T*.45], surf(one*.955)-[0, 0, T*1.05]] if L == 0 else [surf(one*.955)-[0, 0, T*1.05]] if L == 1 else []
            if L == 0: hem[0][:, :2] = off+(e[:, :2]-off)*.995
            a.loft((top+[e]+hem)[::-1], 'A%d' % (i % 3), end=tip, on=(L,))
            low = hem[-1] if hem else e; in_ = [surf(one*.6)-[0, 0, T*1.7]] if L < 2 else []
            a.loft(([surf(one*.18)-[0, 0, T*2.2]] if L == 0 else [])+in_+[low], 'B%d' % (i % 3), start=surf(one*.18).mean(0)-[0, 0, T*2.2], out=(0, 0, -1), on=(L,))
            return surf, c, one
        def drift(b, surf, c, one, L, rad=rad, h=h, w=a.flut, n=a.n):
            b.flut, b.n = w, n
            ed = .56+.27*c; hh = .13+.02*rad; us = ((.12, .4, .7, .9), (.2, .75), (.75,), (.75,))[L]
            sh = [surf(ed*q, hh*(1-q**5)) for q in us]+([surf(ed*1.02, hh*.35)] if L < 2 else [])+[surf(ed*1.0, -.05)]; b.loft(sh[::-1], 'snow', end=surf(ed*.12, hh).mean(0)+[0, 0, .10*h], on=(L,))
        for L, (K, us) in enumerate(((4, (.12, .32, .54, .74, .90)), (2, (.3, .72)), (2, (.5,)), (1, (.45,)))):
            a.late.append(lambda b, s=skirt(K, us, L), L=L, drift=drift: drift(b, *s, L))

# ---------- trees with leaf clumps ----------
# trunk and limbs: rows of x, y, z, radius. clumps: centre, size, lumps, colour, triangles.
COMMON = {
    1: dict(trunk=[(0, 0, -.1, .44), (.12, .05, 1.5, .34), (-.05, 0, 3.2, .27), (.1, .05, 5.2, .16)], limbs=[[(-.03, 0, 2.7, .20), (-1.0, .15, 3.7, .15), (-1.75, .2, 4.7, .10)], [(0, 0, 3.1, .18), (.95, -.3, 3.9, .13), (1.6, -.4, 4.9, .09)]],
        clumps=[((.15, .1, 6.7), (2.15, 2.05, 1.65), 9, 'A', 1100, 5.25), ((-1.75, .2, 5.15), (1.35, 1.3, 1.0), 6, 'B', 560, 4.4), ((1.75, -.45, 5.35), (1.2, 1.2, .95), 6, 'B', 520, 4.65)]),
    2: dict(trunk=[(0, 0, -.1, .48), (-.10, .04, 1.6, .37), (.12, 0, 3.4, .30), (0, 0, 6.0, .16)], limbs=[[(.08, 0, 3.0, .20), (1.05, -.25, 3.9, .15), (1.65, -.35, 4.7, .10)]],
        clumps=[((-.1, .1, 6.9), (2.35, 2.25, 2.25), 11, 'A', 1400, 4.95), ((1.75, -.45, 5.2), (1.35, 1.3, 1.05), 6, 'B', 620, 4.4)]),
    3: dict(trunk=[(0, 0, -.1, .40), (.08, 0, 2.0, .32), (-.08, .04, 4.6, .24), (.10, .05, 8.0, .12)], limbs=[[(0, 0, 3.4, .18), (-.75, -.25, 4.2, .13), (-1.15, -.35, 4.9, .09)], [(-.05, 0, 5.6, .14), (.42, .15, 6.8, .10), (.62, .2, 7.9, .07)]],
        clumps=[((.2, .1, 8.5), (1.75, 1.7, 1.35), 8, 'A', 900, 7.35), ((-.45, -.1, 5.75), (1.95, 1.85, 1.05), 8, 'B', 900, 5.0)]),
    4: dict(trunk=[(0, 0, -.1, .42), (.10, 0, 2.2, .32), (0, .05, 4.8, .25), (-.05, .05, 7.0, .15)], limbs=[[(0, .05, 4.6, .19), (-1.0, .1, 5.6, .14), (-1.6, .15, 6.6, .10)], [(0, .05, 4.9, .18), (1.05, .1, 5.8, .13), (1.75, .1, 6.7, .09)], [(.05, 0, 3.7, .13), (.65, -.45, 4.4, .10), (.85, -.6, 4.9, .07)]],
        clumps=[((-1.1, .1, 7.4), (1.75, 1.75, 1.05), 7, 'A', 800, 6.55), ((1.2, .1, 7.55), (1.65, 1.6, 1.0), 7, 'A', 760, 6.7), ((.9, -.65, 5.25), (.9, .85, .65), 5, 'B', 320, 4.75)]),
    5: dict(trunk=[(-.45, 0, -.1, .46), (-.15, .03, 1.5, .36), (.45, .02, 3.3, .29), (.55, 0, 5.6, .16)], limbs=[[(.35, 0, 2.9, .20), (-.55, .1, 3.9, .15), (-1.05, .15, 4.8, .10)], [(.5, 0, 3.6, .17), (1.4, -.2, 4.3, .12), (1.9, -.25, 5.0, .08)]],
        clumps=[((.45, 0, 6.3), (2.55, 2.4, 1.85), 11, 'A', 1450, 4.75), ((-1.35, .35, 5.0), (1.1, 1.1, .85), 5, 'B', 420, 4.35)])}
BIRCH = {
    1: dict(trunk=[(0, 0, -.1, .27), (.22, .04, 1.8, .215), (.1, .1, 4.2, .175), (.3, 0, 7.6, .08)], limbs=[[(.13, .1, 3.5, .12), (-.65, .2, 4.6, .09), (-.95, .25, 5.7, .06)], [(.12, .1, 4.3, .11), (.95, -.1, 5.3, .08), (1.15, -.15, 6.2, .05)]],
        clumps=[((.3, .05, 7.5), (1.35, 1.3, 2.05), 10, 'A', 900, 5.7), ((-1.0, .3, 6.05), (.95, .95, 1.3), 6, 'B', 480, 4.95), ((1.35, -.25, 6.3), (.85, .85, 1.1), 6, 'A', 420, 5.4)]),
    2: dict(trunk=[(.45, 0, -.1, .28), (.38, 0, 1.7, .22), (-.15, .05, 3.6, .18), (0, 0, 8.0, .08)], limbs=[[(-.05, .05, 3.9, .11), (.55, -.2, 4.8, .08), (.75, -.25, 5.7, .05)]],
        clumps=[((-.05, 0, 7.6), (1.45, 1.4, 2.7), 12, 'A', 1200, 5.2), ((.75, -.35, 5.7), (.85, .85, 1.1), 6, 'B', 420, 4.7)]),
    3: dict(trunk=[(0, 0, -.1, .26), (-.05, .03, 2.2, .205), (.06, 0, 5.0, .16), (-.12, .03, 8.6, .07)], limbs=[[(.03, 0, 4.0, .11), (.75, .1, 4.9, .08), (1.0, .15, 5.9, .05)]],
        clumps=[((-.15, 0, 8.2), (1.2, 1.15, 2.0), 9, 'A', 880, 6.5), ((.85, .1, 6.0), (1.1, 1.05, 1.35), 7, 'B', 560, 4.8)]),
    4: dict(trunk=[(-.15, 0, -.1, .29), (.12, .02, 1.6, .23), (0, 0, 3.4, .19), (.15, 0, 7.0, .08)], limbs=[[(.02, 0, 2.9, .13), (-.95, -.1, 3.8, .10), (-1.4, -.15, 5.0, .06)], [(0, 0, 3.3, .13), (.95, .15, 4.3, .10), (1.35, .2, 5.4, .06)]],
        clumps=[((.1, .1, 7.0), (1.2, 1.2, 1.85), 9, 'A', 820, 5.35), ((-1.45, -.15, 5.4), (1.0, 1.0, 1.35), 6, 'B', 500, 4.2), ((1.45, .2, 5.9), (.95, .95, 1.4), 6, 'A', 480, 4.65)]),
    5: dict(trunk=[(0, 0, -.1, .25), (.05, 0, 3.0, .195), (-.05, .03, 6.5, .145), (.02, 0, 10.2, .06)], limbs=[[(0, .02, 5.6, .10), (.65, -.1, 6.7, .07), (.85, -.15, 7.6, .05)]],
        clumps=[((-.1, 0, 9.9), (1.3, 1.25, 1.75), 9, 'A', 860, 8.4), ((.95, -.2, 7.7), (.85, .8, .95), 6, 'B', 420, 6.9)])}
WILLOW = {  # snow: triangles, and how much of the steep sides stays bare; the usual sheet folds over itself on the high dome of the third. curtains: strands, radius, height, shortest and longest strand, seed, centre x, y, dome height, colour, triangles
    1: dict(trunk=[(0, 0, -.1, .55), (.25, .05, 1.4, .43), (-.15, .1, 3.0, .34), (.1, 0, 4.9, .2)], limbs=[[(-.1, .1, 2.6, .25), (-1.1, .3, 3.9, .18), (-1.5, .4, 4.9, .1)], [(-.1, .1, 2.9, .22), (.9, -.4, 4.0, .16), (1.4, -.6, 5, .1)]],
        curtains=[(13, 2.55, 5.6, 2.4, 4.5, 3, 0, 0, 1.75, 'A', 2100), (9, 1.75, 5.0, 2.0, 3.3, 8, 0, 0, 1.0, 'B', 800)]),
    2: dict(trunk=[(-.5, 0, -.1, .55), (-.1, .05, 1.3, .43), (.25, .05, 2.7, .35), (-.5, 0, 5.2, .18)], limbs=[[(.2, .05, 2.5, .28), (1.2, -.05, 3.7, .20), (1.75, -.1, 5.0, .11)]],
        curtains=[(11, 2.05, 5.9, 2.5, 4.4, 5, -.75, .1, 1.6, 'A', 1700), (10, 1.7, 5.2, 2.0, 3.9, 11, 1.75, -.15, 1.3, 'B', 1200)]),
    3: dict(trunk=[(-.7, 0, -.1, .60), (-.35, .05, 1.5, .47), (.15, .05, 3.1, .38), (.25, 0, 5.4, .2)], limbs=[[(.05, .05, 2.7, .26), (-.95, .25, 3.9, .18), (-1.3, .3, 5.0, .1)], [(.15, .05, 3.2, .24), (1.2, -.2, 4.3, .17), (1.7, -.3, 5.3, .1)]],
        curtains=[(15, 2.75, 5.9, 2.0, 3.5, 7, .1, 0, 2.3, 'A', 2300), (9, 1.8, 5.1, 1.8, 2.9, 2, .1, 0, 1.0, 'B', 700)], snow=(1400, .5)),
    4: dict(trunk=[(-.25, 0, -.1, .52), (.05, .05, 1.4, .41), (-.05, .05, 3.0, .33), (.5, 0, 4.7, .2)], limbs=[[(-.05, .05, 2.5, .26), (-1.25, .1, 3.5, .19), (-2.0, .1, 4.5, .1)], [(.1, .05, 3.2, .22), (1.4, .1, 3.9, .16), (2.2, .1, 4.7, .1)]],
        curtains=[(12, 2.2, 5.2, 2.2, 4.3, 9, .95, .05, 1.35, 'A', 1700), (10, 1.65, 4.9, 1.8, 3.4, 4, -1.6, .1, 1.05, 'B', 1100)]),
    5: dict(trunk=[(0, 0, -.1, .48), (.05, 0, 1.4, .38), (0, 0, 2.7, .32), (1.0, .05, 4.6, .21), (1.45, .05, 6.4, .12)], limbs=[[(0, 0, 2.5, .26), (-.95, -.1, 3.5, .19), (-1.5, -.15, 4.5, .11)]],
        curtains=[(10, 1.65, 6.7, 2.0, 3.5, 6, 1.5, .05, 1.35, 'A', 1400), (10, 1.75, 4.7, 1.5, 2.8, 12, -1.6, -.15, 1.25, 'B', 1400)])}
def marks(a, f, p, r, rng, n, z1):
    """Dark bands on birch bark."""
    a.last = 1
    for i in range(n):
        z = .45+i*(z1-.45)/n+rng.uniform(-.1, .1); j = int(np.argmin(abs(p[:, 2]-z))); t0 = i*2.4+rng.uniform(-.4, .4); w = rng.uniform(.45, 1.05); h = rng.uniform(.045, .10); rows = []
        for q in (-1, -.45, .45, 1):
            x = np.linspace(-1, 1, 7); q_ = np.array([[p[j, 0]+math.cos(t0+s*w)*r[j], p[j, 1]+math.sin(t0+s*w)*r[j], z+q*h*math.sqrt(max(0, 1-s*s*.96))] for s in x], 'f4')
            for _ in range(4): G = grad(f, q_); G /= np.linalg.norm(G, axis=1)[:, None]; q_ = q_-f(q_)[:, None]*G
            up = np.where((abs(q) == 1) | (abs(x) == 1), -.012, .016); rows.append(q_+G*up[:, None])
        a.loft(rows, 'hollow', closed=False, out=(math.cos(t0), math.sin(t0), 0)); a.loft([rows[0][::2], rows[1][::2]*.5+rows[2][::2]*.5, rows[3][::2]], 'hollow', closed=False, out=(math.cos(t0), math.sin(t0), 0), on=(1,))
    a.last = 9
def leafy(a, spec, kind):
    rng = a.rng; tr = curve(spec['trunk'], 5 if kind == 'birch' else 4); limbs = [tr]+[curve(b, 3) for b in spec['limbs']]; x, y, _, r0 = spec['trunk'][0]
    rt = roots(.27, 4, rng, 1.9, .3, (x, y)) if kind == 'birch' else roots(r0, 6 if kind == 'willow' else 5, rng, 2.2 if kind == 'willow' else 2.1, .45, (x, y)); f = wood(limbs, rt, .1 if kind == 'birch' else .11)
    lo, hi = span(limbs, .15); l2, h2 = span([(p, w) for p, w in rt], .1); lo, hi = np.minimum(lo, l2), np.maximum(hi, h2); lo[2] = -.2
    a.wind(); a.solid(f, lo, hi, .05 if kind == 'birch' else .06, dict(birch=760, willow=850, common=900)[kind], dict(birch='birch', willow='bark_dk', common='bark')[kind]); limb_boxes(a, limbs, 3)
    if kind == 'birch': marks(a, f, *tr, rng, 11, 4.85)
    fs, bx = [], []
    for c, r, n, col, tris, floor in spec.get('clumps', ()):
        ls = lobes(c, r, n, rng); g = cloud(ls, .05 if col == 'A' and kind == 'common' else .04, floor); b = span(ls, .1); a.wind(lambda v, c=np.array(c), r=np.array(r): (np.linalg.norm((v-c)/r, axis=1)/1.1)**2)
        a.solid(g, *b, .06 if max(r) > 1.6 else .05, tris, col); fs.append(g); bx.append(b)
    for n, R, z, lo_, hi_, seed, cx, cy, dome, col, tris in spec.get('curtains', ()):
        g = curtain(n, R, z, lo_, hi_, seed, (cx, cy), dome); b = (V(cx-R*1.42-.3, cy-R*1.42-.3, z-hi_-.5), V(cx+R*1.42+.3, cy+R*1.42+.3, z+dome+.65)); a.wind(lambda v, z=z, h=hi_: ((z+.8-v[:, 2])/h)**1.3)
        a.solid(g, *b, .09, tris, col); fs.append(g); bx.append(b)
    lo, hi = np.min([b[0] for b in bx], 0), np.max([b[1] for b in bx], 0)
    def all_(P):
        d = np.full(len(P), 9., 'f4')
        for g, (p, q) in zip(fs, bx):
            out = np.linalg.norm(np.maximum(np.maximum(p-P, P-q), 0), axis=1); m = out < .3; e = (out+.05).astype('f4')
            if m.any(): e[m] = g(P[m])
            d = np.minimum(d, e)
        return d
    def snow(b): b.wind(lambda v: np.full(len(v), .15)); snow_on(b, all_, lo, hi, .26 if kind != 'birch' else .22, .06, *spec.get('snow', (1000, .30)))
    a.late.append(snow)
def curtain(n, R, z, lo, hi, seed, at, dome):
    """Willow crown: a low dome with hanging strands, hollow underneath."""
    g = np.random.default_rng(seed); st = []; o = np.array([*at, 0], 'f4'); tall, low = math.isclose(dome, 1.75), math.isclose(dome, 1.0) and math.isclose(R, 1.75)
    D = ((0, 0, z+.2), (1.7, 1.7, 1.0)) if low else ((0, 0, z+.15 if tall else z+.2), (R*1.06, R*1.02 if tall else R, dome))
    for i in range(n):
        t = i*6.283/n+g.uniform(-.12, .12); L = g.uniform(lo, hi); d = np.array([math.cos(t), math.sin(t)]); q = R*g.uniform(.94, 1.06); w = min(1, R/2.3+.1)
        st.append(curve([(*d*q*.16, z+dome*.72, .42*w), (*d*q*.66, z+dome*.45, .56*w), (*d*q*.98, z-.35, .52*w), (*d*q*1.10, z-L*.55, .42*w), (*d*q*1.04, z-L, .10)], 3))
    def f(P):
        P = P-o; x = gem(P, D[0], np.multiply(D[1], .98), .09, 34)
        for p, r in st: x = smin(x, path(P, p, r, .07), .06)
        return smax(x, -ell(P, (0, 0, z-1.6), (R*.78, R*.78, 1.9)), .2)
    return f

# ---------- bare trees ----------
def claw(L, rng, o, d, n, r, depth, lift=.24, thin=.052):
    """A limb with bent elbows that splits into fingers."""
    p = np.array(o, float); d = np.array(d, float); c = [(*p, max(.06, r))]
    for i in range(3):
        d = d/np.linalg.norm(d)+rng.uniform(-.38, .38, 3)+[0, 0, lift]; p = p+d/np.linalg.norm(d)*n*(1-.16*i); c.append((*p, max(thin, r*(.76-.24*i))))
    L.append(curve(c, 3))
    if depth:
        for s in (-1, 1): claw(L, rng, c[2][:3] if s > 0 else c[3][:3], d+np.array([-d[1], d[0], .1])*s*1.1, n*.62, r*.42, depth-1, lift, thin)
# trunk rows, then limbs as height, direction, length, radius; stub and hole are optional
BARE = {
  'CommonTree': {
    1: dict(trunk=[(0, 0, -.1, .50), (.28, .05, 1.5, .39), (-.12, .1, 3.1, .31), (.25, -.05, 4.7, .22), (-.05, 0, 6.3, .13), (.35, .1, 7.7, .055)], limbs=((2.75, 2.9, .95, .20), (3.7, .2, .90, .18), (4.7, 4.3, .72, .14), (5.6, 1.6, .55, .10)), extra=True),
    2: dict(trunk=[(0, 0, -.1, .52), (-.15, .05, 1.6, .40), (.12, .05, 3.2, .33), (-.1, 0, 5.0, .22), (.12, .05, 7.2, .06)], limbs=((2.5, 3.3, .85, .19), (3.3, .1, 1.05, .21), (4.2, 2.6, .85, .16), (5.2, 5.4, .62, .12))),
    3: dict(trunk=[(0, 0, -.1, .42), (.10, 0, 2.0, .34), (-.05, .05, 4.3, .26), (.12, 0, 6.6, .17), (0, .05, 9.0, .055)], limbs=((3.2, 3.0, .80, .17), (5.0, .2, .60, .13), (6.6, 3.4, .50, .10))),
    4: dict(trunk=[(0, 0, -.1, .46), (.05, 0, 2.2, .36), (.02, .05, 4.6, .28), (.35, 0, 6.4, .17), (.25, .05, 8.4, .06)], limbs=((4.1, 3.1, 1.15, .21), (5.3, .3, .80, .15), (6.6, 4.6, .50, .10))),
    5: dict(trunk=[(-.45, 0, -.1, .50), (-.15, .03, 1.5, .39), (.45, .02, 3.3, .31), (.95, 0, 5.2, .20), (1.35, .05, 7.4, .055)], limbs=((2.6, 3.2, 1.10, .22), (3.6, 2.5, .95, .17), (4.6, -.3, .75, .14)))},
  'BirchTree': {
    1: dict(trunk=[(0, 0, -.1, .27), (.22, .04, 1.8, .22), (.1, .1, 4.0, .18), (.4, 0, 6.2, .12), (.3, .05, 8.4, .045)], limbs=((3.2, 3.0, .75, .12), (4.3, .1, .85, .12), (5.7, 3.6, .55, .08))),
    2: dict(trunk=[(.45, 0, -.1, .28), (.38, 0, 1.7, .23), (-.15, .05, 3.6, .19), (-.35, 0, 6.0, .12), (-.25, .05, 8.8, .045)], limbs=((3.5, .1, .95, .13), (4.4, 3.4, .75, .10), (5.4, 1.2, .65, .08))),
    3: dict(trunk=[(0, 0, -.1, .26), (-.05, .03, 2.2, .21), (.06, 0, 5.0, .16), (-.05, .03, 7.2, .10), (.15, 0, 9.4, .04)], limbs=((3.9, .2, .80, .12), (6.0, 3.2, .65, .09), (7.2, .6, .45, .06))),
    4: dict(trunk=[(-.15, 0, -.1, .29), (.12, .02, 1.6, .24), (0, 0, 3.4, .20), (.2, 0, 5.4, .13), (.1, .05, 7.6, .045)], limbs=((2.7, 3.1, .95, .14), (3.4, .1, .95, .14), (4.8, 2.2, .60, .09))),
    5: dict(trunk=[(0, 0, -.1, .25), (.05, 0, 3.0, .20), (-.05, .03, 6.5, .15), (.05, 0, 9.0, .09), (-.05, 0, 11.2, .04)], limbs=((5.4, .2, .75, .10), (7.8, 3.0, .50, .07), (9.0, .9, .35, .06)))},
  'Willow': {
    1: dict(trunk=[(0, 0, -.1, .55), (.25, .05, 1.4, .44), (-.15, .1, 3.0, .35), (.1, 0, 4.9, .23), (-.05, .05, 6.9, .06)], limbs=((2.5, 3.0, 1.15, .24), (3.1, .1, 1.10, .22), (4.6, 2.2, .75, .15)), lift=.10),
    2: dict(trunk=[(-.5, 0, -.1, .55), (-.1, .05, 1.3, .44), (.25, .05, 2.7, .37), (-.35, 0, 4.4, .24), (-.75, .05, 6.4, .06)], limbs=((2.5, -.1, 1.35, .28), (3.5, 3.0, .90, .18), (4.6, .9, .70, .13)), lift=.10),
    3: dict(trunk=[(-.9, 0, -.1, .62), (-.45, .05, 1.5, .50), (.25, .05, 3.0, .42), (.75, 0, 4.8, .27), (.65, .05, 6.7, .08)], limbs=((2.9, 2.7, 1.20, .27), (4.3, .2, .80, .17)), lift=.16),
    4: dict(trunk=[(-.25, 0, -.1, .52), (.05, .05, 1.4, .42), (-.05, .05, 2.9, .35), (.6, 0, 4.5, .22), (.8, .05, 6.2, .06)], limbs=((2.4, 3.1, 1.30, .25), (3.4, .1, 1.05, .20), (4.3, 2.4, .75, .14)), lift=.08),
    5: dict(trunk=[(0, 0, -.1, .48), (.05, 0, 1.4, .40), (0, 0, 2.7, .34), (.85, .05, 4.3, .23), (1.5, .05, 6.2, .07)], limbs=((2.45, 3.25, 1.30, .27), (3.6, 1.9, .70, .14), (4.4, -.6, .70, .13)), lift=.08)}}
def bare(a, kind, i):
    s = BARE[kind][i]; rng = a.rng; bark = dict(CommonTree='deadwood', BirchTree='birch', Willow='bark_dk')[kind]; tr = curve(s['trunk'], 5); L = [tr]; x, y, _, r0 = s['trunk'][0]; thin = .042 if kind == 'BirchTree' else .052
    for z, t, n, r in s['limbs']: j = int(np.argmin(abs(tr[0][:, 2]-z))); claw(L, rng, tr[0][j], (math.cos(t), math.sin(t), .45), n, r, 1, s.get('lift', .24), thin)
    main = [L[0]]+L[1::3]; cut = None
    if s.get('extra'):
        L.append(curve([(.1, .05, 2.1, .17), (.62, -.42, 2.35, .13)], 3)); hole = ((.16, -.36, 1.62), (.17, .26, .36)); cut = lambda P, d: smax(d, -ell(P, *hole), .07)
    rt = roots(r0, 4, rng, 1.9, .3, (x, y)) if kind == 'BirchTree' else roots(r0, 6, rng, 2.4, .55, (x, y)); f = wood(L, rt, .10 if kind == 'BirchTree' else .14, cut)
    lo, hi = span(L+rt, .15); lo[2] = -.2; a.wind(); a.solid(f, lo, hi, .045 if kind == 'BirchTree' else .05, 2600 if kind == 'BirchTree' else 3000, bark); limb_boxes(a, main, 4)
    if kind == 'BirchTree': marks(a, f, *tr, rng, 14, 6.2)
    if s.get('extra'):
        a.solid(lambda P: ell(P, (.17, -.08, 1.62), (.21, .16, .39)), (-.1, -.5, 1.1), (.5, .1, 2.1), .04, 90, 'hollow'); d = unit([.52, -.47, .25]); a.rings(V(.62, -.42, 2.35)+d*.128, d, .075, seg=10)
    a.late.append(lambda b: (b.wind(), snow_on(b, f, lo, hi, .11, .032, 1300, speck=30)))

# ---------- bushes ----------
BUSH = {1: (((.1, 0, .85), (.82, .78, .66), 8), ((-.45, -.25, .42), (.72, .66, .50)), ((.62, .15, .36), (.6, .6, .44))), 2: (((-.12, .05, .72), (.95, .85, .56), 9), ((.62, -.2, .46), (.66, .62, .50)), ((-.72, .1, .34), (.55, .58, .42)))}
def bush(a, i, berries=0):
    rng = a.rng; (c, r, n), l1, l2 = BUSH[i]; A = lobes(c, r, n, rng, .52, -.2); B = lobes(*l1, 6, rng, .54, 0)+lobes(*l2, 6, rng, .54, 0); cut = lambda f: lambda P: smax(f(P), -.06-P[:, 2], .05); hi, lo = cut(cloud(A, .025)), cut(cloud(B, .025))
    box = lambda ls: (lambda b: (V(b[0][0], b[0][1], -.1), b[1]))(span(ls, .1)); a.wind(lambda v: np.linalg.norm(v, axis=1)/1.8); a.solid(hi, *box(A), .045, 620, 'A'); a.solid(lo, *box(B), .045, 620, 'B'); n = 0; P = []
    f = lambda P: np.minimum(hi(P), lo(P)); a.late.append(lambda b: snow_on(b, f, *box(A+B), .15, .04, 600, speck=24))
    while n < berries:
        d = rng.normal(size=3); d[2] = abs(d[2])*.8; d /= np.linalg.norm(d); q = np.array([[0, 0, .6]])+d*2.2
        for _ in range(60): q = q-d*np.maximum(np.minimum(hi(q.astype('f4')), lo(q.astype('f4'))), 0)*.5
        if q[0, 2] < .25 or any(np.linalg.norm(q[0]-x) < .27 for x in P): continue
        P.append(q[0]); a.ball(q[0]+d*.03, .07, 'berry'); n += 1
