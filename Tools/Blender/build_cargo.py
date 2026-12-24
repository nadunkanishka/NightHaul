"""Build the single-item loads that stand on the lowboy trailer.

Run:  blender -b --factory-startup -P Tools/Blender/build_cargo.py
Run build_truck.py first: the previews use the truck and trailer models.

Outputs:
  Assets/Art/Models/Cargo_Duck.fbx, Cargo_Duck_Dented.fbx, Cargo_Milk.fbx,
                    Cargo_MilkBottle.fbx
  Tools/Blender/previews/cargo_*.png
  Tools/Blender/build/cargo.blend (not in Git)

FBX hierarchies (Unity names):
  Cargo_*     Body, Straps (hide them when the load comes loose), Collider_*
  Cargo_Duck* also Hat and Glasses, separate so they can fly off
  The root sits at the middle of the load's base: put it on the lowboy's
  CargoMount. Cargo_Duck_Dented has the same parts, to swap in after a hit.

Loads face forward: Blender -Y, Unity +Z.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402

TRI_BUDGET = 9000                 # one load: cab + lowboy + load stay under 65,000
MAX_SIZE = (2.50, 7.30, 3.40)     # x, y, z: lowboy deck, and level with the cab's top
RAIL_X, RAIL_Z = 1.335, 0.035     # lowboy side rail, seen from CargoMount


def loft(b, sections, mat, segments=16, center_x=0.0):
    """Closed rounded solid through ellipses [(y, z, half width, half height), ...]."""
    rings = [[b.bm.verts.new((center_x + hw * math.cos(2 * math.pi * k / segments), y,
                              z + hh * math.sin(2 * math.pi * k / segments)))
              for k in range(segments)] for y, z, hw, hh in sections]
    faces = [b.bm.faces.new(rings[0]), b.bm.faces.new(rings[-1])]
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(segments):
            k2 = (k + 1) % segments
            faces.append(b.bm.faces.new((r0[k], r0[k2], r1[k2], r1[k])))
    b._tag(faces, mat, smooth=True)


def ball(b, center, scale, mat, segments=16, rings=8):
    profile = [(math.sin(math.pi * i / rings), -math.cos(math.pi * i / rings), mat)
               for i in range(rings + 1)]
    b.lathe(center, "Z", profile, segments, scale=scale)


def fuse(b, mat, fine, coarse):
    """Melt overlapping parts into one smooth skin. Frees b, returns a new builder."""
    ob = b.to_object("_fuse")
    for size, smooth in ((fine, 12), (coarse, 2)):
        m = ob.modifiers.new("remesh", "REMESH")
        m.mode, m.voxel_size = "VOXEL", size
        m = ob.modifiers.new("smooth", "SMOOTH")
        m.factor, m.iterations = 0.5, smooth
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    out = c.MeshBuilder()
    out.bm.from_mesh(me)
    out._tag(out.bm.faces, mat, smooth=True)
    old = ob.data
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(old)
    bpy.data.meshes.remove(me)
    return out


def dent(b, center, radius, depth, toward):
    """Push the skin in around center. Flat facets make it read as bent metal."""
    center, toward = Vector(center), Vector(toward).normalized()
    for v in b.bm.verts:
        d = (v.co - center).length / radius
        if d < 1:
            v.co += toward * depth * (1 - d * d)
            for f in v.link_faces:
                f.smooth = False


def strap(st, body, y):
    """Flat ratchet strap over the load at y, pulled tight to both side rails."""
    tree = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
    pts = [(-RAIL_X, RAIL_Z), (RAIL_X, RAIL_Z)]
    for i in range(1, 30):
        a = math.pi * i / 30
        d = Vector((math.cos(a), 0, math.sin(a)))
        for dy in (-0.04, 0.0, 0.04):       # the strap is wide: clear its edges too
            hit = tree.ray_cast(Vector((0, y + dy, 0.3)) + d * 8, -d)[0]
            if hit:
                pts.append((hit.x + d.x * 0.012, hit.z + d.z * 0.012))
    # a tight strap spans hollows: keep the upper convex hull only
    path = []
    for p in sorted(set(pts)):
        while len(path) > 1 and ((path[-1][0] - path[-2][0]) * (p[1] - path[-2][1])
                                 - (path[-1][1] - path[-2][1]) * (p[0] - path[-2][0])) >= 0:
            path.pop()
        path.append(p)
    path = [(-RAIL_X, -0.18)] + path + [(RAIL_X, -0.18)]
    for (x0, z0), (x1, z1) in zip(path, path[1:]):
        n = Vector((z0 - z1, 0, x1 - x0)).normalized() * 0.012
        st.hull([Vector((x, yy, z)) + k * n for x, z in ((x0, z0), (x1, z1))
                 for yy in (y - 0.04, y + 0.04) for k in (0, 1)], "Strap")
    for s in (1, -1):                        # winch on the rail
        w0, w1 = c.xr(s, RAIL_X - 0.005, RAIL_X + 0.05)
        st.box((w0, y - 0.07, -0.24), (w1, y + 0.07, -0.12), "Metal")


def slices(center, scale, zs=(-0.96, -0.7, -0.3, 0.3, 0.7, 0.96)):
    """Boxes whose hull follows an ellipsoid."""
    x, y, z = center
    out = []
    for t in zs:
        w = 0.80 * math.sqrt(1 - t * t)
        h = z + t * scale[2]
        for sx, sy in ((1.2, 0.6), (0.6, 1.2), (1.0, 1.0)):
            out.append(((x - w * sx * scale[0], y - w * sy * scale[1], h),
                        (x + w * sx * scale[0], y + w * sy * scale[1], h)))
    return out


def torus(b, matrix, major, minor, mat, segments, sides, stretch=1.0):
    """Ring around matrix's Z axis; stretch makes it oval along its X."""
    rings = []
    for i in range(segments):
        a = 2 * math.pi * i / segments
        ring = []
        for k in range(sides):
            t = 2 * math.pi * k / sides
            q = major + minor * math.cos(t)
            ring.append(b.bm.verts.new(matrix @ Vector(
                (q * math.cos(a) * stretch, q * math.sin(a), minor * math.sin(t)))))
        rings.append(ring)
    faces = [b.bm.faces.new((rings[i][k], rings[i][(k + 1) % sides],
                             rings[(i + 1) % segments][(k + 1) % sides], rings[(i + 1) % segments][k]))
             for i in range(segments) for k in range(sides)]
    b._tag(faces, mat, smooth=True)


