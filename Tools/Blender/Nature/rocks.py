"""Rocks, stumps and logs."""
import math
import numpy as np
from core import smin, smax, cone, path, sided, unit, ngon
from trees import roots, snow_on

BLOCK = [(1, .12, .05), (-1, .1, .12), (.08, 1, .10), (-.1, -1, .06), (.10, -.06, 1), (.72, .62, .30), (-.66, -.60, .42), (-.55, .62, .55)]
def rockf(rng, c, r, n, k, lean=(0, 0), block=False):
    """A stone: flat cuts joined by narrow bevels, like the truck's panels."""
    c, r = np.array(c, 'f4'), np.array(r, 'f4'); pl = []
    for i in range(n):
        z = 1-1.5*(i+.5)/n; t = i*2.39996+rng.uniform(-.35, .35); s = math.sqrt(max(0, 1-z*z)); pl.append((np.array([s*math.cos(t), s*math.sin(t), z], 'f4'), rng.uniform(.80, 1.0)))
    if block: pl = [(unit(m).astype('f4'), .86+.10*(i > 4)+.04*math.sin(i*2.3+c[0])) for i, m in enumerate(BLOCK)]
    def f(P):
        q = P-c; q = q-np.stack([q[:, 2]*lean[0], q[:, 2]*lean[1], 0*q[:, 2]], 1); q = q/r; d = None
        for m, h in pl: e = (q@m-h); d = e if d is None else smax(d, e, k)
        return smax(d*r.min(), -.10-P[:, 2], .05)
    return f
# stones: centre, size, cuts, bevel, then lean / block. H is the rough height, used for the moss line.
ROCKS = {1: (1.3, [((0, 0, .55), (.95, .80, .80), 11, .018)]), 2: (1.36, [((0, 0, .55), (.95, .80, .80), 11, .018), ((.95, -.35, .22), (.52, .50, .46), 9, .022)]),
    3: (2.75, [((0, 0, 1.05), (.80, .66, 1.75), 12, .016, (.06, 0)), ((.70, -.34, .14), (.46, .40, .42), 9, .022)]), 4: (.90, [((0, 0, .26), (1.55, 1.15, .64), 13, .016), ((-1.25, .45, .20), (.62, .60, .50), 9, .022), ((1.15, -.70, .10), (.46, .44, .36), 9, .024)]),
    5: (1.75, [((-.15, 0, .70), (.82, .78, 1.10), 11, .018, (.48, .05)), ((-.85, -.25, .15), (.50, .52, .42), 9, .022)]), 6: (1.35, [((0, .05, .52), (1.0, .88, .86), 0, .016, (0, 0), True), ((.85, -.62, .22), (.58, .50, .50), 0, .020, (.05, 0), True)]),
    7: (2.0, [((0, 0, .42), (1.12, .98, .76), 11, .018), ((.14, .04, 1.24), (.80, .70, .36), 10, .022), ((-.06, .02, 1.70), (.44, .40, .26), 9, .026)])}
def rock(a, i):
    a.sway = False; rng = a.rng; H, spec = ROCKS[i]; fs = [rockf(rng, *s) for s in spec]; g = rng.uniform(0, 6.28, 3)
    def f(P):
        d = fs[0](P)
        for e in fs[1:]: d = smin(d, e(P), .12 if i == 2 else .04)
        return d
    lo = np.min([np.array(s[0])-np.array(s[1])*1.5-abs(np.array([*(s[4] if len(s) > 4 else (0, 0)), 0]))*1.2 for s in spec], 0); hi = np.max([np.array(s[0])+np.array(s[1])*1.5+abs(np.array([*(s[4] if len(s) > 4 else (0, 0)), 0]))*1.2 for s in spec], 0); lo[2] = -.15
    a.solid(f, lo, hi, .04, 420+140*(len(fs)-1), 'rock')
    v = a.parts[1][0][0].astype('f4'); [a.hull(v[e(v) < .035]) for e in fs]
    line = lambda P: H*.59+.17*np.sin(P[:, 0]*3.1+g[0])+.13*np.sin(P[:, 1]*4.3+g[1])-.50*np.clip(P[:, 0]-.25, 0, .6)/.6*(i == 2)
    a.moss.append(lambda b: b.solid(lambda P: smax(f(P)-.055, line(P)-P[:, 2], .025), (*lo[:2], 0), hi+.1, .035, 520, 'moss', speck=14))
    if i == 3:      # too steep for snow to lie on: it gets a cap instead
        def cap(b):
            b.solid(lambda P: smax(f(P)-.07, H*.74+.6*(line(P)-H*.59)-P[:, 2], .025), (*lo[:2], 0), hi+.12, .035, 360, 'snow', speck=14, base=f); s = spec[1]; snow_on(b, fs[1], np.array(s[0])-np.array(s[1])*1.5, np.array(s[0])+np.array(s[1])*1.5, .15, .035, 160, .15)
        a.late.append(cap)
    else: a.late.append(lambda b: snow_on(b, f, lo, hi, .15, .04, 520))

