"""Build the road tiles: 5 road types x 5 tile shapes, plus 2 blend tiles.

Run:  blender -b --factory-startup -P Tools/Blender/build_roads.py

Outputs:
  Assets/Art/Models/Road_<Type>_<Tile>.fbx
    Type: Asphalt, AsphaltWorn, Gravel, Dirt, Mud
    Tile: Straight20, Curve15_L, Curve15_R, Curve45_L, Curve45_R
  Assets/Art/Models/Road_GravelMud_Straight20.fbx, Road_MudGravel_Curve15_L.fbx
    blend tiles: gravel turns into mud (or back) along the tile
  Assets/Art/Textures/Roads/<Material>_Albedo.png, <Material>_Normal.png
    (see road_textures.py). Asphalt UVs repeat them every 4 m. Gravel, Dirt
    and Mud each use one picture of the whole road width, so the bands have
    soft, ragged edges
  Tools/Blender/previews/road_variants.png, road_<type>.png, road_night.png
  Tools/Blender/build/roads.blend (not in Git): all 25 tiles, a row per type

Types (cross-section, centre outwards):
  Asphalt      two 3.5 m lanes, 2 m gravel shoulders, edge lines, dashed
               centre line with reflector studs
  AsphaltWorn  two 3.3 m lanes, 2 m shoulders, potholes, patches, cracks,
               crumbled edges, faded broken lines
  Gravel       6 m gravel, packed wheel tracks, grass verges, loose stones
  Dirt         5 m dirt track, ruts at the truck's wheel spacing, grass strip
               down the middle, grass verges
  Mud          5 m forest track, deep ruts with puddles, mud berms, roots
               and grass at the edges
Every type ends with a grass slope so terrain can meet it. Tiles of one type
snap to each other; between gravel and mud use a blend tile.

FBX hierarchy (Unity names):
  Road_*   Road    surface with ruts, potholes etc.; use it for the MeshCollider
           Details flat things on the surface: lines, studs, patches, cracks,
                   puddles (no collider needed)
           Debris  stones, grass tufts, roots (no collider needed)
           End     snap point: put the next tile's root on End's position and
                   rotation
The tile starts at its root, heading forward (Blender -Y, Unity +Z). Curve
radii: 15 deg = 76.4 m, 45 deg = 38.2 m (centre line). Every tile length is a
multiple of 10 m, so centre dashes line up across tiles. Surface noise and
potholes fade out 2 m before each end, so joins are seamless.
_L turns to the driver's left (+X). Traffic drives on the right.
"""
import math
import os
import random
import sys

import bpy

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402
import road_textures  # noqa: E402

TRI_BUDGET = 2500        # per tile
ROW = 1.25               # surface row spacing along the road (m)
STEP_DEG = 2.5           # max curve angle per row
LIFT = 0.006             # decals above the surface, against z-fighting
FADE = 2.0               # noise and holes fade out this far from tile ends

# name, turn angle (deg), centre-line length (m), +1 left / -1 right
TILES = [("Straight20", 0, 20.0, 1),
         ("Curve15_L", 15, 20.0, 1), ("Curve15_R", 15, 20.0, -1),
         ("Curve45_L", 45, 30.0, 1), ("Curve45_R", 45, 30.0, -1)]

# Truck sizes, from build_truck.py. Trailer: the longest one (lowboy).
TRUCK_W = 2.66           # widest body (lowboy deck)
TRUCK_WHEELBASE = 4.80   # cab front axle to rear tandem centre (fifth wheel)
TRAILER_BASE = 12.05     # kingpin to trailer axle centre
CLEARANCE = 0.30


def offtrack(radius):
    """How far the trailer's rear wheels cut inside the cab's front wheels on
    a long bend (steady state, fifth wheel over the tandem)."""
    return radius - math.sqrt(radius ** 2 - TRUCK_WHEELBASE ** 2 - TRAILER_BASE ** 2)


# --------------------------------------------------------------------------
# small maths

