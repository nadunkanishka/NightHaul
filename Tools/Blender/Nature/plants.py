"""Cactus, palm, crops, flowers, lily pads, grass and small plants."""
import math
import numpy as np
from core import curve, unit, frame, ngon

V = lambda *x: np.array(x, float)
def side(t): return V(math.cos(t), math.sin(t), 0), V(-math.sin(t), math.cos(t), 0)
high = lambda H: lambda v: (v[:, 2]/H)**1.5

# ---------- cactus ----------
def ribs(n, deep=.80):
    """Outline with n ribs, each with a flat ridge, for the four distance versions."""
    a = np.arange(n)*2*math.pi/n; d = 2*math.pi/n
    row = lambda *q: np.array([(r*math.cos(x+o*d), r*math.sin(x+o*d)) for x in a for o, r in q])
    return row((-.13, 1), (.13, 1), (.5, deep)), row((0, 1), (.5, deep)), ngon(7)*.95, ngon(5)*.95
def column(a, ctrl, n, rib, col, spines=0, post=3):
    """Ribbed stem with a rounded tip along control rows."""
    p, r = curve(ctrl, n); t = unit(p[-1]-p[-2]); R = r[-1]
    p = np.vstack([p, [p[-1]+t*R*x for x in (.45, .78, .95)]]); r = np.concatenate([r, R*np.array([.88, .62, .30])])
    for L, sec in enumerate(rib):
        i = np.unique(np.r_[np.linspace(0, len(p)-4, max(3, int((len(p)-3)*(1, .5, .3, 0)[L]))).round().astype(int), (range(len(p)-3, len(p)), [len(p)-3, len(p)-2], [len(p)-2], [len(p)-2])[L]])
        a.tube(p[i], r[i], col, sec, (0, .12), (L,))
    a.post(p[:-1], r[:-1], post, .98)
    if spines:
        m = len(rib[1])//2; T = np.gradient(p, axis=0); u, w = frame(T[0])
        for i in range(len(p)-2):
            t = unit(T[i]); u = unit(u-t*(u@t)); w = np.cross(t, u)
            if i == 0: continue
            for j in range(i % 2, m, 2) if spines == 1 else range(m):
                x = j*2*math.pi/m; d = math.cos(x)*u+math.sin(x)*w; spine(a, p[i]+d*r[i]*.97, d+t*.25)
    return p, r
def spine(a, o, d, L=.085, w=.009):
    d = unit(d); u, v = frame(d); a.loft([[o+w*(math.cos(x)*u+math.sin(x)*v) for x in (0, 2.09, 4.19)]], 'spine', end=o+d*L, core=o-d)
def blossom(a, o, ax, n=7, L=.16, w=.045, cols=('pink', 'pink_dk'), eye='pollen', open_=.75):
    """Flower with pointed petals around ax."""
    ax = unit(ax); u, v = frame(ax); o = np.asarray(o, float)
    for k, (m, q, z) in enumerate(((n, 1, open_), (n-2, .72, open_*.45))):
        a.last = 1 if k else 2
        for i in range(m):
            x = (i+.5*k)*2*math.pi/m; d = math.cos(x)*u+math.sin(x)*v; sd = -math.sin(x)*u+math.cos(x)*v
            P = lambda t: o+d*L*q*z*(.12+.88*t**1.25)+ax*L*q*(t*1.0-.28*z*t*t)
            a.blade(P, lambda t: w*q*(.45+1.5*t-1.55*t*t), sd, cols, (0, .35, .68), .008, .30)
    a.last = 9; a.ball(o+ax*L*.22, L*.17, eye, 6, 40)
def pad(a, o, up, face, L, w, col='cactus', T=.055, spines=True):
    """Flat prickly pear pad: two broad faces and a narrow bevelled rim. Returns a function that gives points on its rim."""
    up = unit(up); face = unit(face-up*(np.asarray(face)@up)); x = np.cross(up, face); o = np.asarray(o, float)
    def rim(t, q=1.): return o+up*L*(.5-.5*q*math.cos(t))+x*w*q*math.sin(t)*(1+.16*-math.cos(t))
    for LOD, n, rows in ((0, 14, ((.62, 1), (.90, .62), (1, 0), (.90, -.62), (.62, -1))), (1, 9, ((.72, 1), (1, 0), (.72, -1))), (2, 8, ((1.0, .8), (1.0, -.8))), (3, 6, ((1.08, .8), (1.08, -.8)))):
        a.loft([[rim(t, q)+face*T*h for t in np.arange(n)*2*math.pi/n+.001] for q, h in rows], col, o+up*L*.5+face*T*1.06, o+up*L*.5-face*T*1.06, core=o+up*L*.5, on=(LOD,))
    a.hull(np.vstack([[rim(t, .97)+face*T*h for t in np.arange(9)*2*math.pi/9] for h in (-.8, .8)]))
    if spines:
        for s in (1, -1):
            for q, t in ((.0, 0), (.5, .6), (.5, 2.3), (.5, 4.0), (.5, 5.3)): spine(a, rim(t, q)+face*s*T*.98, face*s+up*.3, .06, .007)
        for t in (1.9, 2.6, 3.7, 4.4): spine(a, rim(t, .99), rim(t)-rim(t, .5), .06, .007)
    return rim
