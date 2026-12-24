"""Build the single-item loads for the lowboy trailer, and the livestock.

Run:  blender -b --factory-startup -P Tools/Blender/build_cargo.py [-- Cargo_Name ...]
Run build_truck.py first: the previews use the truck and trailer models.

Outputs:
  Assets/Art/Models/Cargo_Duck.fbx, Cargo_Duck_Dented.fbx, Cargo_Milk.fbx,
                    Cargo_MilkBottle.fbx, Cargo_Gnome.fbx, Cargo_JackBox.fbx,
                    Cargo_JackBox_Open.fbx, Cargo_Tractor.fbx, Cargo_Cow.fbx,
                    Cargo_Bull.fbx
  Tools/Blender/previews/cargo_*.png
  Tools/Blender/build/cargo.blend (not in Git)

FBX hierarchies (Unity names):
  Cargo_*     Body, Straps (hide them when the load comes loose), Collider_*
  Cargo_Duck* also Hat and Glasses, separate so they can fly off
  Cargo_Gnome also Head and Arm_L/R (pivot at the neck and shoulders)
  Cargo_JackBox* also Lid (pivot at the hinge) and Crank (turns around X)
  Cargo_JackBox_Open  the popped box, to swap in: adds Jack (clown and spring,
              pivot on the box floor) and stands far above the cab
  Cargo_Tractor also Wheel_FL/FR/RL/RR (pivot at the axle)
  Cargo_Cow, Cargo_Bull  no Straps: they stand loose in Trailer_Pen. Also Head, Tail
              and Leg_FL/FR/RL/RR (pivot at the neck, rump and hips)
  The root sits at the middle of the load's base: put it on the lowboy's
  CargoMount. Cargo_Duck_Dented has the same parts, to swap in after a hit.

Loads face forward: Blender -Y, Unity +Z.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402
import skin as sk  # noqa: E402
from skin import Skin  # noqa: E402

TRI_BUDGET = 9000                 # one load: cab + lowboy + load stay under 65,000
LIVESTOCK = ("Cargo_Cow", "Cargo_Bull")
ANIMAL_TRI_BUDGET = 3500          # three animals leave about 15,000 for their pen trailer
MAX_SIZE = (2.50, 7.30, 3.40)     # x, y, z: lowboy deck, and level with the cab's top
REBUILT = ("Cargo_Gnome",)         # in the smooth style: joints and hit boxes are checked
STALL_SIZE = (2.20, 2.90, 3.40)   # x, y, z: one stall of the pen trailer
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


def tie_downs(st, points):
    """Straps from the side rails to hooks on the load, for loads that a strap
    over the top would hold shut or cut through. points: [(rail y, (x, y, z)), ...]"""
    for rail_y, hook in points:
        for s in (1, -1):
            path = [Vector((s * RAIL_X, rail_y, -0.18)), Vector((s * RAIL_X, rail_y, RAIL_Z)),
                    Vector((s * hook[0], hook[1], hook[2]))]
            wide = Vector((0, 1, 0)) * 0.04
            for p, q in zip(path, path[1:]):
                n = (q - p).cross(wide).normalized() * 0.012
                st.hull([e + k * wide + j * n for e in (p, q) for k in (-1, 1) for j in (0, 1)], "Strap")
            w0, w1 = c.xr(s, RAIL_X - 0.005, RAIL_X + 0.05)
            st.box((w0, rail_y - 0.07, -0.24), (w1, rail_y + 0.07, -0.12), "Metal")


def sweep(b, points, radii, mat, segments=12):
    """Round tube through points, with its own radius at each one."""
    points = [Vector(p) for p in points]
    up, rings = None, []
    for i, (p, rad) in enumerate(zip(points, radii)):
        t = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        if up is None:
            up = t.orthogonal()
        up = (up - t * up.dot(t)).normalized()       # carry the frame along, so it never twists
        side = t.cross(up)
        rings.append([b.bm.verts.new(p + rad * (math.cos(a) * up + math.sin(a) * side))
                      for a in (2 * math.pi * k / segments for k in range(segments))])
    faces = [b.bm.faces.new(rings[0]), b.bm.faces.new(rings[-1])]
    faces += [b.bm.faces.new((r0[k], r0[(k + 1) % segments], r1[(k + 1) % segments], r1[k]))
              for r0, r1 in zip(rings, rings[1:]) for k in range(segments)]
    b._tag(faces, mat, smooth=True)


def smile(b, center, radius, width, drop, thick, mat):
    """Curved smile on the front of a round face."""
    pts = []
    for i in range(9):
        t = i / 4 - 1
        x, z = width * t, -drop * (1 - 0.75 * t * t)
        pts.append(Vector(center) + Vector((x, -math.sqrt(radius ** 2 - x * x - z * z), z)))
    sweep(b, pts, [thick * (0.7 if i in (0, 8) else 1) for i in range(9)], mat, 6)


def build_gnome(name):
    """Fat garden gnome on a round of lawn. He waves, and never stops smiling.
    Coat with belt, head, beard, hat and each arm are one continuous skin apiece."""
    root = c.empty(name, size=1.0)
    b = c.MeshBuilder()
    b.lathe((0, 0, 0), "Z", [(0.95, 0, "Lawn"), (1.01, 0.03, "Lawn"), (1.03, 0.08, "Lawn"), (0.99, 0.13, "Lawn"),
                             (0.90, 0.15, "Lawn"), (0, 0.17, "Lawn")], 32, cap_start="Lawn", sharp_angle=60)
    boots = Skin()
    for s in (1, -1):
        boots.add(sk.ellipsoid((s * 0.38, -0.52, 0.31), (0.31, 0.40, 0.21)))
        boots.add(sk.limb([(s * 0.38, -0.30, 0.30), (s * 0.40, -0.15, 0.55)], [0.23, 0.26]), 0.12)
        boots.add(sk.ellipsoid((s * 0.38, -0.50, 0.17), (0.33, 0.42, 0.06)), 0.03)           # sole
    boots.mesh(b, "Boot", 0.035, 560, [(lambda p: p[:, 2] - 0.205, "Black")])

    deep = (1, 0.84)
    coat = Skin().add(sk.lathe([(0.74, 0.20), (0.90, 0.26), (0.98, 0.50), (1.0, 0.72), (0.93, 1.05), (0.81, 1.28),
                                (0.62, 1.48), (0.38, 1.60)], scale=deep, round=0.02))
    coat.add(sk.ellipsoid((0, -0.10, 0.80), (0.96, 0.82, 0.46)), 0.2)                         # belly
    coat.add(sk.lathe([(0.86, 0.27), (0.95, 0.27), (0.95, 0.33), (0.86, 0.33)], scale=deep, round=0.03), 0.05)   # hem
    for s, x, y, z, out in ((1, 0.74, -0.01, 1.35, (0.9, -0.05, 1.38)), (-1, -0.74, -0.05, 1.29, (-0.90, -0.14, 1.20))):
        coat.add(sk.limb([(x * 0.7, y, z), (x, y, z), out], [0.27, 0.25, 0.225]), 0.14)       # shoulder seams
    plain = coat.ops[:]

    def cloth(p):                         # the coat before the belt goes on
        d = np.full(len(p), 1e3)
        for op in plain:
            d = op(d, p)
        return d
    band = lambda p, h: np.abs(p[:, 2] - 0.74) - h
    coat.bend(lambda d, p: sk.smin(d, -sk.smin(0.045 - cloth(p), -band(p, 0.105), 0.03), 0.01))
    for z in (1.02, 1.24):                                                                   # buttons
        y = -0.80 if z < 1.1 else -0.70
        coat.add(sk.ellipsoid((0, y, z), (0.055, 0.05, 0.055)), 0.01)
    coat.mesh(b, "GnomeBlue", 0.03, 1900, [
        (lambda p: np.maximum(band(p, 0.112), 0.012 - cloth(p)), "Black")])
    buckle = Skin().add(sk.box((-0.19, -1.01, 0.56), (0.19, -0.90, 0.92), 0.035))
    buckle.cut(sk.box((-0.11, -1.2, 0.645), (0.11, -0.8, 0.835), 0.03), 0.02)
    buckle.add(sk.limb([(-0.15, -0.995, 0.74), (0.06, -1.0, 0.74)], [0.022, 0.018]), 0.01)   # tongue
    buckle.mesh(b, "Gold", 0.02, 420)
    b.to_object("Body", root)

    neck = (0, 0, 1.52)
    h = c.MeshBuilder()
    face = Skin().add(sk.ellipsoid((0, -0.02, 1.86), (0.60, 0.57, 0.56)))
    for s in (1, -1):
        face.add(sk.ellipsoid((s * 0.60, 0.02, 1.84), (0.11, 0.09, 0.17)), 0.06)              # ears
        face.cut(sk.ellipsoid((s * 0.655, -0.07, 1.85), (0.06, 0.05, 0.10)), 0.04)
        face.add(sk.ellipsoid((s * 0.33, -0.46, 1.81), (0.15, 0.10, 0.12)), 0.08)             # cheeks
        face.cut(sk.ellipsoid((s * 0.22, -0.60, 1.985), (0.09, 0.06, 0.11)), 0.05)            # eye sockets
    face.add(sk.ellipsoid((0, -0.63, 1.85), (0.155, 0.16, 0.14)), 0.06)
    blush = [sk.ellipsoid((s * 0.36, -0.52, 1.81), (0.11, 0.14, 0.085)) for s in (1, -1)]
    face.mesh(h, "Skin", 0.035, 850, [(f, "Blush") for f in blush]
              + [(sk.ellipsoid((0, -0.68, 1.85), (0.165, 0.155, 0.150)), "Blush")])
    for s in (1, -1):
        eye = Skin().add(sk.ellipsoid((s * 0.215, -0.525, 1.985), (0.075, 0.055, 0.095)))
        eye.mesh(h, "Black", 0.014, 110, [(sk.ellipsoid((s * 0.19, -0.585, 2.022), (0.024, 0.03, 0.028)), "White")])

    beard = Skin()
    for x, y, z, q in ((0, -0.36, 1.58, (0.56, 0.32, 0.34)), (0, -0.62, 1.30, (0.42, 0.28, 0.38)),
                       (0, -0.82, 1.02, (0.20, 0.15, 0.26)), (0.46, -0.20, 1.74, (0.18, 0.24, 0.34)),
                       (-0.46, -0.20, 1.74, (0.18, 0.24, 0.34))):
        beard.add(sk.ellipsoid((x, y, z), q), 0.16)
    # combed locks: shallow grooves fanning down from the mouth
    beard.bend(lambda d, p: d + 0.014 * np.cos(13 * np.arctan2(p[:, 0], 2.05 - p[:, 2]) * 2) * np.clip((1.62 - p[:, 2]) * 3, 0, 1))
    mouth = sk.ellipsoid((0, -0.80, 1.60), (0.17, 0.17, 0.115))
    beard.cut(mouth, 0.04)
    for s in (1, -1):
        beard.add(sk.limb([(s * 0.02, -0.76, 1.735), (s * 0.18, -0.79, 1.745), (s * 0.36, -0.70, 1.70),
                           (s * 0.50, -0.54, 1.76), (s * 0.57, -0.45, 1.86)], [0.07, 0.10, 0.085, 0.05, 0.02]), 0.03)
    beard.mesh(h, "White", 0.03, 1350, [(sk.ellipsoid((0, -0.80, 1.60), (0.178, 0.178, 0.123)), "Black")])
    tongue = Skin().add(sk.ellipsoid((0, -0.70, 1.535), (0.105, 0.09, 0.045)))
    tongue.mesh(h, "Blush", 0.02, 90)

    hat = Skin().add(sk.limb([(0, 0.02, 2.16), (0, 0.03, 2.34), (0, 0.06, 2.56), (0.02, 0.10, 2.80), (0.09, 0.15, 3.00),
                              (0.22, 0.20, 3.13), (0.38, 0.23, 3.14), (0.50, 0.24, 3.03), (0.55, 0.24, 2.90)],
                             [0.555, 0.52, 0.42, 0.32, 0.235, 0.18, 0.135, 0.10, 0.075]))
    m = Matrix.Translation((0, 0.02, 2.17)) @ Matrix.Rotation(math.radians(-9), 4, "X")
    tilt = np.array(m.inverted())

    def brim(p):
        q = p @ tilt[:3, :3].T + tilt[:3, 3]
        return np.hypot(np.hypot(q[:, 0], q[:, 1]) - 0.575, q[:, 2] * 0.85) - 0.095
    hat.bend(lambda d, p: -sk.smin(-d, p @ tilt[2, :3] + tilt[2, 3] + 0.05, 0.02))            # open below the brim
    hat.add((brim, np.array((-0.7, -0.7, 2.0)), np.array((0.7, 0.75, 2.4))), 0.05)
    for z in (2.56, 2.80):                                                                   # soft folds
        hat.bend(lambda d, p, z=z: d + 0.028 * np.exp(-((p[:, 2] - z + 0.12 * p[:, 0]) / 0.045) ** 2))
    hat.mesh(h, "GnomeRed", 0.035, 950)
    h.to_object("Head", root, origin=neck)

    for s, side, path, thumb in (
            (1, "L", [(0.70, 0, 1.36), (0.92, -0.05, 1.41), (1.03, -0.10, 1.57), (1.05, -0.12, 1.78)], (-0.19, -0.05, 0.05)),
            (-1, "R", [(-0.70, -0.03, 1.31), (-0.93, -0.17, 1.17), (-0.98, -0.50, 1.04), (-0.82, -0.86, 1.04)], (0.03, 0.04, 0.20))):
        a = c.MeshBuilder()
        end = Vector(path[-1])
        d = (end - Vector(path[-2])).normalized()
        arm = Skin().add(sk.limb(path, [0.185, 0.20, 0.19, 0.18]))
        ring = np.array(d.to_track_quat("Z", "Y").to_matrix())
        mid = np.array(end + d * 0.05)

        def cuff(p, ring=ring, mid=mid):
            q = (p - mid) @ ring
            return np.hypot(np.maximum(np.abs(np.hypot(q[:, 0], q[:, 1]) - 0.10) - 0.05, 0),
                            np.maximum(np.abs(q[:, 2]) - 0.02, 0)) - 0.065
        arm.add((cuff, mid - 0.3, mid + 0.3), 0.02)
        hand = Skin().add(sk.ellipsoid(end + d * 0.21, (0.155, 0.155, 0.165)))
        hand.add(sk.limb([end + d * 0.15, end + d * 0.20 + Vector(thumb)], [0.08, 0.062]), 0.03)
        arm.add((hand, hand.lo, hand.hi), 0.015)
        arm.mesh(a, "GnomeBlue", 0.03, 600, [(lambda p, cuff=cuff: cuff(p) - 0.008, "White"),
                                             (lambda p, mid=mid, dd=np.array(d): 0.082 - (p - mid) @ dd, "Boot")])
        a.to_object(f"Arm_{side}", root, origin=path[0])
    st = c.MeshBuilder()
    tie_downs(st, [(-1.15, (0.80, -0.52, 0.74)), (1.15, (0.80, 0.52, 0.74))])
    st.to_object("Straps", root)
    ring12 = lambda r, z, y=0.0, deep=0.88: [(r * math.cos(a), y + r * deep * math.sin(a), z)
                                             for a in (math.pi * i / 6 for i in range(12))]
    c.hull_collider("Collider_Body", ring12(1.02, 0, deep=1) + ring12(1.04, 0.72) + ring12(0.92, 1.2)
                    + [(x, y, 1.52) for x in (0.90, -0.90) for y in (0.12, -0.2)] + ring12(0.60, 1.6), root)
    c.hull_collider("Collider_Head", ring12(0.55, 1.45, -0.16, 1) + ring12(0.70, 1.9, -0.06, 1.0) + ring12(0.68, 2.2, 0, 1)
                    + [(x, -0.93, z) for x, z in ((0.32, 1.45), (-0.32, 1.45), (0.12, 0.85), (-0.12, 0.85))], root)
    c.hull_collider("Collider_Hat", ring12(0.66, 2.2, 0.02, 1) + ring12(0.33, 2.8, 0.10, 1) + ring12(0.12, 3.24, 0.2, 1)
                    + [(0.62, 0.2, 2.85), (0.62, 0.3, 2.85), (0.60, 0.25, 3.1), (0.38, 0.22, 3.3)], root)
    c.convex_collider("Collider_Arm_L", slices((0.92, -0.05, 1.45), (0.24, 0.22, 0.24)) + slices((1.05, -0.12, 1.99), (0.18, 0.18, 0.18)), root)
    c.convex_collider("Collider_Arm_R", slices((-0.95, -0.25, 1.15), (0.22, 0.26, 0.24)) + slices((-0.70, -1.05, 1.06), (0.18, 0.18, 0.20)), root)
    return root


def star(r, inner=0.5, points=5):
    return [((r if i % 2 == 0 else r * inner) * math.sin(math.pi * i / points),
             (r if i % 2 == 0 else r * inner) * math.cos(math.pi * i / points)) for i in range(2 * points)]


BOX_W, BOX_H = 0.98, 1.98          # half width and height of the toy box


def build_jackbox(name):
    """Toy box with a crank. The _Open one has popped: lid back, clown out."""
    root = c.empty(name, size=1.0)
    is_open = name.endswith("Open")
    w, h, t = BOX_W, BOX_H, 0.09
    b = c.MeshBuilder()
    b.box((-w + 0.02, -w + 0.02, 0.05), (w - 0.02, w - 0.02, 0.05 + t), "Boot")
    for i, mat in enumerate(("ToyRed", "ToyTeal", "ToyRed", "ToyTeal")):
        m = Matrix.Rotation(math.radians(90 * i), 4, "Z")
        slab(b, m, [(-w + 0.03, 0.05), (w - 0.03, 0.05), (w - 0.03, h - 0.02), (-w + 0.03, h - 0.02)],
             -w + 0.03, -w + 0.03 + t, mat)
        disc = [(0.60 * math.sin(2 * math.pi * k / 24), h / 2 + 0.60 * math.cos(2 * math.pi * k / 24))
                for k in range(24)]
        if i != 1:                                                       # the crank has that side
            slab(b, m, disc, -w + 0.005, -w + 0.05, "CartonCream")
            slab(b, m, [(x, z + h / 2) for x, z in star(0.50)], -w - 0.02, -w + 0.02, "ToyYellow")
        for z in (0.09, h - 0.09):                                       # rounded trim
            slab(b, m, [(-w, z - 0.09), (w, z - 0.09), (w, z + 0.09), (-w, z + 0.09)],
                 -w - 0.02, -w + 0.10, "ToyYellow", bevel=0.03)
        slab(b, m, [(-w - 0.02, 0.0), (-w + 0.14, 0.0), (-w + 0.14, h), (-w - 0.02, h)],
             -w - 0.02, -w + 0.14, "ToyYellow", bevel=0.035)
    b.to_object("Body", root)

    hinge = Vector((0, w, h + 0.01))
    lid = c.MeshBuilder()
    lid.box((-w - 0.05, -w - 0.05, h + 0.01), (w + 0.05, w + 0.03, h + 0.14), "ToyYellow", bevel=0.05)
    lid.box((-w + 0.12, -w + 0.12, h + 0.10), (w - 0.12, w - 0.14, h + 0.19), "ToyRed", bevel=0.04)
    slab(lid, Matrix.Translation((0, 0, h)) @ Matrix.Rotation(math.radians(-90), 4, "X"),
         star(0.55), -0.215, -0.17, "ToyYellow")
    if is_open:
        bmesh.ops.rotate(lid.bm, cent=hinge, matrix=Matrix.Rotation(math.radians(-112), 3, "X"), verts=lid.bm.verts)
    lid.to_object("Lid", root, origin=hinge)

    hub = Vector((w, 0, 1.0))
    k = c.MeshBuilder()
    k.cylinder(hub + Vector((0.01, 0, 0)), 0.26, 0.06, "X", "CartonCream", 18)
    k.cylinder(hub + Vector((0.07, 0, 0)), 0.09, 0.14, "X", "Gold", 12)
    k.hull([hub + Vector((x, y, z)) for x in (0.09, 0.14) for y, z in ((-0.06, -0.06), (0.06, -0.06), (-0.045, 0.52), (0.045, 0.52))],
           "Gold", bevel=0.015)
    ball(k, hub + Vector((0.165, 0, 0.50)), (0.10, 0.13, 0.13), "ToyRed", 14, 8)
    k.to_object("Crank", root, origin=hub)

    if is_open:
        floor = Vector((0, 0, 0.14))
        at = 2.72                                                        # where the clown sits on the spring
        j = c.MeshBuilder()
        turns, n = 7, 7 * 12
        sweep(j, [(0.36 * math.cos(2 * math.pi * turns * i / n), 0.36 * math.sin(2 * math.pi * turns * i / n),
                   floor.z + 0.04 + (at - floor.z) * i / n) for i in range(n + 1)], [0.04] * (n + 1), "Steel", 5)
        clown(j, at)
        # a lazy lean, more the higher up
        j.warp(lambda v: v + Vector((0.10, -0.16, 0)) * max(0.0, v.z - 1.8) ** 1.5, lambda v: v.z > 1.8)
        j.to_object("Jack", root, origin=floor)
        c.convex_collider("Collider_Jack", slices((0.22, -0.36, at + 0.80), (0.70, 0.62, 0.90)), root)
    st = c.MeshBuilder()
    tie_downs(st, [(-1.35, (w - 0.02, -w + 0.04, h - 0.10)), (1.35, (w - 0.02, w - 0.04, h - 0.10))])
    st.to_object("Straps", root)
    c.convex_collider("Collider_Body", [((-w, -w, 0), (w, w, h + (0 if is_open else 0.14)))], root)
    return root


def clown(j, z0):
    """Chubby jester from the waist up, standing at height z0."""
    j.lathe((0, 0, z0), "Z", [(0.42, 0, "ToyTeal"), (0.50, 0.05, "ToyTeal"), (0.50, 0.22, "ToyTeal"),
                              (0.40, 0.42, "ToyTeal"), (0.26, 0.52, "ToyTeal")], 20, cap_start="ToyTeal", cap_end="ToyTeal")
    for z in (0.14, 0.32):
        ball(j, (0, -0.49 + 0.18 * (z - 0.14), z0 + z), (0.065, 0.05, 0.065), "Gold", 10, 6)
    for s in (1, -1):                                                    # arms thrown up
        sweep(j, [(s * 0.36, 0, z0 + 0.32), (s * 0.60, -0.06, z0 + 0.36), (s * 0.74, -0.12, z0 + 0.56)],
              [0.13, 0.12, 0.11], "ToyRed" if s > 0 else "ToyYellow", 10)
        ball(j, (s * 0.78, -0.14, z0 + 0.70), (0.13, 0.12, 0.14), "White", 12, 8)
    ruff = c.MeshBuilder()
    ruff.lathe((0, 0, z0 + 0.52), "Z", [(0.10, 0.06, "CartonCream"), (0.62, 0.04, "CartonCream"),
                                        (0.62, 0.0, "CartonCream"), (0.10, -0.04, "CartonCream")], 32)
    for v in ruff.bm.verts:
        if v.co.xy.length > 0.3:
            v.co.z += 0.055 * math.sin(8 * math.atan2(v.co.y, v.co.x))
    j.merge(ruff)
    head = Vector((0, -0.02, z0 + 1.00))
    ball(j, head, (0.52, 0.50, 0.49), "White", 20, 12)
    ball(j, head + Vector((0, -0.53, -0.02)), (0.12, 0.12, 0.12), "ToyRed", 12, 8)
    for s in (1, -1):
        ball(j, head + Vector((s * 0.19, -0.465, 0.12)), (0.06, 0.035, 0.085), "Black", 10, 6)
        ball(j, head + Vector((s * 0.18, -0.497, 0.15)), (0.018, 0.012, 0.025), "White", 6, 4)
        ball(j, head + Vector((s * 0.31, -0.375, -0.09)), (0.10, 0.045, 0.075), "Blush", 10, 6)
    smile(j, head, 0.515, 0.27, 0.27, 0.028, "ToyRed")
    # jester cap: band, then three floppy horns with bells
    torus(j, Matrix.Translation(head + Vector((0, 0.02, 0.27))) @ Matrix.Rotation(math.radians(-12), 4, "X"),
          0.42, 0.075, "ToyYellow", 24, 6)
    for (x, y, z), mat in (((0.62, 0.02, 0.36), "ToyRed"), ((-0.62, 0.02, 0.36), "ToyTeal"), ((0.0, 0.66, 0.36), "ToyYellow")):
        tip = Vector((x, y, z))
        out = Vector((x, y, 0)).normalized()
        path = [out * 0.10 + Vector((0, 0.02, 0.24)), out * 0.17 + Vector((0, 0.02, 0.52)),
                out * 0.36 + Vector((0, 0.02, 0.68)), out * 0.55 + Vector((0, 0.02, 0.62)), tip + Vector((0, 0, 0.06))]
        sweep(j, [head + p for p in path], [0.34, 0.27, 0.19, 0.12, 0.05], mat, 12)
        ball(j, head + tip + Vector((0, 0, 0.02)), (0.085, 0.085, 0.085), "Gold", 10, 6)


def tractor_wheel(name, x, y, r, width, lugs, root):
    """Fat tractor wheel: soft tyre, chunky lugs, cream dish. Pivot at the axle."""
    s = 1 if x > 0 else -1
    at, h, g = Vector((x, y, r)), width / 2, r - 0.05
    b = c.MeshBuilder()
    b.lathe(at, "X", [(0.10 * r, -h * 0.5, "Rust"), (0.58 * r, -h * 0.5, "CartonCream"), (0.62 * r, -h * 0.95, "Tire"),
                      (0.80 * r, -h, "Tire"), (g - 0.03, -h * 0.85, "Tire"), (g, -h * 0.55, "Tire"),
                      (g, h * 0.55, "Tire"), (g - 0.03, h * 0.85, "Tire"), (0.80 * r, h, "Tire"),
                      (0.62 * r, h * 0.95, "CartonCream"), (0.56 * r, h * 0.55, "CartonCream"),
                      (0.26 * r, h * 0.35, "Rust"), (0.24 * r, h * 0.80, "Rust"), (0.12 * r, h * 0.95, "Rust")],
            24, cap_start="Rust", cap_end="Rust", flip=s < 0, sharp_angle=50)
    for i in range(lugs):
        for side in (1, -1):
            a = 2 * math.pi * (i + (0.5 if side < 0 else 0)) / lugs
            m = (Matrix.Translation(at) @ Matrix.Rotation(a, 4, "X") @ Matrix.Translation((side * h * 0.48, 0, r - 0.045))
                 @ Matrix.Rotation(math.radians(side * 28), 4, "Z"))
            b.block(m, (h * 0.98, 0.075, 0.09), "Tire")
    for v in b.bm.verts:
        v.co.z = max(v.co.z, 0.0)
    b.to_object(name, root, origin=at)
    pts = [(x + e * h, y + r * math.sin(a), r + r * math.cos(a)) for e in (-0.95, 0.95)
           for a in (2 * math.pi * k / 16 for k in range(16))]
    c.convex_collider(f"Collider_{name}", [(p, p) for p in pts], root)


def rust_patch(u, v, size, seed):
    return [(u + size * (1 + 0.28 * math.sin(2 * a + seed) + 0.16 * math.sin(3 * a + 2 * seed)) * math.cos(a),
             v + size * 0.65 * (1 + 0.25 * math.sin(3 * a + seed)) * math.sin(a))
            for a in (2 * math.pi * i / 12 for i in range(12))]


def build_tractor(name):
    """Chubby old farm tractor: round nose, big eyes for lamps, rust."""
    root = c.empty(name, size=1.0)
    b = c.MeshBuilder()
    green = "TractorGreen"
    # engine, gearbox and axles
    b.box((-0.27, -1.30, 0.55), (0.27, 0.15, 0.95), "Metal", bevel=0.04)
    b.box((-0.32, 0.05, 0.50), (0.32, 1.15, 1.08), "Metal", bevel=0.06)
    b.cylinder((0, 0.72, 0.82), 0.13, 1.30, "X", "Metal", 12)
    b.cylinder((0, -1.05, 0.46), 0.075, 1.10, "X", "Metal", 10)
    b.box((-0.12, -1.15, 0.42), (0.12, -0.95, 0.60), "Metal")
    b.box((-0.10, 1.10, 0.52), (0.10, 1.38, 0.62), "Metal", bevel=0.02)            # drawbar
    # bonnet: a fat rounded loaf, blunt at the front
    b.box((-0.43, -1.50, 0.88), (0.43, 0.10, 1.58), green, bevel=0.19)
    slab(b, Matrix.Identity(4), [(-0.27, 0.98), (0.27, 0.98), (0.27, 1.40), (-0.27, 1.40)], -1.53, -1.42, "CartonCream", bevel=0.03)
    for i in range(5):
        x = -0.18 + 0.09 * i
        b.box((x - 0.022, -1.55, 1.03), (x + 0.022, -1.50, 1.35), "Metal")
    for s in (1, -1):                                                               # lamps like wide eyes
        lamp = Vector((s * 0.52, -1.26, 1.36))
        ball(b, lamp + Vector((0, 0.03, 0)), (0.19, 0.20, 0.19), green, 16, 8)
        b.cylinder(lamp + Vector((0, -0.10, 0)), 0.20, 0.07, "Y", "CartonCream", 18)
        ball(b, lamp + Vector((0, -0.125, 0)), (0.165, 0.055, 0.165), "White", 16, 6)
        b.tube((s * 0.40, -1.18, 1.22), (s * 0.50, -1.18, 1.30), 0.04, "Metal", 6)
    # cowl, wheel, seat
    b.box((-0.40, 0.02, 1.05), (0.40, 0.26, 1.66), green, bevel=0.10)
    b.tube((0, 0.20, 1.55), (0, 0.44, 1.78), 0.03, "Metal", 8)
    m = Matrix.Translation((0, 0.45, 1.79)) @ Matrix.Rotation(math.radians(-46), 4, "X")
    torus(b, m, 0.23, 0.032, "Black", 18, 6)
    for a in range(3):
        e = m @ Vector((0.22 * math.cos(2.094 * a), 0.22 * math.sin(2.094 * a), 0))
        b.tube((0, 0.45, 1.79), e, 0.018, "Black", 5)
    b.box((-0.45, 0.20, 1.02), (0.45, 0.62, 1.09), "Rust", bevel=0.02)               # footplate
    b.tube((0, 0.92, 1.05), (0, 0.92, 1.30), 0.06, "Metal", 8)
    b.box((-0.30, 0.68, 1.28), (0.30, 1.16, 1.42), "Boot", bevel=0.06)
    b.box((-0.29, 1.06, 1.34), (0.29, 1.20, 1.76), "Boot", bevel=0.06)
    # mudguards hug the back wheels
    for s in (1, -1):
        b.arch(0.72, 0.82, 0.90, 0.97, 12, 158, *c.xr(s, 0.48, 1.05), green, segments=10)
        slab(b, Matrix.Rotation(math.radians(90 * s), 4, "Z"),
             rust_patch(s * -0.62, 1.12, 0.17, 0.7), -0.445, -0.40, "Rust")
        slab(b, Matrix.Rotation(math.radians(90 * s), 4, "Z"),
             rust_patch(s * -0.95, 1.33, 0.09, 2.6), -0.445, -0.40, "Rust")
        for a, wide in ((62, 0.17), (118, 0.11)):                                    # and on the mudguards
            slab(b, Matrix.Translation((s * 0.77, 0.72, 0.82)) @ Matrix.Rotation(math.radians(-a), 4, "X"),
                 rust_patch(0.0, 0.0, wide, a), -0.985, -0.94, "Rust")
    # chimney with a flap
    b.cylinder((0.20, -0.72, 1.90), 0.055, 0.75, "Z", "Rust", 10)
    b.cylinder((0.20, -0.72, 1.86), 0.095, 0.38, "Z", "Metal", 12)
    b.block(Matrix.Translation((0.20, -0.70, 2.31)) @ Matrix.Rotation(math.radians(28), 4, "X"), (0.13, 0.15, 0.02), "Rust")
    b.to_object("Body", root)
    for s, side in ((1, "L"), (-1, "R")):
        tractor_wheel(f"Wheel_F{side}", s * 0.66, -1.05, 0.46, 0.32, 12, root)
        tractor_wheel(f"Wheel_R{side}", s * 0.78, 0.72, 0.84, 0.50, 14, root)
    st = c.MeshBuilder()
    tie_downs(st, [(-1.95, (0.12, -1.28, 0.62)), (-0.35, (0.27, -0.35, 0.72)), (1.95, (0.10, 1.32, 0.58))])
    st.to_object("Straps", root)
    c.convex_collider("Collider_Body", [((-0.43, -1.50, 0.70), (0.43, 0.25, 1.58)), ((-0.32, 0, 0.50), (0.32, 1.35, 1.20))], root)
    c.convex_collider("Collider_Seat", [((-0.45, 0.20, 1.05), (0.45, 1.20, 1.76))], root)
    return root


def paint(b, patches, mat):
    """Colour round patches [(center, radii), ...] of the skin, with clean edges:
    the vertices next to an edge are pulled onto it, so it does not zigzag."""
    bmesh.ops.triangulate(b.bm, faces=b.bm.faces[:])

    def depth(p):
        out = []
        for i, (center, radii) in enumerate(patches):
            d = Vector([(p[k] - center[k]) / radii[k] for k in range(3)])
            wobble = 0.10 * math.sin(3 * math.atan2(d.z, d.y) + 2 * i) + 0.06 * math.sin(5 * math.atan2(d.z, d.y) + i)
            out.append(d.length - 1 + wobble)
        return min(out)
    at = {v: depth(v.co) for v in b.bm.verts}
    pulls = {}
    for e in b.bm.edges:
        p, q = e.verts
        if at[p] * at[q] < 0:
            near, far = (p, q) if abs(at[p]) < abs(at[q]) else (q, p)
            pulls.setdefault(near, []).append(near.co.lerp(far.co, at[near] / (at[near] - at[far])))
    for v, spots in pulls.items():
        v.co = sum(spots, Vector()) / len(spots)
        at[v] = 0.0
    b._tag([f for f in b.bm.faces if sum(at[v] for v in f.verts) < 0], mat, smooth=True)


def build_cattle(name):
    """Chubby toy cow or bull: big round head, fat body, stubby legs."""
    root = c.empty(name, size=1.0)
    bull = name.endswith("Bull")
    hide = "BullBrown" if bull else "CowWhite"
    snout = "BullCream" if bull else "CowPink"

    skin = c.MeshBuilder()
    ball(skin, (0, 0.18, 0.80), (0.57, 0.84, 0.52), hide, 20, 12)
    ball(skin, (0, -0.48, 0.92), (0.42, 0.42, 0.42), hide, 16, 10)
    if bull:                                                     # heavy shoulders
        ball(skin, (0, -0.28, 1.06), (0.58, 0.50, 0.46), hide, 16, 10)
    b = fuse(skin, hide, 0.05, 0.135)
    if bull:
        paint(b, [((0, -0.95, 0.62), (0.30, 0.45, 0.36))], "BullCream")
    else:
        paint(b, [((0.55, -0.12, 1.02), (0.42, 0.34, 0.36)), ((0.50, 0.70, 0.80), (0.36, 0.25, 0.30)),
                  ((-0.52, 0.30, 1.00), (0.44, 0.44, 0.34)), ((-0.45, -0.48, 0.78), (0.28, 0.20, 0.24))], "CowBlack")
        ball(b, (0, 0.46, 0.33), (0.20, 0.22, 0.12), "CowPink", 10, 5)
        for x, y in ((0.08, 0.39), (-0.08, 0.39), (0.08, 0.54), (-0.08, 0.54)):
            ball(b, (x, y, 0.22), (0.035, 0.035, 0.055), "CowPink", 5, 3)
    b.to_object("Body", root)

    at = Vector((0, -0.92, 1.26 if bull else 1.30))              # middle of the head
    h = c.MeshBuilder()
    ball(h, at, (0.41, 0.37, 0.39), hide, 18, 10)
    if not bull:
        paint(h, [(at + Vector((0.36, 0.13, 0.22)), (0.27, 0.32, 0.30))], "CowBlack")
    ball(h, at + Vector((0, -0.29, -0.17)), (0.35, 0.23, 0.22), snout, 16, 8)
    for s in (1, -1):
        ball(h, at + Vector((s * 0.13, -0.495, -0.10)), (0.042, 0.025, 0.055), "Boot", 7, 4)
        ball(h, at + Vector((s * 0.245, -0.292, 0.09)), (0.050, 0.035, 0.068), "Black", 8, 6)
        ball(h, at + Vector((s * 0.235, -0.325, 0.115)), (0.016, 0.010, 0.020), "White", 5, 3)
        ear = Matrix.Translation(at + Vector((s * 0.50, 0.02, 0.12))) @ Matrix.Rotation(math.radians(s * 14), 4, "Y")
        for scale, dy, mat in (((0.19, 0.055, 0.105), 0.0, "CowBlack" if s > 0 and not bull else hide),
                               ((0.13, 0.03, 0.065), -0.036, snout)):
            e = c.MeshBuilder()
            ball(e, (0, dy, 0), scale, mat, 8, 5)
            bmesh.ops.transform(e.bm, matrix=ear, verts=e.bm.verts)
            h.merge(e)
        if bull:
            path = [(0.20, 0.02, 0.30), (0.38, 0.01, 0.34), (0.53, -0.02, 0.38), (0.65, -0.06, 0.46), (0.71, -0.11, 0.57),
                    (0.72, -0.16, 0.68), (0.69, -0.20, 0.78)]
            sweep(h, [at + Vector((s * x, y, z)) for x, y, z in path], [0.10, 0.095, 0.085, 0.072, 0.055, 0.035, 0.012],
                  "Boot", 8)
        else:
            path = [(0.23, 0.00, 0.27), (0.33, -0.01, 0.38), (0.35, -0.03, 0.50)]
            sweep(h, [at + Vector((s * x, y, z)) for x, y, z in path], [0.075, 0.06, 0.025], "BullCream", 8)
    smile(h, at + Vector((0, -0.27, -0.13)), 0.262, 0.13, 0.12, 0.013, "Boot")
    for x, lean in ((0.0, 0.03), (0.08, 0.08), (-0.08, -0.06)):       # tuft: locks falling over the brow
        sweep(h, [at + Vector(p) for p in ((x * 0.6, 0.06, 0.36), (x, -0.08, 0.45), (x + lean * 0.6, -0.22, 0.41),
                                           (x + lean, -0.31, 0.29))],
              [0.07, 0.095, 0.075, 0.015], "Boot" if bull else "CowBlack", 7)
    h.to_object("Head", root, origin=(0, -0.58, 1.08))

    for s, side in ((1, "L"), (-1, "R")):
        for y, end in ((-0.36, "F"), (0.66, "R")):
            leg = c.MeshBuilder()
            leg.lathe((s * 0.29, y, 0), "Z", [(0.165, 0, "Boot"), (0.155, 0.13, "Boot"), (0.145, 0.14, hide),
                                              (0.150, 0.28, hide), (0.185, 0.44, hide), (0.185, 0.56, hide),
                                              (0.13, 0.67, hide), (0, 0.71, hide)], 12, cap_start="Boot")
            leg.to_object(f"Leg_{end}{side}", root, origin=(s * 0.29, y, 0.54))
    t = c.MeshBuilder()
    sweep(t, [(0, 0.80, 0.98), (0, 0.98, 1.03), (0.01, 1.08, 0.93), (0.03, 1.11, 0.78), (0.05, 1.11, 0.62)],
          [0.055, 0.05, 0.04, 0.035, 0.03], hide, 6)
    ball(t, (0.055, 1.11, 0.54), (0.07, 0.07, 0.13), "Boot" if bull else "CowBlack", 8, 5)
    t.to_object("Tail", root, origin=(0, 0.88, 1.00))

    c.convex_collider("Collider_Body", slices((0, 0.10, 0.85), (0.58, 0.92, 0.50))
                      + [((-0.45, -0.52, 0), (0.45, 0.82, 0.4))], root)
    c.convex_collider("Collider_Head", slices(at + Vector((0, -0.12, -0.03)), (0.41, 0.42, 0.42)), root)
    return root


CARGO = [("Cargo_Duck", build_duck), ("Cargo_Duck_Dented", build_duck), ("Cargo_Milk", build_milk),
         ("Cargo_MilkBottle", build_bottle), ("Cargo_Gnome", build_gnome),
         ("Cargo_JackBox", build_jackbox), ("Cargo_JackBox_Open", build_jackbox),
         ("Cargo_Tractor", build_tractor), ("Cargo_Cow", build_cattle), ("Cargo_Bull", build_cattle)]


def check_size(root):
    """The load must fit the lowboy deck and stay as low as the cab's top."""
    pts = [o.location + v.co for o in root.children if not o.name.startswith(("Collider", "Straps"))
           for v in o.data.vertices]
    size = [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]
    print(f"SIZE {root.name}: " + " x ".join(f"{s:.2f}" for s in size))
    if root.name == "Cargo_JackBox_Open":     # popping up above the cab is the joke
        size[2] = 0
    limit = STALL_SIZE if root.name in LIVESTOCK else MAX_SIZE
    assert all(s <= m for s, m in zip(size, limit)), f"{root.name} is too big: {size}"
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
        if c.only() and name not in c.only():
            continue
        c.reset_scene()
        root = build(name)
        check_size(root)
        if name in REBUILT:
            c.check_joints(root)
            c.check_hitbox(root, 0.12)
        tris = c.visible_tris(root)
        budget = ANIMAL_TRI_BUDGET if name in LIVESTOCK else TRI_BUDGET
        print(f"TRIS {name}={tris} budget={budget}")
        assert tris <= budget, f"{name} over budget: {tris} > {budget}"
        exp = c.expected(root)
        c.check_fbx(c.export_fbx(root, name + ".fbx"), exp)