def stump(a):
    a.sway = False; rng = a.rng; h, r = .78, .52; rt = roots(.50, 6, rng, 2.15, .36); g = rng.uniform(0, 6.28)
    def full(P):
        t = np.arctan2(P[:, 1], P[:, 0]); q = sided(np.hypot(P[:, 0], P[:, 1]), t+g, 9); d = q-(r+.05*np.clip(1-P[:, 2]/h, 0, 1)+.02)
        for p, w in rt: d = smin(d, path(P, p, w), .16)
        return smax(smax(d, P[:, 2]-h, .012), -.12-P[:, 2], .03), q
    def f(P): d, q = full(P); return smax(d, -np.maximum(q-r*.86, h-.055-P[:, 2]), .025)
    a.solid(f, (-1.5, -1.5, -.15), (1.5, 1.5, .9), .03, 1050, 'bark'); a.rings((0, 0, h-.03), (0, 0, 1), r*.96)
    sp = lambda P: smax(smax(np.abs(P[:, 1]-.30)-.05-.10*np.clip(1.08-P[:, 2], 0, .4), np.abs(P[:, 0])-.30+.35*np.clip(P[:, 2]-h, 0, 1), .05), np.maximum(P[:, 2]-1.02-.35*P[:, 0]+.14*np.abs(np.sin(P[:, 0]*13)), .60-P[:, 2]), .04)
    a.solid(sp, (-.4, 0, .55), (.4, .6, 1.3), .022, 170, 'wood')
    a.hull([(*(x*q), z) for x in ngon(9, -g) for q, z in ((r+.06, 0), (r+.03, h))]); [a.post(p, w, 2, .95) for p, w in rt]
    a.moss.append(lambda b: b.solid(lambda P: smax(smax(full(P)[0]-.030, .47+.15*np.sin(np.arctan2(P[:, 1], P[:, 0])*5+.6)+.07*np.sin(np.arctan2(P[:, 1], P[:, 0])*9)-P[:, 2], .015), .10+.10*np.sin(P[:, 1]*7)-.8*P[:, 0]+.5*P[:, 1], .02), (-1.2, -1.2, .1), (1.2, 1.2, 1.0), .03, 520, 'moss', speck=14))
    a.late.append(lambda b: snow_on(b, lambda P: full(P)[0], (-1.5, -1.5, -.15), (1.5, 1.5, .9), .12, .03, 640))

def log(a):
    a.sway = False; L, r = 1.9, .36; y = lambda x: .10*np.sin(x*.9)
    def f(P, grow=0.):
        q1, q2 = P[:, 1]-y(P[:, 0]), P[:, 2]-r*.86; t = np.arctan2(q2, q1); q = sided(np.hypot(q1, q2), t, 8); d = q-(r-.025*P[:, 0]+.02)
        d = smin(d, cone(P, (.55, .1, .5), (.80, .28, .98), .10, .085), .08); d = smin(d, cone(P, (-.8, -.1, .4), (-.98, -.62, .62), .085, .07), .08); d = smax(d, np.abs(P[:, 0])-L, .012)-grow
        return d if grow else smax(d, -np.maximum(q-(r-.025*P[:, 0])*.86, L-.05-np.abs(P[:, 0])), .025)
    a.solid(f, (-2, -.8, -.12), (2, .8, 1.15), .03, 1500, 'bark')
    for s in (-1, 1): a.rings((s*(L-.025), y(s*L), r*.86), (s, 0, 0), (r-.025*s*L)*.96)
    for p, q, w in (((.55, .1, .5), (.80, .28, .98), .062), ((-.8, -.1, .4), (-.98, -.62, .62), .05)):
        d = unit(np.subtract(q, p)); a.rings(np.array(q)+d*(w*1.36), d, w*.8, seg=10); a.post([p, q], [w*1.4, w*1.3], 1)
    x = np.linspace(-L, L, 5); a.post([(u, y(u), r*.86) for u in x], [r-.025*u+.02 for u in x], 1)
    ln = lambda P: .50+.10*np.sin(P[:, 0]*3.4+1)+.07*np.sin(P[:, 0]*7.7)+.05*np.sin(P[:, 1]*9)
    a.moss.append(lambda b: b.solid(lambda P: smax(smax(f(P, .045), ln(P)-P[:, 2], .02), np.maximum(P[:, 0]-.42, -1.55-P[:, 0]), .12), (-1.8, -.7, .1), (.7, .7, 1.1), .03, 520, 'moss', speck=14))
    a.late.append(lambda b: snow_on(b, lambda P: f(P, 1e-6), (-2, -.8, -.12), (2, .8, 1.15), .10, .03, 620))
    for x, z, s in ((1.05, .40, .19), (1.33, .30, .15), (1.24, .53, .12)):
        yy = float(y(x))-math.sqrt(max(.01, (r-.02)**2-(z-r*.86)**2))
        for on, n, rows in ((0, 9, ((.05, -.05), (.8, -.035), (1, 0), (.93, .03), (.05, .055))), (1, 5, ((.05, -.05), (1, 0), (.05, .055)))):
            arc = lambda q, dz: [(x+math.cos(u)*s*q, yy+.05+math.sin(u)*s*q*1.05, z+dz) for u in np.linspace(math.pi, 2*math.pi, n)]; a.loft([arc(*w) for w in rows], 'cap', closed=False, core=(x, yy+.05, z), on=(on,))