def cactus(a, kind, flowers=False):
    rng = a.rng; tips = []
    if kind == 1:       # barrel
        c = [(0, 0, -.08, .30), (0, 0, .12, .40), (0, 0, .42, .46), (0, 0, .70, .44), (0, 0, .84, .385)]; column(a, c, 2, ribs(11, .82), 'cactus', 2, 2)
        column(a, [(.52, -.22, -.08, .15), (.54, -.24, .10, .20), (.55, -.25, .28, .17)], 2, ribs(8, .82), 'cactus_dk', 1)
    elif kind in (2, 3):  # tall with arms
        H, R, arms = ((3.7, .27, ((.95, 0.1, .62, 1.25), (1.45, 3.3, .58, 1.15), (2.05, 1.7, .48, .75))) if kind == 2 else (2.8, .36, ((.85, 2.9, .66, 1.1), (1.25, -.2, .62, .62))))[:3]
        p, r = column(a, [(0, 0, -.1, R*.86), (.02, .01, H*.3, R), (-.02, .03, H*.65, R*.97), (.03, 0, H*.93, R*.80)], 4, ribs(10 if kind == 3 else 9), 'cactus', 1, 8); tips.append((p[-1], V(0, 0, 1), 1.25))
        for z, t, out, up in arms:
            d, _ = side(t); q = R*.60; o = V(0, 0, z)
            pa, ra = column(a, [(*(o+d*R*.55), q*.80), (*(o+d*(R+out*.45)+[0, 0, .03]), q*.92), (*(o+d*(R+out*.82)+[0, 0, .30]), q), (*(o+d*(R+out*.86)+[0, 0, .30+up*.55]), q*.98), (*(o+d*(R+out*.84)+[0, 0, .25+up]), q*.82)], 3, ribs(8), 'cactus', 1, 4)
            tips.append((pa[-1], unit(pa[-1]-pa[-3]), .85))
    else:               # prickly pear: pads that grow from the rims of other pads
        def grow(o, up, face, L, w, depth, k):
            rim = pad(a, o, up, face, L, w, 'cactus' if (depth+k) % 2 else 'cactus_dk')
            for i, t in enumerate({2: (2.45, 3.75), 1: (2.7, 3.9) if k % 2 else (3.05,)}.get(depth, ())):
                q = rim(t, .93); d = unit(rim(t)-rim(t, .35)); f = unit(np.asarray(face)+rng.uniform(-.55, .55, 3)); grow(q, unit(d+V(0, 0, .35)), f, L*rng.uniform(.70, .84), w*rng.uniform(.72, .86), depth-1, k+i)
            if depth == 0: tips.append((rim(math.pi), unit(rim(math.pi)-rim(math.pi, .5)), .62)); tips.append((rim(2.55), unit(rim(2.55)-rim(2.55, .5)), .5))
        if kind == 4:
            grow((0, 0, -.08), (.05, 0, 1), (.15, -1, 0), .72, .27, 2, 1); grow((.34, .12, -.08), (.55, .1, 1), (.3, -1, 0), .56, .22, 1, 1); grow((-.33, .05, -.08), (-.6, -.1, 1), (-.2, -1, .0), .52, .21, 1, 0)
        else:
            grow((0, 0, -.1), (-.06, 0, 1), (.1, -1, 0), 1.05, .30, 2, 0)
    if flowers:
        for i, (o, d, s) in enumerate(tips): blossom(a, o-d*.02, d, 8 if s > 1 else 6, .20*s, .058*s)