def preview_lineup(names, filename):
    """Four models on their own, by day."""
    c.reset_scene()
    for i, name in enumerate(names):
        root = import_fbx(name)
        root.location = (3.1 * (i - 1.5), 0, 0)
        root.rotation_euler.z += math.radians(62 if name == "Cargo_Milk" else 28)
        part(root, "Straps").hide_render = True
    cam = c.preview_scene()
    c.studio_mode()
    cam.data.lens = 38
    cam.location = (0, -13.5, 3.6)
    c.look_at(cam, (0, 0, 1.45))
    c.render(filename)


def preview_livestock(night):
    """Cow and bull by day, and as the headlamps find them."""
    c.reset_scene()
    for name, x, turn in (("Cargo_Cow", -1.1, 28), ("Cargo_Bull", 1.1, -28)):
        root = import_fbx(name)
        root.location.x = x
        root.rotation_euler.z += math.radians(turn)
    if night:
        cab = import_fbx("Truck_Cab")
        cab.rotation_euler.z += math.pi                  # faces the animals
        cab.location = (0, -13, 0)
        bpy.context.view_layer.update()
    cam = c.preview_scene(moon=0.3)
    if night:
        for o in cab.children:
            if o.name.startswith("Headlight"):
                p = o.matrix_world.translation.copy()
                c.add_light("SPOT", "Headlamp", p, 1500, (1.0, 0.9, 0.7), target=(p.x * 0.5, 0, 0.8),
                            spot_size=math.radians(55), spot_blend=0.6)
    else:
        c.studio_mode()
    cam.data.lens = 38
    cam.location = (0, -5.6, 1.7)
    c.look_at(cam, (0, 0, 0.95))
    c.render(f"cargo_livestock_{'night' if night else 'day'}.png")