def slab(b, matrix, points, y0, y1, mat, bevel=0.0):
    """Flat shape [(x, z), ...] from depth y0 to y1, then placed by matrix."""
    part = [[b.bm.verts.new(matrix @ Vector((x, y, z))) for x, z in points] for y in (y0, y1)]
    n = len(points)
    faces = [b.bm.faces.new(part[0]), b.bm.faces.new(part[1])]
    faces += [b.bm.faces.new((part[0][i], part[0][(i + 1) % n], part[1][(i + 1) % n], part[1][i]))
              for i in range(n)]
    b._tag(faces, mat)
    b._bevel(part[0] + part[1], bevel, mat)


HAT_AT = (0.0, -0.62, 2.36)
HAT_TURN = Matrix.Rotation(math.radians(-14), 4, "X") @ Matrix.Rotation(math.radians(-9), 4, "Y")


def duck_hat(root):
    """Woven bucket hat, tipped back so the shades show."""
    b = c.MeshBuilder()
    b.lathe((0, 0, 0), "Z", [(0, 0.66, "HatBlue"), (0.20, 0.655, "HatBlue"), (0.36, 0.62, "HatBlue"),
                             (0.49, 0.55, "HatBlue"), (0.59, 0.45, "HatBlue"), (0.65, 0.34, "HatBlue"),
                             (0.69, 0.23, "HatBlue"), (0.71, 0.12, "HatBlue"),
                             (0.74, 0.04, "HatBlue"), (0.90, -0.03, "HatBlue"), (1.06, -0.09, "HatBlue"),
                             (1.17, -0.15, "HatBlue"), (1.18, -0.20, "HatBlue"), (1.05, -0.16, "HatBlue"),
                             (0.72, -0.05, "HatBlue")], 32, cap_end="HatBlue", sharp_angle=100)
    b.bm.verts.index_update()
    for v in b.bm.verts:
        q, a = v.co.xy.length, math.atan2(v.co.y, v.co.x)
        if q > 0.8:                                          # soft wave in the brim
            v.co.z += (q - 0.74) * 0.13 * math.sin(3 * a + 0.6)
        elif q > 0.1 and v.co.z > 0.1:                       # woven look: every other knot stands out
            # two vertices wide: with one, a patch's corners cancel out and it shades flat
            k = (v.index - 1) % 32 // 2 + (v.index - 1) // 32
            v.co += Vector((v.co.x, v.co.y, 0.6 * v.co.z)).normalized() * (0.028 if k % 2 else -0.028)
            for f in v.link_faces:
                f.smooth = False
    m = Matrix.Translation(HAT_AT) @ HAT_TURN
    bmesh.ops.transform(b.bm, matrix=m, verts=b.bm.verts)
    b.to_object("Hat", root, origin=HAT_AT)
    pts = [m @ Vector((q * math.cos(a), q * math.sin(a), z))
           for q, z in ((1.12, -0.20), (1.12, -0.10), (0.66, 0.45), (0.35, 0.64))
           for a in (math.pi * i / 6 for i in range(12))]
    c.convex_collider("Collider_Hat", [(p, p) for p in pts], root)