def agave(a):
    """Low rosette of thick pointed leaves with a flower in the middle."""
    a.wind(high(.8)); g = a.rng
    for k, (n, L, rise, w) in enumerate(((9, .74, .42, .085), (8, .62, .85, .078), (6, .46, 1.5, .064))):
        for i in range(n):
            t = (i+.5*k)*2*math.pi/n+g.uniform(-.1, .1); d, sd = side(t); l = L*g.uniform(.92, 1.08)
            P = lambda u: d*(.04+l*u*(1-.12*rise))+V(0, 0, .01+.02*k+l*(rise*u-.18*u*u))
            a.blade(P, lambda u: w*(.62+1.35*u-1.75*u*u), sd, ('agave', 'agave_dk'), (0, .22, .45, .7, .88), .034, .34); e = P(1); spine(a, e-(e-P(.95))*.4, e-P(.9), .05, .007)
    p = np.array([(0, 0, 0), (0, .01, .25), (.02, 0, .52)]); a.stem(p, [.03, .024, .02], 'agave', 6); blossom(a, p[-1]-[0, 0, .01], (.08, 0, 1), 8, .21, .058)

# ---------- palm ----------
def palm(a, lean, H, n=11, L=2.7):
    """lean: control rows of the trunk. The bark is a stack of flared collars."""
    rng = a.rng; p, r = curve(lean, 6)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; at = lambda x: (np.array([np.interp(x*s[-1], s, p[:, i]) for i in range(3)]), np.interp(x*s[-1], s, r))
    for LOD, (k, sd) in enumerate(((int(H/.36), 8), (int(H/.75), 6))):
        q = [at((i+e)/k)+(f,) for i in range(k) for e, f in ((0, .90), (.93, 1.12))]; a.tube([x[0] for x in q], [x[1]*x[2] for x in q], 'palmbark', sd, (0, 0), (LOD,), 30)
    for LOD, k, sd in ((2, 5, 5), (3, 4, 4)): q = [at(x) for x in np.linspace(0, 1, k)]; a.tube([x[0] for x in q], [x[1] for x in q], 'palmbark', sd, (0, 0), (LOD,))
    a.post(p, r, 6, 1.05); top = p[-1]; ax = unit(p[-1]-p[-3])
    a.wind(lambda v: np.linalg.norm(v-top, axis=1)/L)
    for k, (m, rise, droop, l) in enumerate(((n-5, .95, 1.10, .86), (n-3, .42, 1.12, 1.0))):
        for i in range(m):
            d, sw = side((i+.5*k)*2*math.pi/m+rng.uniform(-.14, .14)); q = L*l*rng.uniform(.92, 1.08); ri = rise+rng.uniform(-.08, .08)
            P = lambda u: top-ax*.08+d*q*(.03+.86*u-.10*u*u)+V(0, 0, q*(ri*u-droop*u*u))
            T = 7; us, ws = [0, .06], [.035, .04]
            for j in range(T): x = .10+.86*j/T; e = .86/T; f = math.sin(math.pi*(.16+.80*(j+.5)/T))**.7; us += [x, x+e*.88]; ws += [.20*f, .36*f]
            a.blade(P, lambda u: float(np.interp(u, us, ws)), sw, ('palm', 'palm_dk'), us, .022, -.42)
    a.wind()
    for i in range(3): d, _ = side(i*2.1+.4); a.ball(top+d*.17-[0, 0, .14], .125, 'wood_dk', 7, 30)

# ---------- crops ----------
def corn(a, cobs):
    rng = a.rng; H = 2.15; a.wind(high(H)); p, r = curve([(0, 0, -.05, .034), (.01, .01, .7, .030), (-.01, .02, 1.4, .024), (.01, 0, 1.95, .014)], 3); a.stem(p, r, 'maize')
    for i in range(9):
        z = .28+i*.18; j = V(np.interp(z, p[:, 2], p[:, 0]), np.interp(z, p[:, 2], p[:, 1]), z); d, sd = side(i*2.75+rng.uniform(-.25, .25)); L = (.60+.30*math.sin(math.pi*(i+1)/10))*rng.uniform(.92, 1.08)
        P = lambda u: j+d*L*(.02+.80*u)+V(0, 0, L*(1.02*u-1.22*u*u))
        a.blade(P, lambda u: .088*(.55+1.8*u-2.2*u*u), sd, ('maize', 'maize_dk'), (0, .16, .34, .52, .70, .86), .010, .38)
    for i in range(7): d, sd = side(i*2.4); t = .10+.10*(i % 3); a.blade(lambda u: p[-1]+d*t*u+V(0, 0, .30*u-.10*t*u*u*8), lambda u: .013*(1-.5*u), sd, ('wheat', 'wheat_dk'), (0, .5, .85), .012, .1)
    if cobs:
        for z, t in ((.82, .5), (1.06, 3.3), (1.28, 1.7)):
            d, sd = side(t); o = V(.0, .01, z)+d*.015; ax = unit(d*.42+V(0, 0, 1)); q = [o+ax*x for x in (.03, .09, .17, .25, .31)]
            for L, k in ((0, 8), (1, 6), (2, 4)): a.tube(q if L < 2 else q[::2], [.030, .044, .046, .036, .018][::1 if L < 2 else 2], 'cob', k, (.2, .6), (L,))
            for i in range(4):
                x = i*math.pi/2+.4; u, w = frame(ax); e = math.cos(x)*u+math.sin(x)*w; s = -math.sin(x)*u+math.cos(x)*w
                a.blade(lambda v: o+ax*(.26-.05*(i % 2))*v+e*(.022+.075*v-.045*v*v), lambda v: .042*(.7+1.0*v-1.35*v*v), s, 'husk', (0, .3, .62, .85), .007, -.30)