def bump(x):
    """1 at 0, smooth down to 0 at |x| >= 1."""
    return (1 - x * x) ** 2 if abs(x) < 1 else 0.0


def smooth01(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def waves(rng, amp, n=4):
    """Smooth pseudo-random height field n(s, d) in [-amp, amp]."""
    terms = [(rng.uniform(0.3, 1.6), rng.uniform(0.6, 3.0), rng.uniform(0, 6.3),
              rng.choice((-1, 1))) for _ in range(n)]
    return lambda s, d: amp / n * sum(math.sin(f * s + k * g * d + p)
                                      for f, g, p, k in terms)


def path(angle, length, sgn):
    """pos(s, d, z): point at distance s along the centre line, offset d."""
    if angle == 0:
        return lambda s, d, z: (d, -s, z)
    r0 = length / math.radians(angle)

    def pos(s, d, z):
        t = s / r0
        r = r0 - sgn * d
        return (sgn * (r0 - r * math.cos(t)), -r * math.sin(t), z)
    return pos


def stations(s0, s1, step):
    n = max(1, math.ceil((s1 - s0) / step - 1e-9))
    return [s0 + (s1 - s0) * i / n for i in range(n + 1)]


# --------------------------------------------------------------------------
# road types
#
# Each type gives a half cross-section from the centre outwards:
#   crown height, then (d, z, material of the band ending at d, column step)
# and a function adding features. The surface height is
#   H(s, d) = profile(|d|) + shape(d) + extra(s, d)
# shape (ruts, wheel tracks) runs unchanged through the whole tile; extra
# (noise, potholes, puddles) fades to 0 near both ends, so tiles join cleanly.

class RoadType:
    crown = 0.0
    half = []
    lane = None          # asphalt: lane width (truck fits per lane + shoulder)
    track = 0.0          # single track: half width of the running surface
    drive = 0.0          # asphalt: lane + shoulder; single track: half width
                         # including the firm verge

    def __init__(self, rng, length):
        self.rng, self.L = rng, length
        self.noise = waves(rng, 0.0)

    def profile(self, d):
        d = abs(d)
        pts = [(0.0, self.crown)] + [(p[0], p[1]) for p in self.half]
        for (d0, z0), (d1, z1) in zip(pts, pts[1:]):
            if d <= d1:
                return z0 + (z1 - z0) * (d - d0) / (d1 - d0)
        return pts[-1][1]

    def band(self, d):
        d = abs(d)
        for p in self.half:
            if d <= p[0] + 1e-9:
                return p[2]
        return self.half[-1][2]

    def columns(self):
        side, d0 = [], 0.0
        for d1, _, _, step in self.half:
            n = max(1, math.ceil((d1 - d0) / step - 1e-9))
            side += [d0 + (d1 - d0) * i / n for i in range(1, n + 1)]
            d0 = d1
        return [d for d in reversed(side)] + [0.0] + [-d for d in side]

    def fade(self, s):
        return smooth01(min(s, self.L - s) / FADE)

    def H(self, s, d):
        return self.profile(d) + self.shape(d) + self.fade(s) * self.extra(s, d)

    def shape(self, d):
        return 0.0

    def extra(self, s, d):
        return self.noise(s, d) if abs(d) > self.firm else 0.0

    firm = 99.0          # |d| beyond which verge noise applies

    def face_mat(self, s, d, band):
        return band

    def wobble(self, s, d):
        """Sideways shift of a surface vertex, for ragged edges."""
        return 0.0

    def edge_wobble(self, s, d, at, amp):
        """Shift the columns near |d| = at by a smooth wave, faded at ends."""
        if abs(abs(d) - at) > 0.06:
            return 0.0
        return math.copysign(amp * self.fade(s) * self.edge(s, 0), d)

    def uv(self, s, d):
        return d / 4, s / 4

    def extra_rows(self):
        """Extra stations along the road, to shape holes."""
        return []

    def details(self, dt, db, pos):
        """Add decals to dt and debris to db."""

    # helpers for subclasses -------------------------------------------------
    def spots(self, n, d_lo, d_hi, r_lo, r_hi, keep_out=()):
        """n random (s, d, r) circles inside the tile, away from the ends and
        from each other and keep_out circles."""
        out, tries = [], 0
        while len(out) < n and tries < 200:
            tries += 1
            r = self.rng.uniform(r_lo, r_hi)
            s = self.rng.uniform(FADE + r, self.L - FADE - r)
            d = self.rng.choice((-1, 1)) * self.rng.uniform(d_lo + r, d_hi - r)
            if all(math.hypot(s - s2, d - d2) > r + r2 + 0.4
                   for s2, d2, r2 in out + list(keep_out)):
                out.append((s, d, r))
        return out


def surface(b, pos, H, ss, cols, mat_of, wobble, uv_of, smooth):
    """Height-field grid; quads keep their winding (normals up)."""
    bm = b.bm
    uv = bm.loops.layers.uv.verify()
    grid = [[bm.verts.new(pos(s, d + wobble(s, d), H(s, d))) for d in cols] for s in ss]
    for i in range(len(ss) - 1):
        for j in range(len(cols) - 1):
            quad = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            f = bm.faces.new([grid[a][k] for a, k in quad])
            for loop, (a, k) in zip(f.loops, quad):
                loop[uv].uv = uv_of(ss[a], cols[k])
            sc, dc = (ss[i] + ss[i + 1]) / 2, (cols[j] + cols[j + 1]) / 2
            b._tag([f], mat_of(sc, dc), smooth)


def decal(b, pts, mat):
    """Flat polygon (list of world points) facing up."""
    f = b.bm.faces.new([b.bm.verts.new(p) for p in pts])
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    b._tag([f], mat)


def strip(b, pos, H, ss, ds, mat, lift=LIFT):
    """Decal band between stations ss and offsets ds (left to right)."""
    for s0, s1 in zip(ss, ss[1:]):
        for d0, d1 in zip(ds, ds[1:]):
            decal(b, [pos(s0, d0, H(s0, d0) + lift), pos(s0, d1, H(s0, d1) + lift),
                      pos(s1, d1, H(s1, d1) + lift), pos(s1, d0, H(s1, d0) + lift)], mat)


def ellipse(b, pos, s, d, rs, rd, z, mat, n=10):
    decal(b, [pos(s + rs * math.cos(2 * math.pi * i / n),
                  d + rd * math.sin(2 * math.pi * i / n), z) for i in range(n)], mat)


def rock(b, rng, p, r):
    pts = []
    for i in range(7):
        a = 2 * math.pi * i / 7 + rng.uniform(-0.3, 0.3)
        k = rng.uniform(0.7, 1.15) * r
        pts.append((p[0] + k * math.cos(a), p[1] + k * math.sin(a),
                    p[2] + rng.uniform(-0.3, 0.6) * r))
    pts.append((p[0], p[1], p[2] - 0.4 * r))
    b.hull(pts, "Stone")


def tuft(b, rng, p, h=0.25):
    """Three thin grass spikes."""
    for _ in range(3):
        cx, cy = p[0] + rng.uniform(-0.12, 0.12), p[1] + rng.uniform(-0.12, 0.12)
        hh = h * rng.uniform(0.6, 1.2)
        apex = b.bm.verts.new((cx + rng.uniform(-0.08, 0.08),
                               cy + rng.uniform(-0.08, 0.08), p[2] + hh))
        base = [b.bm.verts.new((cx + 0.05 * math.cos(a), cy + 0.05 * math.sin(a), p[2] - 0.02))
                for a in (0.3, 2.4, 4.5)]
        faces = [b.bm.faces.new((base[i], base[(i + 1) % 3], apex)) for i in range(3)]
        b._tag(faces, "GrassBlade")


def scatter(rng, n, L, d_lo, d_hi):
    return [(rng.uniform(0.3, L - 0.3), rng.choice((-1, 1)) * rng.uniform(d_lo, d_hi))
            for _ in range(n)]


class Asphalt(RoadType):
    crown = 0.05
    lane = 3.5
    half = [(3.5, 0.0, "Asphalt", 0.875), (3.6, -0.04, "Asphalt", 0.1),
            (5.5, -0.06, "Gravel", 0.95), (7.0, -0.35, "Grass", 0.75)]
    drive = 5.5
    firm = 3.6
    edge_line = 3.38

    def __init__(self, rng, length):
        super().__init__(rng, length)
        self.noise = waves(rng, 0.03)

    def details(self, dt, db, pos):
        H, L, step = self.H, self.L, self.row
        ss = stations(0, L, step)
        for e in (self.edge_line, -self.edge_line):
            strip(dt, pos, H, ss, [e + 0.06, e - 0.06], "LinePaint")
        s = 0.0
        while s < L - 1e-6:
            strip(dt, pos, H, stations(s, s + 3.0, step), [0.06, 0.0, -0.06], "LinePaint")
            # cat's eye stud in the gap
            st = s + 6.5
            x, y, z = pos(st, 0, H(st, 0))
            db.box((x - 0.06, y - 0.06, z), (x + 0.06, y + 0.06, z + 0.022), "Reflector")
            s += 10.0
        for sp, d in scatter(self.rng, 6, L, 4.0, 5.3):
            rock(db, self.rng, pos(sp, d, H(sp, d)), self.rng.uniform(0.06, 0.14))
        for sp, d in scatter(self.rng, 8, L, 5.7, 6.6):
            tuft(db, self.rng, pos(sp, d, H(sp, d)))


class AsphaltWorn(Asphalt):
    crown = 0.06
    lane = 3.3
    half = [(3.3, 0.0, "AsphaltWorn", 0.42), (3.4, -0.05, "AsphaltWorn", 0.1),
            (5.3, -0.08, "Gravel", 0.95), (6.8, -0.35, "Grass", 0.75)]
    drive = 5.3
    firm = 3.4
    edge_line = 3.05

    def __init__(self, rng, length):
        super().__init__(rng, length)
        self.holes = self.spots(rng.randint(2, 4), 0.55, 2.75, 0.4, 0.75)
        self.patches = self.spots(rng.randint(1, 3), 0.3, 3.0, 0.7, 1.1, self.holes)
        self.edge = waves(rng, 1.0, 3)

    def extra(self, s, d):
        z = super().extra(s, d)
        for hs, hd, r in self.holes:
            z -= 0.09 * bump(math.hypot(s - hs, d - hd) / r)
        return z

    def face_mat(self, s, d, band):
        if self.H(s, d) < self.profile(d) - 0.025:  # no shape() on asphalt
            return "Pothole"
        return band

    def wobble(self, s, d):
        # crumbled edge: the asphalt lip moves in and out
        return self.edge_wobble(s, d, 3.3, 0.28) + self.edge_wobble(s, d, 3.4, 0.28)

    def extra_rows(self):
        return [hs + r * k for hs, _, r in self.holes for k in (-0.6, 0, 0.6)]

    def details(self, dt, db, pos):
        H, L, rng, step = self.H, self.L, self.rng, self.row
        for e in (self.edge_line, -self.edge_line):
            for s0, s1 in zip(stations(0, L, step), stations(0, L, step)[1:]):
                if rng.random() < 0.7:
                    strip(dt, pos, H, [s0, s1], [e + 0.05, e - 0.05], "LineFaded")
        s = 0.0
        while s < L - 1e-6:
            if rng.random() < 0.8:
                strip(dt, pos, H, stations(s, s + 3.0 * rng.uniform(0.5, 1.0), step),
                      [0.05, 0.0, -0.05], "LineFaded")
            s += 10.0
        for ps, pd, r in self.patches:   # ragged rectangles, one side of the crown
            rs, rd = r * rng.uniform(1.0, 1.6), r * rng.uniform(0.6, 0.9)
            pts = []
            for cs, cd in ((-1, -1), (-1, 1), (1, 1), (1, -1)):
                for t in (0.0, 0.5):     # corner, then mid-edge, each jittered
                    ns, nd = (cs, cd) if t == 0 else ((cs, 0) if cs == cd else (0, cd))
                    js, jd = ps + rs * ns * rng.uniform(0.8, 1.05), pd + rd * nd * rng.uniform(0.8, 1.05)
                    pts.append(pos(js, jd, H(js, jd) + 0.004))
            decal(dt, pts, "Patch")
        # cracks: short wandering lines, clear of potholes
        for _ in range(rng.randint(4, 7)):
            cs, cd = rng.uniform(FADE, L - FADE - 3), rng.choice((-1, 1)) * rng.uniform(0.3, 2.9)
            heading = rng.uniform(-0.6, 0.6)
            for _ in range(rng.randint(3, 6)):
                ns, nd = cs + 0.6 * math.cos(heading), cd + 0.6 * math.sin(heading)
                if (abs(nd) > 3.1 or ns > L - FADE or
                        any(math.hypot(ns - hs, nd - hd) < r + 0.2 for hs, hd, r in self.holes)):
                    break
                w = 0.015
                ox, oy = -math.sin(heading) * w, math.cos(heading) * w
                decal(dt, [pos(cs + ox, cd + oy, H(cs, cd) + 0.003),
                           pos(ns + ox, nd + oy, H(ns, nd) + 0.003),
                           pos(ns - ox, nd - oy, H(ns, nd) + 0.003),
                           pos(cs - ox, cd - oy, H(cs, cd) + 0.003)], "Crack")
                cs, cd = ns, nd
                heading += rng.uniform(-0.7, 0.7)
        for sp, d in scatter(rng, 8, L, 3.6, 5.0):
            rock(db, rng, pos(sp, d, H(sp, d)), rng.uniform(0.05, 0.15))
        for sp, d in scatter(rng, 12, L, 4.2, 6.4):
            tuft(db, rng, pos(sp, d, H(sp, d)))


class Unpaved(RoadType):
    """Surface painted by one picture of the whole width (road_textures.make_strip)."""

    def uv(self, s, d):
        return 0.5 + d / road_textures.STRIP_W, s / road_textures.STRIP_L

    def band(self, d):
        return type(self).__name__ + "Road"


class Gravel(Unpaved):
    crown = 0.08
    half = [(3.0, 0.0, "Gravel", 0.3), (3.8, -0.04, "Grass", 0.4),
            (5.3, -0.35, "Grass", 0.75)]
    track, drive = 3.0, 3.8
    firm = 2.7
    tracks = (0.55, 2.45)    # wheel paths, one pair per lane

    def __init__(self, rng, length):
        super().__init__(rng, length)
        self.noise = waves(rng, 0.03)

    def shape(self, d):
        return -sum(0.03 * bump((abs(d) - t) / 0.45) for t in self.tracks)

    def details(self, dt, db, pos):
        H, L, rng = self.H, self.L, self.rng
        for sp, d in scatter(rng, 14, L, 1.2, 3.4):
            rock(db, rng, pos(sp, d, H(sp, d)), rng.uniform(0.04, 0.12))
        for sp, d in scatter(rng, 14, L, 3.3, 4.9):
            tuft(db, rng, pos(sp, d, H(sp, d)))


class Dirt(Unpaved):
    crown = 0.04
    half = [(0.45, 0.04, "Grass", 0.225), (0.6, 0.0, "Dirt", 0.15),
            (1.5, 0.0, "Dirt", 0.15), (2.5, 0.02, "Dirt", 0.33),
            (3.3, 0.03, "Grass", 0.4), (4.8, -0.3, "Grass", 0.75)]
    track, drive = 2.5, 3.3
    firm = 2.3
    rut, rut_w, rut_depth = 0.95, 0.38, 0.06   # truck duals sit at +-0.90

    def __init__(self, rng, length):
        super().__init__(rng, length)
        self.noise = waves(rng, 0.04)
        self.bumps = waves(rng, 0.02)

    def shape(self, d):
        return -self.rut_depth * bump((abs(d) - self.rut) / self.rut_w)

    def extra(self, s, d):
        return super().extra(s, d) + self.bumps(s, d)

    def details(self, dt, db, pos):
        H, L, rng = self.H, self.L, self.rng
        for sp, d in scatter(rng, 10, L, 0.0, 0.35):
            tuft(db, rng, pos(sp, d, H(sp, d)), 0.18)
        for sp, d in scatter(rng, 16, L, 2.5, 4.5):
            tuft(db, rng, pos(sp, d, H(sp, d)))
        for sp, d in scatter(rng, 8, L, 1.6, 3.0):
            rock(db, rng, pos(sp, d, H(sp, d)), rng.uniform(0.05, 0.13))


class Mud(Dirt):
    crown = 0.05
    half = [(0.5, 0.05, "Mud", 0.25), (1.5, 0.0, "Mud", 0.125),
            (2.5, 0.03, "Mud", 0.33), (3.2, 0.06, "Grass", 0.35),
            (4.7, -0.3, "Grass", 0.75)]
    track, drive = 2.5, 3.2
    firm = 2.4
    rut, rut_w, rut_depth = 0.95, 0.42, 0.14

    def __init__(self, rng, length):
        super().__init__(rng, length)
        self.bumps = waves(rng, 0.015)
        self.puddles = [(s, self.rut if d > 0 else -self.rut, r)
                        for s, d, r in self.spots(rng.randint(2, 3), 0.0, 3.0, 1.0, 2.0)]

    def shape(self, d):
        # mud pushed up beside the ruts
        return super().shape(d) + 0.05 * sum(
            bump((abs(d) - b) / 0.2) for b in (self.rut - 0.5, self.rut + 0.5))

    def extra(self, s, d):
        z = super().extra(s, d)
        for ps, pd, rs in self.puddles:
            z -= 0.10 * bump(math.hypot((s - ps) / rs, (d - pd) / 0.5))
        return z

    def details(self, dt, db, pos):
        H, L, rng = self.H, self.L, self.rng
        for ps, pd, rs in self.puddles:
            # just under the rut floor: the bowl dug in extra() holds it
            z = self.profile(pd) + self.shape(pd) + self.fade(ps) * self.bumps(ps, pd) - 0.03
            ellipse(dt, pos, ps, pd, rs * 0.95, 0.47, z, "Water")
        for _ in range(rng.randint(2, 3)):          # roots out of the verge
            s = rng.uniform(1.0, L - 1.0)
            sgn = rng.choice((-1, 1))
            d0, d1 = sgn * rng.uniform(3.6, 4.2), sgn * rng.uniform(2.4, 2.9)
            mid = (d0 + d1) / 2
            ds = s + rng.uniform(-0.8, 0.8)
            p0 = pos(s, d0, H(s, d0) - 0.08)
            pm = pos((s + ds) / 2, mid, H((s + ds) / 2, mid) + 0.02)
            p1 = pos(ds, d1, H(ds, d1) - 0.06)
            db.tube(p0, pm, 0.06, "Bark", segments=5, radius1=0.045)
            db.tube(pm, p1, 0.045, "Bark", segments=5, radius1=0.02)
        for sp, d in scatter(rng, 18, L, 2.8, 4.5):
            tuft(db, rng, pos(sp, d, H(sp, d)), 0.3)
        for sp, d in scatter(rng, 6, L, 2.2, 3.4):
            rock(db, rng, pos(sp, d, H(sp, d)), rng.uniform(0.08, 0.18))


class GravelMud(Unpaved):
    """Gravel at the start, mud at the end; the cross-section changes evenly."""
    drive = 3.2

    def __init__(self, rng, length):
        super().__init__(rng, length)
        self.ends = [(k, k.columns()) for k in (Gravel(rng, length), Mud(rng, length))]

    def columns(self):
        return sorted({round(d, 3) for _, cols in self.ends for d in cols}, reverse=True)

    def mudness(self, s):
        return smooth01(s / self.L)

    def H(self, s, d):
        # each end follows its neighbour's own columns, so the join has no gaps
        z = []
        for kind, cols in self.ends:
            d1 = min((x for x in cols if x >= d - 1e-6), default=cols[0])
            d0 = max((x for x in cols if x <= d + 1e-6), default=cols[-1])
            z0, z1 = (kind.profile(x) + kind.shape(x) for x in (d0, d1))
            z.append(z0 + (z1 - z0) * (d - d0) / (d1 - d0) if d1 > d0 else z0)
        t = self.mudness(s)
        return z[0] * (1 - t) + z[1] * t

    def uv(self, s, d):
        return 0.5 + d / road_textures.STRIP_W, s / self.L

    def band(self, d):
        return "GravelMudRoad"

    def details(self, dt, db, pos):
        H, L, rng = self.H, self.L, self.rng
        for sp, d in scatter(rng, 14, L, 1.2, 3.4):
            rock(db, rng, pos(sp, d, H(sp, d)), rng.uniform(0.04, 0.14))
        for sp, d in scatter(rng, 18, L, 3.1, 4.6):
            tuft(db, rng, pos(sp, d, H(sp, d)))


class MudGravel(GravelMud):
    """The same, driven the other way."""

    def mudness(self, s):
        return 1 - super().mudness(s)

    def uv(self, s, d):
        return super().uv(self.L - s, d)


TYPES = [Asphalt, AsphaltWorn, Gravel, Dirt, Mud]
# the two joins the drive loop needs
BLENDS = [(GravelMud, TILES[0]), (MudGravel, TILES[1])]


# --------------------------------------------------------------------------

def build_tile(kind, tile, angle, length, sgn):
    name = f"Road_{kind.__name__}_{tile}"
    rt = kind(random.Random(name), length)
    rt.row = min(ROW, length * STEP_DEG / angle) if angle else ROW
    root = c.empty(name, size=1.0)
    pos = path(angle, length, sgn)
    ss = sorted(set(stations(0, length, rt.row)) | set(rt.extra_rows()))

    b = c.MeshBuilder()
    surface(b, pos, rt.H, ss, rt.columns(), lambda s, d: rt.face_mat(s, d, rt.band(d)),
            rt.wobble, rt.uv, smooth=isinstance(rt, Unpaved))   # soft ruts
    b.to_object("Road", root, recalc=False)
    dt, db = c.MeshBuilder(), c.MeshBuilder()
    rt.details(dt, db, pos)
    dt.to_object("Details", root, recalc=False)
    db.to_object("Debris", root)

    end = c.empty("End", pos(length, 0, 0), root)
    end.rotation_euler = (0, 0, sgn * math.radians(angle))
    return root


def check_normals(root):
    for name in ("Road", "Details"):
        ob = bpy.data.objects[name]
        down = [p.index for p in ob.data.polygons if p.normal.z <= 0.3]
        assert not down, f"{root.name}/{name}: faces not facing up: {down[:5]}"


def check_truck_fits():
    """The truck must fit its lane on a straight, and its swept path (body +
    trailer cut-in) must fit the drivable width on the tightest bend."""
    r = min(length / math.radians(a) for _, a, length, _ in TILES if a)
    need_straight = TRUCK_W + 2 * CLEARANCE
    need_bend = TRUCK_W + offtrack(r) + CLEARANCE
    for kind in TYPES:
        if kind.lane:   # two lanes: truck keeps right, may use its shoulder
            have_straight, have_bend = kind.lane, kind.drive
        else:           # single track: truck uses the whole width
            have_straight, have_bend = 2 * kind.track, 2 * kind.drive
        print(f"FIT {kind.__name__}: straight {have_straight:.2f} >= {need_straight:.2f}, "
              f"45 deg bend {have_bend:.2f} >= {need_bend:.2f} "
              f"(trailer cuts in {offtrack(r):.2f} m at R {r:.1f})")
        assert have_straight >= need_straight, f"{kind.__name__}: lane too narrow"
        assert have_bend >= need_bend, f"{kind.__name__}: truck does not fit the bend"


def chain(kind, tiles, offset=(0, 0, 0)):
    """Build tiles end to end (preview only)."""
    m = c.Matrix.Translation(offset)
    t = {a[0]: a for a in TILES}
    for tile in tiles:
        r = build_tile(kind, *t[tile])
        r.matrix_world = m
        bpy.context.view_layer.update()
        m = [o for o in r.children if o.name.startswith("End")][0].matrix_world.copy()


def place_truck(x, y):
    """Import the built cab and box trailer and hitch them (preview only)."""
    roots = []
    for name in ("Truck_Cab", "Trailer_Box"):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=os.path.join(c.MODELS_DIR, name + ".fbx"),
                                 axis_forward="-Z", axis_up="Y", bake_space_transform=True)
        new = set(bpy.data.objects) - before
        for ob in new:
            ob.hide_render = ob.name.startswith("Collider")
        roots.append(next(o for o in new if o.parent is None))
    cab, trailer = roots
    cab.location = (x, y, 0)
    trailer.location = (x, y + 2.45, 0)   # kingpin on the fifth wheel
    bpy.context.view_layer.update()
    return cab