def duck_glasses(root, crooked):
    """Black aviators."""
    at = Vector((0, -1.47, 2.06))
    b = c.MeshBuilder()

    def outline(s, k):
        pts = []
        for i in range(20):
            a = 2 * math.pi * i / 20
            u, v = math.cos(a), math.sin(a)
            u, v = (math.copysign(abs(t) ** 0.8, t) for t in (u, v))
            v = v * (0.20 if v > 0 else 0.29)
            pts.append((s * (0.305 * u - 0.20 * v) * k, v * k))
        return pts
    for s in (1, -1):
        m = (Matrix.Translation(at + Vector((s * 0.355, 0.035, 0)))
             @ Matrix.Rotation(math.radians(s * 22), 4, "Z") @ Matrix.Rotation(math.radians(-6), 4, "X"))
        slab(b, m, outline(s, 1.17), -0.05, 0.05, "Plastic", bevel=0.02)
        slab(b, m, outline(s, 0.93), -0.062, 0.0, "Shades")
        hinge = m @ Vector((s * 0.33, 0.0, 0.10))
        ear = Vector((s * 0.79, -0.62, 2.10))
        for p, q in ((hinge, ear), (ear, Vector((s * 0.72, -0.36, 1.90)))):
            b.hull([e + Vector((dx, 0, dz)) for e in (p, q) for dx in (-0.03, 0.03) for dz in (-0.055, 0.055)],
                   "Plastic")
    for z, h in ((0.17, 0.035), (0.03, 0.03)):               # double bridge
        b.box((-0.13, at.y - 0.05, at.z + z - h), (0.13, at.y + 0.04, at.z + z + h), "Plastic", bevel=0.012)
    if crooked:
        bmesh.ops.rotate(b.bm, cent=at, matrix=Matrix.Rotation(math.radians(13), 3, "Y"), verts=b.bm.verts)
    b.to_object("Glasses", root, origin=at)