def wheat(a, n=11):
    rng = a.rng; a.wind(high(1.))
    for i in range(n):
        q = .17*math.sqrt(i/n); d, sd = side(i*2.39996+rng.uniform(-.3, .3)); h = rng.uniform(.68, .86); o = d*q; b = .05+q*.75
        P = lambda u: o+d*b*u*u*h*1.5+V(0, 0, -.03+(h+.03)*u); us = np.linspace(0, 1, 4); a.stem([P(u) for u in us], np.linspace(.0085, .006, 4), 'wheat', 4)
        t = unit(P(1)-P(.94)+d*.012); K = 5; e = .036
        for L, (sd_, rows) in enumerate(((5, [(k*e+x, f) for k in range(K) for x, f in ((0, .55), (e*.72, 1.))]), (4, [(0, .5), (.07, 1), (.15, .9)]), (4, [(0, .6), (.12, 1)]))):
            a.tube([P(1)+t*(x-.01) for x, _ in rows], [f*.026*(1-.45*x/(K*e)) for x, f in rows], ('wheat', 'wheat_dk')[i % 3 == 0], sd_, (.3, 1.6 if L == 0 else 4.2), (L,), 30)
        a.last = 0
        for m in (-1, 0, 1): a.blade(lambda u: P(1)+t*(.13+.15*u)+sd*m*.055*u+d*.02*u*u, lambda u: .0045*(1-.6*u), sd if m == 0 else d, 'wheat', (0,), .004, 0)
        a.last = 1
        if i % 2 == 0: a.blade(lambda u: P(.42)+sd*.20*u+d*.05*u+V(0, 0, .17*u-.20*u*u), lambda u: .014*(.8+.9*u-1.5*u*u), d, ('wheat_dk', 'wheat_dk'), (0, .3, .65), .005, .3)
        a.last = 9

# ---------- water and flowers ----------
def lilypad(a):
    rng = a.rng; a.wind(lambda v: np.full(len(v), .15))
    for x, y, R, t in ((0, 0, .46, .5), (.74, .30, .34, 2.4), (.26, -.68, .28, 4.4)):
        c = V(x, y, 0)
        for L, n in ((0, 16), (1, 10), (2, 7)):
            arc = [(math.cos(t+u)*R*(1+.03*math.sin(3*u)), math.sin(t+u)*R*(1+.03*math.sin(3*u))) for u in np.linspace(.20, 2*math.pi-.20, n)]; pts = np.array([(math.cos(t)*R*.16, math.sin(t)*R*.16)]+arc); m = -V(math.cos(t), math.sin(t))[:2]*R*.22 if 0 else -np.array([math.cos(t), math.sin(t)])*R*.22
            ring = lambda q, z: [c+[*(m+(p-m)*q), z] for p in pts]; mid = c+[*m, 0]
            top = [ring(.34, .010), ring(.86, .014), ring(1, .046)] if L == 0 else [ring(.86, .014), ring(1, .046)]
            a.loft(top, 'lily', start=mid+[0, 0, .004], out=(0, 0, 1), on=(L,)); a.loft([ring(1, .046), ring(.93, -.012)], 'lily_dk', end=mid-[0, 0, .012], out=(0, 0, -1), on=(L,))
    blossom(a, (.02, .04, .004), (.05, -.05, 1), 9, .24, .055, open_=1.0); a.wind()