def preview_pen(night):
    """Cow, bull and cow in the stalls of the pen trailer."""
    c.reset_scene()
    cab, trailer = import_fbx("Truck_Cab"), import_fbx("Trailer_Pen")
    trailer.location = cab.location + part(cab, "FifthWheel").location - part(trailer, "Kingpin").location
    for i, name in enumerate(("Cargo_Cow", "Cargo_Bull", "Cargo_Cow"), 1):
        import_fbx(name).location = trailer.location + part(trailer, f"CargoMount_{i}").location
    bpy.context.view_layer.update()
    at = trailer.location + Vector((0, 3.6, 0))
    cam = c.preview_scene(moon=0.8, fill_at=(8, 0, 6) if night else None, fill_target=at)
    cam.data.lens = 30
    if night:
        c.headlamps(cab)
        cam.location = (6.0, 3.0, 3.4)
        c.look_at(cam, at + Vector((0, 0.3, 2.1)))
    else:
        c.studio_mode()
        cam.location = (6.5, 16.5, 4.6)
        c.look_at(cam, (0, 7.5, 1.8))
    c.render(f"trailer_pen_{'night' if night else 'day'}.png")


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
        c.look_at(cam, at + Vector((0, 0, 2.0 if name.endswith("Open") else 1.3)))
    else:
        c.studio_mode()
        cam.location = (9.5, -6.5, 3.4)
        c.look_at(cam, (0, 4.6, 1.9))
    c.render(f"{name.lower()}_{'night' if night else 'day'}.png")


def main():
    build_models()
    if c.only():
        return
    names = [name for name, _ in CARGO]
    preview_lineup(names[:4], "cargo_lineup.png")
    preview_lineup(names[4:8], "cargo_lineup_2.png")
    for name in ("Cargo_Duck", "Cargo_Milk", "Cargo_Gnome", "Cargo_Tractor"):
        for night in (False, True):
            preview_rig(name, night)
    preview_rig("Cargo_JackBox", night=False)
    preview_rig("Cargo_JackBox_Open", night=True)
    for night in (False, True):
        preview_livestock(night)
        preview_pen(night)
    c.reset_scene()
    for i, (name, _) in enumerate(CARGO):
        import_fbx(name).location = (3.6 * i, 0, 0)
    c.save_blend("cargo.blend")


main()