def duck_chain(b, skin):
    """Gold chain lying around the neck, lower at the front."""
    tree = BVHTree.FromBMesh(skin.bm)
    mid = Vector((0, -0.58, 0))
    pts = []
    for i in range(96):
        a = 2 * math.pi * i / 96
        d = Vector((math.cos(a), math.sin(a), 0))
        o = mid + Vector((0, 0, 1.52 + 0.10 * d.y))
        hit = tree.ray_cast(o + d * 4, -d)[0]
        pts.append(hit + d * 0.05)
    length = sum((q - p).length for p, q in zip(pts, pts[1:] + pts[:1]))
    n, i, walked = 32, 0, 0.0
    for k in range(n):
        while walked < k * length / n:
            walked += (pts[(i + 1) % 96] - pts[i % 96]).length
            i += 1
        p, t = pts[i % 96], (pts[(i + 1) % 96] - pts[(i - 1) % 96]).normalized()
        side = t.cross(Vector((0, 0, 1))).normalized()
        m = Matrix((t, side, t.cross(side))).transposed().to_4x4()
        m = Matrix.Translation(p) @ m @ Matrix.Rotation(math.radians(20 if k % 2 else 100), 4, "X")
        torus(b, m, 0.058, 0.020, "Gold", 7, 3, stretch=1.55)