def flowers(a):
    rng = a.rng; a.wind(high(.5))
    for i in range(6):
        d, sd = side(i*2.39996+.3); q = .03+.028*i; h = rng.uniform(.34, .52); P = lambda u: d*(q*.5+q*1.1*u*u)+V(0, 0, -.03+(h+.03)*u)
        a.stem([P(u) for u in np.linspace(0, 1, 4)], [.008, .0075, .007, .006], 'grass_dk', 5); blossom(a, P(1), unit(d*.45+V(0, 0, 1)), 6, .085, .028, ('petal', 'petal_dk'), open_=1.1)
        a.blade(lambda u: P(.12)+(sd if i % 2 else -sd)*.17*u+V(0, 0, .20*u-.17*u*u), lambda u: .020*(.6+1.6*u-2*u*u), d, ('grass', 'grass_dk'), (0, .25, .55, .8), .006, .3)

# ---------- grass and small plants ----------
def grass(a, n=15, lo=.42, hi=.74, w=.036, spread=.19, lean=1.):
    rng = a.rng; a.wind(high(hi))
    for i in range(n):
        t = i*2.39996; q = spread*math.sqrt(i/n); o = V(q*math.cos(t), q*math.sin(t), -.04); d, sd = side(t+rng.uniform(-.4, .4)); L = rng.uniform(lo, hi)*(1.12-q*1.6); b = (rng.uniform(.18, .5)+q*1.3)*lean; R = []
        for k in range(5):
            u = k/5; p = o+d*b*L*u*u+[0, 0, L*(u-.28*b*u*u)]; z = w*(1-.75*u*u)*(.75+.5*math.sin(math.pi*min(u*1.4, 1))); R.append([p+sd*z, p+d*z*.42, p-sd*z, p-d*z*.42])
        a.leaf(R, ('grass', 'grass_dk')[i % 3 == 0], o+d*b*L+[0, 0, L*(1-.28*b)], d-[0, 0, .4])
def fern(a, n=8):
    rng = a.rng; a.wind(lambda v: np.hypot(v[:, 0], v[:, 1]))
    for i in range(n):
        t = i*2*math.pi/n+rng.uniform(-.2, .2); L = rng.uniform(.85, 1.1); hi = .95 if i % 2 else .62; K = 5; d, sd = side(t)
        P = lambda u: d*L*(.05+.95*u**1.15)+V(0, 0, L*hi*(2.3*u-1.75*u*u))
        for LOD, us in ((0, np.linspace(0, 1, 6)), (1, (0, .35, .7)), (2, (0, .5))): a.loft([[P(u)+sd*.026*(1.15-u), P(u)+[0, 0, .026], P(u)-sd*.026*(1.15-u), P(u)-[0, 0, .02]] for u in us], 'grass_dk', end=P(1.03), on=(LOD,))
        for j in range(K):
            u = .26+.68*j/(K-1); w = L*(.36-.24*u); c = P(u); tan = unit(P(u+.02)-P(u-.02))
            for m in (-1, 1):
                ax = unit(sd*m*.84+tan*.55); nr = np.cross(tan, sd); nr *= np.sign(nr[2]) or 1; wd = np.cross(nr, ax); h = L*.078
                q3 = lambda q, e, k: c+ax*w*q-nr*.22*w*q*q+wd*h*e+nr*k
                a.leaf([[q3(q, e, 0), q3(q, 0, .022), q3(q, -e, 0), q3(q, 0, -.012)] for q, e in ((.02, .45), (.4, 1), (.78, .72))], 'fern', q3(1, 0, 0), nr)
def twigs(a):
    """Bare shrub: thin stems that split upwards."""
    rng = a.rng; a.wind(high(1.3))
    def go(o, d, L, r, k):
        d = unit(d); e = o+d*L*.5+rng.uniform(-.05, .05, 3)*L; f = e+unit(d+V(0, 0, .35))*L*.5; a.stem([o, e, f], [r, r*.78, r*.5], ('bark', 'bark_dk')[k % 2], 5, (0, 2.5))
        if k:
            for s in (-1, 1): go(e if s < 0 else o+(f-e)*.05+(e-o)*.95+(f-e)*.55, d+s*unit(np.cross(d, [math.cos(k*2.), math.sin(k*2.), .2]))*rng.uniform(.55, .85), L*rng.uniform(.58, .72), r*.6, k-1)
    for i in range(6): d, _ = side(i*2.39996+.4); go(d*.05+[0, 0, -.05], d*rng.uniform(.25, .6)+[0, 0, 1], rng.uniform(.62, .95), .019, 2)