def preview_ground():
    ground = bpy.data.objects["PreviewGround"]
    ground.location = (0, -40, -0.32)
    ground.scale = (4, 4, 1)
    mat = ground.data.materials[0].node_tree.nodes["Principled BSDF"]
    mat.inputs["Base Color"].default_value = (*c.PALETTE["Grass"][0], 1)


def main():
    check_truck_fits()
    road_textures.make_all()
    for kind, args in [(k, a) for k in TYPES for a in TILES] + BLENDS:
        c.reset_scene()
        root = build_tile(kind, *args)
        check_normals(root)
        tris = c.visible_tris(root)
        print(f"TRIS {root.name}={tris} budget={TRI_BUDGET}")
        assert tris <= TRI_BUDGET, f"{root.name} over budget: {tris} > {TRI_BUDGET}"
        exp = c.expected(root)
        c.check_fbx(c.export_fbx(root, root.name + ".fbx"), exp)

    # All five types side by side.
    c.reset_scene()
    for i, kind in enumerate(TYPES):
        chain(kind, ["Straight20", "Curve45_L", "Curve45_R", "Straight20"], (-34 + 17 * i, 0, 0))
    cam = c.preview_scene()
    c.studio_mode()
    preview_ground()
    cam.data.lens = 32
    cam.location = (45, 30, 45)
    c.look_at(cam, (0, -38, 0))
    c.render("road_variants.png")

    # Each type close up with the truck on it.
    for kind in TYPES:
        c.reset_scene()
        chain(kind, ["Straight20", "Curve15_L", "Straight20"])
        x = -kind.lane / 2 if kind.lane else 0.0
        place_truck(x, -17.0)
        cam = c.preview_scene()
        c.studio_mode()
        preview_ground()
        cam.data.lens = 30
        cam.location = (x + 7.5, -34.0, 4.2)
        c.look_at(cam, (x - 0.5, -17.0, 0.6))
        c.render(f"road_{kind.__name__.lower()}.png")

    # Night on the mud road, behind the truck, its headlights on.
    c.reset_scene()
    chain(Mud, ["Straight20", "Curve15_R", "Curve15_R", "Straight20"])
    cab = place_truck(0.0, -9.0)
    cam = c.preview_scene(moon=0.15)
    preview_ground()
    c.headlamps(cab)
    cam.data.lens = 26
    cam.location = (1.0, -10.0, 4.8)   # just above the cab roof
    c.look_at(cam, (-0.5, -30, 0.3))
    c.render("road_night.png")

    # The .blend holds every tile: one row per type, one column per tile shape.
    c.reset_scene()
    for i, kind in enumerate(TYPES):
        for j, args in enumerate(TILES):
            build_tile(kind, *args).location = (-40 * j, 20 * i, 0)
    c.save_blend("roads.blend")


main()