def pool_ring(b):
    """Blown-up swim ring the duck sits in; pale on top, with yellow spots."""
    segs, sides, rows = 48, 10, []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        row = []
        for k in range(sides):
            t = 2 * math.pi * k / sides
            fold = 0.03 * math.cos(12 * a) * max(0.0, math.cos(t))      # puckered outer seam
            q = 0.92 + (0.32 - fold) * math.cos(t)
            z = 0.33 + 0.33 * math.sin(t)
            row.append(b.bm.verts.new((q * math.cos(a), q * 1.22 * math.sin(a), max(z, 0.0))))
        rows.append(row)
    for k in range(sides):
        faces = [b.bm.faces.new((rows[i][k], rows[i][(k + 1) % sides],
                                 rows[(i + 1) % segs][(k + 1) % sides], rows[(i + 1) % segs][k]))
                 for i in range(segs)]
        b._tag(faces, "PoolLight" if k < sides // 2 else "PoolBlue", smooth=True)
    for i in range(8):
        a = 2 * math.pi * (i + 0.5) / 8
        ball(b, (0.99 * math.cos(a), 0.99 * 1.22 * math.sin(a), 0.645), (0.13, 0.13, 0.025),
             "DuckYellow" if i % 2 else "PoolBlue", 10, 3)


def build_duck(name):
    """Cool bath duck: bucket hat, shades, gold chain and a swim ring."""
    root = c.empty(name, size=1.0)
    dented = name.endswith("Dented")
    skin = c.MeshBuilder()
    loft(skin, [(-1.16, 0.90, 0.10, 0.10), (-1.08, 0.90, 0.45, 0.40), (-0.86, 0.86, 0.78, 0.68),
                (-0.45, 0.80, 0.98, 0.84), (0.00, 0.78, 1.04, 0.86), (0.45, 0.82, 1.00, 0.80),
                (0.85, 0.92, 0.80, 0.66), (1.15, 1.08, 0.56, 0.48), (1.36, 1.28, 0.34, 0.30),
                (1.50, 1.44, 0.17, 0.15)], "DuckYellow", 24)
    ball(skin, (0, -0.58, 1.38), (0.66, 0.62, 0.50), "DuckYellow", 24, 12)
    ball(skin, (0, -0.64, 1.96), (0.80, 0.77, 0.74), "DuckYellow", 24, 12)
    b = fuse(skin, "DuckYellow", 0.05, 0.145)
    if dented:
        dent(b, (0.72, -0.35, 2.02), 0.50, 0.22, (-0.9, -0.2, -0.2))     # head
        dent(b, (-0.72, -0.80, 1.05), 0.55, 0.26, (0.8, 0.6, 0.0))       # chest
        dent(b, (0.45, 0.60, 1.50), 0.60, 0.26, (-0.3, -0.2, -1.0))      # back
        dent(b, (-0.75, 0.75, 1.20), 0.50, 0.22, (0.8, -0.5, -0.4))      # side
    for v in b.bm.verts:                     # flat base to stand on
        v.co.z = max(v.co.z, 0.0)
    duck_chain(b, b)
    for s in (1, -1):                        # small wings, close to the body
        loft(b, [(-0.32, 0.98, 0.02, 0.05), (-0.22, 0.98, 0.07, 0.17), (0.00, 0.99, 0.10, 0.23),
                 (0.24, 1.03, 0.10, 0.22), (0.46, 1.09, 0.07, 0.14), (0.60, 1.14, 0.02, 0.04)],
             "DuckYellow", 10, center_x=s * 0.94)
    # plump pout
    loft(b, [(-1.25, 1.69, 0.32, 0.13), (-1.45, 1.68, 0.36, 0.14), (-1.62, 1.68, 0.31, 0.12),
             (-1.74, 1.69, 0.21, 0.08), (-1.79, 1.70, 0.09, 0.03)], "DuckBill", 14)
    loft(b, [(-1.20, 1.55, 0.24, 0.10), (-1.45, 1.55, 0.26, 0.10), (-1.60, 1.56, 0.19, 0.07),
             (-1.67, 1.57, 0.08, 0.03)], "DuckBill", 12)
    pool_ring(b)
    body = b.to_object("Body", root)
    duck_hat(root)
    duck_glasses(root, crooked=dented)
    st = c.MeshBuilder()
    strap(st, body, 0.38)
    strap(st, body, 0.85)
    st.to_object("Straps", root)
    c.convex_collider("Collider_Ring", slices((0, 0, 0.33), (1.22, 1.50, 0.33), (-0.5, 0, 0.5, 0.9))
                      + [((-0.80, -0.98, 0), (0.80, 0.98, 0))], root)
    c.convex_collider("Collider_Body", slices((0, 0, 0.82), (1.02, 1.10, 0.80), (-0.3, 0.3, 0.7, 0.96))
                      + [((-0.10, 1.38, 1.30), (0.10, 1.48, 1.55))], root)
    c.convex_collider("Collider_Head", slices((0, -0.64, 1.90), (0.78, 0.76, 0.76)), root)
    c.convex_collider("Collider_Bill", [((-0.33, -1.60, 1.47), (0.33, -1.25, 1.81)),
                                        ((-0.18, -1.78, 1.60), (0.18, -1.60, 1.76))], root)
    return root


# MILK in rounded strokes, one unit high: (width, [((x, z), (x, z)), ...])
LETTERS = {
    "M": (0.86, [((0, 0), (0, 1)), ((0, 1), (0.43, 0.42)), ((0.43, 0.42), (0.86, 1)), ((0.86, 1), (0.86, 0))]),
    "I": (0.0, [((0, 0), (0, 1))]),
    "L": (0.48, [((0, 1), (0, 0)), ((0, 0), (0.48, 0))]),
    "K": (0.60, [((0, 0), (0, 1)), ((0.02, 0.42), (0.56, 1)), ((0.22, 0.60), (0.60, 0))]),
}


def word(b, text, side, wall, z, height, mat):
    """Chunky raised word, centred on one side wall ('+X' or '-X')."""
    s = 1 if side == "+X" else -1
    weight, gap = 0.125 * height, 0.46
    x = -(sum(LETTERS[ch][0] for ch in text) + gap * (len(text) - 1)) / 2
    m = Matrix.Translation((s * wall, 0, z)) @ Matrix.Rotation(math.radians(90 * s), 4, "Z")
    for ch in text:
        for (x0, z0), (x1, z1) in LETTERS[ch][1]:
            p, q = Vector((x + x0, z0 - 0.5)) * height, Vector((x + x1, z1 - 0.5)) * height
            a = math.atan2(q.y - p.y, q.x - p.x)
            pts = [(e.x + weight * math.cos(a + t), e.y + weight * math.sin(a + t))
                   for e, base in ((q, -90), (p, 90)) for t in (math.radians(base + 30 * i) for i in range(7))]
            slab(b, m, pts, -0.014, 0.02, mat)
        x += LETTERS[ch][0] + gap


def build_milk(name):
    """Soft gable-top milk carton. Tall and narrow, so it leans in corners."""
    root = c.empty(name, size=1.0)
    w, eave, ridge, top, fin = 0.80, 2.42, 3.02, 3.38, 0.075
    b = c.MeshBuilder()

    def four(x, y, z):
        return [b.bm.verts.new(p) for p in ((-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z))]
    base, e, r, t = four(w, w, 0), four(w, w, eave), four(fin, w, ridge), four(fin, w, top)
    front, back = (b.bm.verts.new((0, s * 0.42, ridge - 0.12)) for s in (-1, 1))
    faces = [base, t] + [(base[i], base[(i + 1) % 4], e[(i + 1) % 4], e[i]) for i in range(4)]
    faces += [(e[1], e[2], r[2], r[1]), (e[3], e[0], r[0], r[3])]            # roof panels
    faces += [(r[i], r[(i + 1) % 4], t[(i + 1) % 4], t[i]) for i in range(4)]  # fin
    for (i, j), fold in (((0, 1), front), ((2, 3), back)):                   # folded-in ends
        faces += [(e[i], e[j], fold), (e[j], r[j], fold), (r[j], r[i], fold), (r[i], e[i], fold)]
    b._tag([b.bm.faces.new(f) for f in faces], "CartonBlue")
    b._bevel(list(b.bm.verts), 0.055, "CartonBlue")
    low, high = 1.18, eave - 0.03
    for z in (low, high):
        bmesh.ops.bisect_plane(b.bm, geom=list(b.bm.verts) + list(b.bm.edges) + list(b.bm.faces),
                               dist=1e-5, plane_co=(0, 0, z), plane_no=(0, 0, 1))
    cream = b._mat_index("CartonCream")
    for f in b.bm.faces:
        if low < f.calc_center_median().z < high:
            f.material_index = cream
    for side in ("+X", "-X"):
        word(b, "MILK", side, w, (low + high) / 2, 0.36, "CartonText")
    body = b.to_object("Body", root)
    st = c.MeshBuilder()
    strap(st, body, -0.72)
    strap(st, body, 0.72)
    st.to_object("Straps", root)
    c.convex_collider("Collider_Body", [((-w, -w, 0), (w, w, eave)),
                                        ((-fin, -w, eave), (fin, w, top))], root)
    return root


def build_bottle(name):
    """Glass milk bottle with a blue cap, the carton's friend."""
    root = c.empty(name, size=1.0)
    b = c.MeshBuilder()
    b.lathe((0, 0, 0), "Z", [
        (0.62, 0.00, "BottleGlass"), (0.72, 0.03, "BottleGlass"), (0.77, 0.10, "MilkCream"),
        (0.78, 0.25, "MilkCream"), (0.78, 1.45, "MilkCream"), (0.75, 1.68, "MilkCream"),
        (0.66, 1.90, "MilkCream"), (0.56, 2.08, "BottleGlass"), (0.47, 2.26, "BottleGlass"),
        (0.43, 2.42, "BottleGlass"), (0.43, 2.50, "BottleGlass"), (0.50, 2.51, "BottleGlass"),
        (0.50, 2.58, "BottleGlass")],
        28, cap_start="BottleGlass", cap_end="BottleGlass", sharp_angle=60)
    b.lathe((0, 0, 0), "Z", [
        (0.50, 2.56, "CartonBlue"), (0.545, 2.57, "CartonBlue"), (0.57, 2.61, "CartonBlue"),
        (0.57, 2.84, "CartonBlue"), (0.54, 2.90, "CartonBlue"), (0.48, 2.925, "CartonBlue"),
        (0, 2.94, "CartonBlue")], 28, cap_start="CartonBlue", sharp_angle=100)
    body = b.to_object("Body", root)
    st = c.MeshBuilder()
    strap(st, body, -0.25)
    strap(st, body, 0.25)
    st.to_object("Straps", root)
    ring = [(r * math.cos(a), r * math.sin(a), z) for r, z in ((0.70, 0), (0.78, 0.15), (0.78, 1.5), (0.57, 2.9))
            for a in (math.pi * i / 6 for i in range(12))]
    c.convex_collider("Collider_Body", [(p, p) for p in ring], root)
    return root


CARGO = [("Cargo_Duck", build_duck), ("Cargo_Duck_Dented", build_duck), ("Cargo_Milk", build_milk),
         ("Cargo_MilkBottle", build_bottle)]


def check_size(root):
    """The load must fit the lowboy deck and stay as low as the cab's top."""
    pts = [o.location + v.co for o in root.children if not o.name.startswith(("Collider", "Straps"))
           for v in o.data.vertices]
    size = [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]
    print(f"SIZE {root.name}: " + " x ".join(f"{s:.2f}" for s in size))
    assert all(s <= m for s, m in zip(size, MAX_SIZE)), f"{root.name} is too big: {size}"
    assert abs(min(p.z for p in pts)) < 1e-3, f"{root.name} does not stand on its base"


def import_fbx(name):
    """Bring an exported model back in for a preview; returns its root."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(c.MODELS_DIR, name + ".fbx"),
                             axis_forward="-Z", axis_up="Y", bake_space_transform=True)
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        o.hide_render = o.name.startswith("Collider")
    return next(o for o in new if o.parent is None)


def part(root, name):
    return next(o for o in root.children if o.name.split(".")[0] == name)


def rig(cargo):
    """Cab, lowboy and a load on its CargoMount. The bottle rides behind the carton."""
    cab, trailer, load = import_fbx("Truck_Cab"), import_fbx("Trailer_Lowboy"), import_fbx(cargo)
    trailer.location = cab.location + part(cab, "FifthWheel").location - part(trailer, "Kingpin").location
    load.location = trailer.location + part(trailer, "CargoMount").location
    if cargo == "Cargo_Milk":
        import_fbx("Cargo_MilkBottle").location = load.location + Vector((0, 1.0, 0))
        load.location.y -= 1.0
    return cab, load


def build_models():
    for name, build in CARGO:
        c.reset_scene()
        root = build(name)
        check_size(root)
        tris = c.visible_tris(root)
        print(f"TRIS {name}={tris} budget={TRI_BUDGET}")
        assert tris <= TRI_BUDGET, f"{name} over budget: {tris} > {TRI_BUDGET}"
        exp = c.expected(root)
        c.check_fbx(c.export_fbx(root, name + ".fbx"), exp)


def preview_lineup():
    """The models on their own, by day."""
    c.reset_scene()
    for i, (name, _) in enumerate(CARGO):
        root = import_fbx(name)
        root.location = (3.1 * (i - 1.5), 0, 0)
        root.rotation_euler.z += math.radians(62 if name == "Cargo_Milk" else 28)
        part(root, "Straps").hide_render = True
    cam = c.preview_scene()
    c.studio_mode()
    cam.data.lens = 38
    cam.location = (0, -13.5, 3.6)
    c.look_at(cam, (0, 0, 1.45))
    c.render("cargo_lineup.png")


def preview_rig(name, night):
    """A load on the lowboy behind the cab."""
    c.reset_scene()
    cab, load = rig(name)
    bpy.context.view_layer.update()
    at = load.location
    cam = c.preview_scene(moon=0.8, fill_at=(8, 0, 6) if night else None, fill_target=at)
    cam.data.lens = 30
    if night:
        c.headlamps(cab)
        cam.location = (7.0, 1.0, 2.0)
        c.look_at(cam, at + Vector((0, 0, 1.3)))
    else:
        c.studio_mode()
        cam.location = (9.5, -6.5, 3.4)
        c.look_at(cam, (0, 4.6, 1.9))
    c.render(f"{name.lower()}_{'night' if night else 'day'}.png")


def main():
    build_models()
    preview_lineup()
    for name in ("Cargo_Duck", "Cargo_Milk"):
        for night in (False, True):
            preview_rig(name, night)
    c.reset_scene()
    for i, (name, _) in enumerate(CARGO):
        import_fbx(name).location = (3.6 * i, 0, 0)
    c.save_blend("cargo.blend")


main()