def yucca(a):
    """Spiky plant: stiff narrow leaves all around a short stem."""
    rng = a.rng; a.wind(high(1.1))
    for i in range(30):
        q = i/29; d, sd = side(i*2.39996); L = rng.uniform(.62, .80)*(1-.22*q); rise = .18+1.9*q; k = 1/math.sqrt(1+rise*rise)*1.12
        P = lambda u: V(0, 0, .02+.24*q)+d*(.02+L*k*u)+V(0, 0, L*k*(rise*u-.26*(1-q)*u*u)); a.blade(P, lambda u: .030*(.7+1.2*u-1.7*u*u), sd, ('fern', 'grass_dk'), (0, .3, .65), .012, .35)
    a.stem([(0, 0, -.05), (0, 0, .15), (0, 0, .27)], [.055, .05, .035], 'bark', 6)
def broadleaf(a):
    """Big heart-shaped leaves on bent stems."""
    rng = a.rng; a.wind(lambda v: np.hypot(v[:, 0], v[:, 1])/.8)
    for i in range(9):
        t = i*2.39996; d, sd = side(t); R = .20+.045*i; h = .66-.045*i; S = lambda u: d*R*(.1+.9*u*u)+V(0, 0, -.03+(h+.03)*(1.5*u-.5*u*u)); L = rng.uniform(.36, .46)
        a.stem([*(S(u) for u in np.linspace(0, 1, 4)), S(1)+[0, 0, .12*L]], [.016, .014, .012, .010, .008], 'grass_dk', 5)    # up to the leaf, which starts a little higher
        P = lambda u: S(1)+d*L*(-.16+1.05*u)+V(0, 0, L*(.12+.10*u-.62*u*u)); us = (0, .10, .28, .50, .72, .88); a.blade(P, lambda u: L*float(np.interp(u, us, (.14, .36, .47, .40, .24, .11))), sd, ('fern', 'grass_dk'), us, .012, .22)
def bromeliad(a):
    """Yellow leaves around a pink spike."""
    rng = a.rng; a.wind(high(.8))
    for i in range(18):
        q = i/17; d, sd = side(i*2.39996); L = rng.uniform(.50, .62)*(1-.25*q); rise = .55+1.6*q
        P = lambda u: d*(.02+L*u*(1-.35*q))+V(0, 0, .02+L*(rise*u-(.72+.55*q)*u*u)); a.blade(P, lambda u: .036*(.75+1.1*u-1.6*u*u), sd, ('yucca', 'yucca_dk'), (0, .25, .5, .75), .012, .35)
    a.stem([(0, 0, -.03), (0, 0, .25), (0, 0, .42)], [.022, .018, .016], 'yucca_dk', 6)
    for L, k in ((0, 7), (1, 5), (2, 4)): a.tube([(0, 0, z) for z in ((.40, .46, .50, .56, .60, .66, .70, .75) if L == 0 else (.40, .50, .70))], ((.030, .052, .036, .046, .031, .038, .022, .024) if L == 0 else (.035, .050, .030)), 'pink', k, (.3, 2.4), (L,), 30)

SMALL = dict(Grass=grass, Grass_2=lambda a: grass(a, 13, .75, 1.15, .026, .15, .7), Grass_Short=lambda a: grass(a, 14, .20, .36, .034, .21, 1.2), Plant_1=fern, Plant_2=twigs, Plant_3=yucca, Plant_4=broadleaf, Plant_5=bromeliad,
    Lilypad=lilypad, Flowers=flowers, Wheat=wheat, Corn_1=lambda a: corn(a, False), Corn_2=lambda a: corn(a, True), CactusFlower_1=agave)
PALM = {1: ([(0, 0, -.12, .25), (.25, 0, 1.6, .175), (.42, .05, 3.4, .150), (.30, .05, 5.6, .135)], 5.6), 2: ([(-1.1, 0, -.12, .27), (-.55, .02, .65, .20), (.45, .05, 1.7, .165), (.85, 0, 3.6, .14)], 4.4),
    3: ([(0, 0, -.12, .26), (.04, .03, 2.3, .18), (-.04, 0, 4.6, .155), (.05, 0, 7.0, .135)], 7.1), 4: ([(-.3, 0, -.12, .26), (.1, 0, 1.8, .18), (-.1, .05, 4.0, .155), (.65, .1, 6.3, .135)], 6.6)}
