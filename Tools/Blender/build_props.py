"""Build the prop set: forest, rocks and roadside furniture.

Run:  blender -b --factory-startup -P Tools/Blender/build_props.py [-- Prop_Name ...]
(build_truck.py and build_roads.py first: the previews use their FBX files)

Outputs (Assets/Art/Models/):
  Conifers  Prop_Spruce_A (13 m), Prop_Spruce_B (8 m), Prop_Pine_Tall (15 m)
  Broadleaf Prop_Oak_Large (11 m), Prop_Oak_Medium (7.5 m), Prop_Tree_Column (10 m),
            Prop_Sapling (2 m), Prop_DeadTree (8 m)
  Shrubs    Prop_Bush_A, Prop_Bush_B
  Rocks     Prop_Boulder_Large, Prop_Boulder_Sandstone (boulder piles),
            Prop_Rock_Slab, Prop_Boulder_Mossy, Prop_Rock_A, Prop_Rock_Small,
            Prop_Pebbles
  Wood      Prop_Log_Hollow, Prop_Log_Broken, Prop_Stump
  Ground    Prop_GrassTuft, Prop_Mushrooms, Prop_Fern
  Roadside  Prop_UtilityPole, Prop_ReflectorPost, Prop_Guardrail4, Prop_SignCurve
  Tools/Blender/previews/props_forest.png, props_ground.png,
    props_roadside.png, props_night.png
  Tools/Blender/build/props.blend (not in Git): every prop

Style: smooth, rounded and chunky, with plain palette colours, no textures and
dark, muted greens. Props in REBUILT have this look; the others are still flat
shaded with big facets, and a lighter shade on faces that look at the sky.
Every prop: root at ground level, Body (mesh), Collider (convex, for a
Unity MeshCollider, hidden). Bushes, pebbles, grass, mushrooms and ferns
have no Collider, so the truck can drive through them.
Extra points:
  Prop_UtilityPole  Wire_L, Wire_C, Wire_R   where cables attach
  Prop_Guardrail4   End                      snap the next section here
Facing: the sign and reflector post face +Y (Unity -Z), towards traffic
driving forward (-Y) on a road tile, so they read correctly when placed
unrotated. The sign shows a curve to the left; scale X by -1 for a right
curve. The guardrail runs from the root to End along -Y with its traffic
side to +X (left), so it goes on the right of the road. Logs lie along Y.
Blender -Y is forward (Unity +Z).
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils.bvhtree import BVHTree

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402

V = c.Vector
UP = V((0, 0, 1))
TRI_BUDGET = 2000                      # per prop, except the tall ones:
BIG_BUDGET = 5000
REBUILT = ("Prop_Spruce_A",)            # in the smooth style: joints are checked


# --------------------------------------------------------------------------
# shared builders
# Nature props not yet in REBUILT: big flat facets, muted colours, and a
# lighter shade on faces that look at the sky.

def flat(b):
    for f in b.bm.faces:
        f.smooth = False


def light_tops(b, dark, light, min_z):
    """Faces of material `dark` whose normal points up more than min_z get
    `light` (sunlit tops of leaves, needles and rocks)."""
    if dark not in b.mats:
        return
    d, l = b._mat_index(dark), b._mat_index(light)
    for f in b.bm.faces:
        f.normal_update()
        if f.material_index == d and f.normal.z > min_z:
            f.material_index = l


def icosphere(b, center, radius, subdiv, scale=(1, 1, 1)):
    """Icosphere verts (subdiv 1 = 20 faces, 2 = 80, 3 = 320)."""
    verts = bmesh.ops.create_icosphere(b.bm, subdivisions=subdiv, radius=radius)["verts"]
    for v in verts:
        v.co = V((center[0] + v.co.x * scale[0], center[1] + v.co.y * scale[1],
                  center[2] + v.co.z * scale[2]))
    return verts


def jitter(verts, rng, amount):
    for v in verts:
        v.co += V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * amount


def _evaluate(me, kind, **props):
    """Apply one modifier to a mesh; returns the new mesh (old one removed)."""
    ob = bpy.data.objects.new("_tmp", me)
    bpy.context.scene.collection.objects.link(ob)
    mod = ob.modifiers.new(kind, kind)
    for k, v in props.items():
        setattr(mod, k, v)
    out = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return out


def fuse(b, voxel, target):
    """Make the builder's parts one seamless surface: a voxel remesh melts
    every overlapping tube, cap and joint together (voxel = detail size, m;
    None to skip), then a decimate brings it back to about `target`
    triangles, keeping more of them where the shape bends. Each new face
    takes the material of the nearest original face."""
    src = b.bm.copy()
    src.faces.ensure_lookup_table()
    me = bpy.data.meshes.new("_fuse")
    b.bm.to_mesh(me)
    if voxel:
        me = _evaluate(me, "REMESH", mode="VOXEL", voxel_size=voxel)
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    if tris > target:
        me = _evaluate(me, "DECIMATE", ratio=target / tris, use_collapse_triangulate=True)
    bvh = BVHTree.FromBMesh(src)
    bm = bmesh.new()
    bm.from_mesh(me)
    # decimation leaves slivers the FBX round trip would drop: clean them
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    seen, fins = {}, set()                           # coincident face pairs: thin fins
    for f in bm.faces:
        key = frozenset(v.index for v in f.verts)
        if key in seen:
            fins |= {f, seen[key]}
        seen[key] = f
    bmesh.ops.delete(bm, geom=list(fins), context="FACES_ONLY")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    for f in bm.faces:
        idx = bvh.find_nearest(f.calc_center_median())[2]
        f.material_index = src.faces[idx].material_index
    bpy.data.meshes.remove(me)
    src.free()
    b.bm.free()
    b.bm = bm


def append(b, other, mat):
    """Add another builder's geometry to b, all of it in material `mat`."""
    me = bpy.data.meshes.new("_append")
    other.bm.to_mesh(me)
    other.bm.free()
    before = set(b.bm.faces)
    b.bm.from_mesh(me)
    bpy.data.meshes.remove(me)
    b._tag([f for f in b.bm.faces if f not in before], mat)


def canopy(b, rng, center, clumps, subdiv, blend, flat_base=0.35, mat="Leaves", rough=0.05,
           stretch=1.0):
    """One closed leaf shell around a set of clumps [(center, radius)].
    Each vertex of an icosphere moves out along its ray from `center` to a
    smooth maximum (soft union, width `blend` m) of where that ray leaves
    the clumps, so the lobes make one crown instead of separate balls.
    The underside is pulled up flatter; rough breaks up the facets."""
    cen = V(center)
    verts = icosphere(b, cen, 1.0, subdiv)
    for v in verts:
        # stretch > 1 sends more rays up and down, for tall crowns
        u = V(((v.co - cen).x, (v.co - cen).y, (v.co - cen).z * stretch)).normalized()
        exits = []
        for p, r in clumps:
            d = V(p) - cen
            along = u.dot(d)
            miss = d.length_squared - along * along
            if miss < r * r:
                exits.append(along + math.sqrt(r * r - miss))
        t = blend * math.log(sum(math.exp(e / blend) for e in exits)) if exits else 0.3
        if u.z < 0:
            t *= 1 - flat_base * (-u.z)
        v.co = cen + u * t * rng.uniform(1 - rough, 1 + rough)
    b._tag({f for v in verts for f in v.link_faces}, mat)
    return verts


def crown(b, rng, center, clumps, blend, target, subdiv=5, **kw):
    """Leaf crown built fine (subdiv 5 = 5120 faces) and decimated to about
    `target` triangles: smooth, detailed lobes without the cost."""
    t = c.MeshBuilder()
    canopy(t, rng, center, clumps, subdiv, blend, **kw)
    fuse(t, None, target)
    append(b, t, "Leaves")


def sweep(b, pts, radii, mat, segs):
    """One continuous closed tube through pts with a radius at each point:
    rings follow the bend (each ring's frame carried on from the last, so
    it does not twist), capped at both ends. No seams between pieces."""
    pts = [V(p) for p in pts]
    n = len(pts)
    rings = []
    normal = None
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        if normal is None:
            normal = perp(t)
        else:
            normal = (normal - t * normal.dot(t)).normalized()
        other = t.cross(normal)
        rings.append([b.bm.verts.new(p + (normal * math.cos(a) + other * math.sin(a)) * radii[i])
                      for a in (2 * math.pi * k / segs for k in range(segs))])
    faces = [b.bm.faces.new((r0[k], r0[(k + 1) % segs], r1[(k + 1) % segs], r1[k]))
             for r0, r1 in zip(rings, rings[1:]) for k in range(segs)]
    faces += [b.bm.faces.new(rings[0]), b.bm.faces.new(list(reversed(rings[-1])))]
    b._tag(faces, mat)


def tube_chain(b, pts, r0, r1, mat, segs):
    """Tapered limb through pts as one seamless sweep; returns the radii."""
    n = len(pts) - 1
    radii = [r0 + (r1 - r0) * i / n for i in range(n + 1)]
    sweep(b, pts, radii, mat, segs)
    return radii


def bent(rng, start, direction, length, pieces, wander):
    d = direction.normalized()
    pts = [V(start)]
    for _ in range(pieces):
        d = (d + V((rng.uniform(-wander, wander), rng.uniform(-wander, wander),
                    rng.uniform(-wander, wander) * 0.6))).normalized()
        pts.append(pts[-1] + d * length / pieces)
    return pts, d


def roots(b, rng, r0, n, mat, segs=5):
    for i in range(n):
        a = 2 * math.pi * (i + rng.uniform(-0.25, 0.25)) / n
        d = V((math.cos(a), math.sin(a), 0))
        pts = [d * r0 * 0.6 + V((0, 0, r0 * 1.0)), d * r0 * 1.5 + V((0, 0, 0.08)),
               d * r0 * rng.uniform(2.2, 2.8) + V((0, 0, -0.1))]
        tube_chain(b, pts, r0 * 0.45, r0 * 0.12, mat, segs)


def trunk(b, height, r0, r_top, mat, segs=6):
    """Faceted trunk with a flared base."""
    b.lathe((0, 0, 0), "Z", [(r0 * 1.4, -0.3, mat), (r0 * 1.1, 0.3, mat), (r0, height * 0.4, mat),
                             (r_top, height, mat)], segs, cap_start=mat, cap_end=mat)


def cone(b, rng, z_base, height, radius, sides, mat, twist=0.0):
    """A chunky cone tier: apex, a creased mid ring, and a jagged rim whose
    branch tips hang lower and further out than the notches between them."""
    bm = b.bm
    apex = bm.verts.new((rng.uniform(-0.04, 0.04) * radius, rng.uniform(-0.04, 0.04) * radius,
                         z_base + height))
    mid, rim, under = [], [], []
    for i in range(sides):
        a = twist + 2 * math.pi * i / sides + rng.uniform(-0.08, 0.08)
        r = radius * 0.55 * rng.uniform(0.9, 1.08)
        mid.append(bm.verts.new((r * math.cos(a), r * math.sin(a),
                                 z_base + height * rng.uniform(0.42, 0.5))))
    for i in range(2 * sides):
        a = twist + math.pi * i / sides + rng.uniform(-0.05, 0.05)
        tip = i % 2 == 0
        r = radius * (rng.uniform(0.98, 1.08) if tip else rng.uniform(0.74, 0.82))
        z = z_base + (-0.12 * height if tip else 0.02 * height) + rng.uniform(-0.03, 0.03) * height
        rim.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        under.append(bm.verts.new((0.28 * r * math.cos(a), 0.28 * r * math.sin(a), z_base + 0.18 * height)))
    n2 = 2 * sides
    faces = []
    for i in range(sides):
        j = (i + 1) % sides
        s0, s1, s2 = rim[2 * i], rim[2 * i + 1], rim[(2 * i + 2) % n2]
        faces += [bm.faces.new((apex, mid[i], mid[j])), bm.faces.new((mid[i], s0, s1)),
                  bm.faces.new((mid[i], s1, mid[j])), bm.faces.new((mid[j], s1, s2))]
    faces += [bm.faces.new((under[k], under[(k + 1) % n2], rim[(k + 1) % n2], rim[k])) for k in range(n2)]
    faces.append(bm.faces.new(list(reversed(under))))
    b._tag(faces, mat)


# --------------------------------------------------------------------------
# trees

def build_conifer(name, height, radius, tiers, sides, seed, slim=1.0):
    """Spruce or pine as one closed surface from the roots to the tip: the trunk
    flares into roots, and each skirt of drooping branches rolls over its rim and
    runs back in underneath to where the next one starts. slim < 1 is a narrow pine."""
    rng = random.Random(seed)
    root = c.empty(name, size=1.0)
    b = c.MeshBuilder()
    r0, z0 = height * 0.028, height * 0.15
    lean = [rng.uniform(-1, 1) * 0.012 * height for _ in range(2)]
    segs = 5 * sides                                 # five sides to a branch, so each one is round

    # rings from the ground up: (z, radius, lobes, droop, turn, material of the band above it)
    lobe = 2 * math.pi / segs
    rings = [(-0.3, r0 * 2.1, 0.30, 0.0, 0.0, "PineBark"), (r0 * 0.35, r0 * 1.75, 0.26, 0.0, 0.0, "PineBark"),
             (r0 * 1.6, r0 * 1.12, 0.10, 0.0, 0.0, "PineBark"), (z0 * 1.12, r0 * 0.9, 0.0, 0.0, 0.0, "Needles")]
    step = (height - z0) / (tiers + 0.9)
    for k in range(tiers):
        t = k / max(1, tiers - 1)
        r = radius * (1 - 0.80 * t ** 0.9) * slim * rng.uniform(0.95, 1.05)
        z, tall = z0 + k * step, step * (1.55 if k < tiers - 1 else 1.9)
        turn, sag = 2 * lobe * (k % 2), 0.05 * tall + 0.035 * r
        rings += [(z - 0.03 * tall, r * 0.90, 0.07, sag, turn, "Needles"),           # under the rim
                  (z + 0.13 * tall, r, 0.07, sag, turn, "NeedlesLight"),             # rounded rim
                  (z + 0.46 * tall, r * 0.70, 0.04, sag * 0.4, turn, "NeedlesLight")]
        if k < tiers - 1:
            rings.append((z + step * 1.06, r * 0.36, 0.0, 0.0, 0.0, "Needles"))      # tucked in under the next
    top = height
    loops = []
    for z, r, wave, sag, turn, _ in rings:
        h = max(0.0, z / height)
        loops.append([b.bm.verts.new((
            lean[0] * h * h + r * (1 + wave * math.cos(sides * (a + turn))) * math.cos(a),
            lean[1] * h * h + r * (1 + wave * math.cos(sides * (a + turn))) * math.sin(a),
            z - sag * math.cos(sides * (a + turn)))) for a in (lobe * i for i in range(segs))])
    tip = b.bm.verts.new((*lean, top))
    for (*_, mat), lo, hi in zip(rings, loops, loops[1:]):
        b._tag([b.bm.faces.new((lo[i], lo[(i + 1) % segs], hi[(i + 1) % segs], hi[i])) for i in range(segs)],
               mat, smooth=True)
    b._tag([b.bm.faces.new((loops[-1][i], loops[-1][(i + 1) % segs], tip)) for i in range(segs)], "Needles", smooth=True)
    b._tag([b.bm.faces.new(loops[0][::-1])], "PineBark")
    # round everywhere, rims too: every corner takes the average of the faces around it
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces)
    layer = b.bm.verts.layers.float_vector.new("skin_normal")
    for v in b.bm.verts:
        v.normal_update()
        v[layer] = v.normal
    b.to_object("Body", root)
    ring = lambda r, z: [(r * math.cos(a), r * math.sin(a), z) for a in (math.pi * i / 4 for i in range(8))]
    c.hull_collider("Collider", ring(r0 * 1.7, 0) + ring(r0 * 1.1, r0 * 1.6) + ring(r0 * 0.9, height * 0.5), root)
    return root


def grow(b, rng, start, direction, length, radius, depth, mat, segs, tips, mids):
    """Recursive limb: bent tube, then 2-3 children. Collects tip points."""
    pts, d = bent(rng, start, direction, length, 2 if depth else 1, 0.3)
    radii = tube_chain(b, pts, radius, radius * 0.6, mat, segs)
    if depth == 0:
        tips.append((pts[-1], d))
        return
    mids.append((pts[1], d))
    for i in range(rng.randint(2, 3)):
        side = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.2, 0.9)))
        grow(b, rng, pts[-1] if i else pts[1], (d * 1.2 + side).normalized(),
             length * rng.uniform(0.5, 0.65), radii[-1] * 0.85, depth - 1, mat,
             max(4, segs - 1), tips, mids)


def build_broadleaf(name, height, spread, seed, limbs=4, depth=2):
    """Round-crowned tree: faceted trunk and limbs, one chunky crown shell
    over a lobe at every twig tip."""
    rng = random.Random(seed)
    root = c.empty(name, size=1.0)
    b = c.MeshBuilder()
    r0 = height * 0.045
    ht = height * 0.38
    # one bent trunk from below ground to the fork, flared at the base
    pts, _ = bent(rng, (0, 0, -0.3), V((0.05, 0.03, 1)), ht + 0.3, 4, 0.08)
    sweep(b, pts, [r0 * 1.45, r0 * 1.1, r0, r0 * 0.88, r0 * 0.68], "OakBark", 7)
    fork = pts[-1] - (pts[-1] - pts[-2]).normalized() * r0 * 1.2   # limbs grow out of the trunk
    roots(b, rng, r0, 5, "OakBark")
    tips, mids = [], []
    for i in range(limbs):
        a = 2 * math.pi * i / limbs + rng.uniform(-0.3, 0.3)
        k = spread / height * 2.0
        grow(b, rng, fork, V((math.cos(a) * k, math.sin(a) * k, 1.0)), height * 0.3,
             r0 * 0.6, depth, "OakBark", 6, tips, mids)
    mid_crown = sum((p for p, _ in tips), V()) / len(tips)
    clumps = [(mid_crown + UP * spread * 0.1, spread * 0.6)]
    clumps += [(mid_crown + (p - mid_crown) * 0.9 + UP * spread * 0.15, spread * rng.uniform(0.34, 0.42))
               for p, _ in mids]
    clumps += [(p + d * spread * 0.08, spread * rng.uniform(0.26, 0.34)) for p, d in tips]
    # keep the crown round over the trunk: pull far-out lobes back in
    axis = V((0, 0, mid_crown.z))
    for i, (p, r) in enumerate(clumps):
        off = V((p.x, p.y, 0))
        if off.length > spread * 0.65:
            clumps[i] = (V((0, 0, p.z)) + off.normalized() * spread * 0.65, r)
    clumps += bumps(rng, clumps, spread * 0.2, 22)
    fuse(b, r0 * 0.04, 1600)
    crown(b, rng, axis + UP * spread * 0.1, clumps, spread * 0.02, 2700, rough=0.015)
    flat(b)
    leaf_tones(b, rng)
    b.to_object("Body", root)
    c.convex_collider("Collider", [((-r0, -r0, 0), (r0, r0, ht))], root)
    return root


def leaf_tones(b, rng):
    """Three greens on the leaf facets: bright where they face the sky, mid
    on the sides, dark underneath. A wavy field shifts the bands so the
    colour comes in uneven patches, and a few facets are nudged a tone up or
    down, so the crown is not one flat green."""
    if "Leaves" not in b.mats:
        return
    mid = b._mat_index("Leaves")
    tones = [b._mat_index("LeavesDark"), mid, b._mat_index("LeavesLight")]
    waves = [(V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * 1.6, rng.uniform(0, 6.3))
             for _ in range(3)]
    for f in b.bm.faces:
        if f.material_index != mid:
            continue
        f.normal_update()
        p = f.calc_center_median()
        patch = sum(math.sin(k.dot(p) + ph) for k, ph in waves) / 3     # -1..1
        z = f.normal.z + 0.25 * patch
        t = 0 if z < -0.15 else (2 if z > 0.4 else 1)
        r = rng.random()
        if r < 0.05:
            t = max(0, t - 1)
        elif r > 0.96:
            t = min(2, t + 1)
        f.material_index = tones[t]


def bumps(rng, clumps, size, n):
    """Small extra lobes sitting on the outside of the bigger ones, so the
    crown surface is knobbly rather than smooth."""
    out = []
    big = sorted(clumps, key=lambda c_: -c_[1])[:6]
    for _ in range(n):
        p, r = big[rng.randrange(len(big))]
        d = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.2, 1))).normalized()
        out.append((V(p) + d * r * 0.9, size * rng.uniform(0.7, 1.2)))
    return out


def build_column_tree(name, height, width, seed):
    """Tall narrow broadleaf (poplar-like): crown lobes stacked up a
    straight trunk, widest a third of the way up."""
    rng = random.Random(seed)
    root = c.empty(name, size=1.0)
    b = c.MeshBuilder()
    r0 = height * 0.03
    trunk(b, height * 0.8, r0, r0 * 0.5, "OakBark")
    roots(b, rng, r0, 4, "OakBark")
    z0, z1 = height * 0.25, height * 0.9
    # lobes spiral up the trunk on a smooth taper: widest low down, rounded top
    clumps = []
    n = 14
    for k in range(n):
        t = k / (n - 1)
        z = z0 + 0.4 + (z1 - z0 - 0.9) * t
        r_out = width * 0.5 * math.sin(math.pi * (0.2 + 0.8 * t)) ** 0.6 + 0.2
        a = k * 2.39996 + rng.uniform(-0.2, 0.2)
        off = V((math.cos(a), math.sin(a), 0)) * r_out * 0.4
        clumps.append((V((0, 0, z)) + off, r_out * 0.72))
    clumps += [cb for cb in bumps(rng, clumps, width * 0.14, 24) if cb[0].z < z1 - width * 0.2]
    fuse(b, r0 * 0.08, 500)
    crown(b, rng, (0, 0, (z0 + z1) / 2), clumps, width * 0.02, 2400, flat_base=0.0, rough=0.015,
          stretch=2.5)
    flat(b)
    leaf_tones(b, rng)
    b.to_object("Body", root)
    c.convex_collider("Collider", [((-r0, -r0, 0), (r0, r0, z0))], root)
    return root


def build_sapling(name, seed):
    rng = random.Random(seed)
    root = c.empty(name, size=0.5)
    b = c.MeshBuilder()
    pts, d = bent(rng, (0, 0, -0.1), V((0, 0, 1)), 1.4, 3, 0.15)
    tube_chain(b, pts, 0.04, 0.025, "OakBark", 5)
    top = pts[-1]
    clumps = [(top + V((0, 0, 0.25)), 0.45)]
    for i in range(3):
        a = 2 * math.pi * i / 3 + rng.uniform(-0.3, 0.3)
        p = top + V((math.cos(a) * 0.3, math.sin(a) * 0.3, rng.uniform(-0.05, 0.2)))
        clumps.append((p, 0.32))
        b.tube(top - d * 0.2, p, 0.015, "OakBark", segments=4, radius1=0.008)
    clumps += bumps(rng, clumps, 0.12, 6)
    fuse(b, 0.005, 300)
    crown(b, rng, top + V((0, 0, 0.2)), clumps, 0.02, 600, subdiv=4, rough=0.02)
    flat(b)
    leaf_tones(b, rng)
    b.to_object("Body", root)
    c.convex_collider("Collider", [((-0.04, -0.04, 0), (0.04, 0.04, 1.2))], root)
    return root


def build_dead_tree(name, seed):
    rng = random.Random(seed)
    root = c.empty(name, size=1.0)
    b = c.MeshBuilder()
    r0 = 0.3
    pts, d = bent(rng, (0, 0, -0.3), V((0.2, -0.08, 1)), 7.3, 6, 0.14)
    sweep(b, pts, [r0 * 1.5, r0 * 1.05] + [r0 * (1 - 0.65 * k / 4) for k in range(5)], "DeadWood", 7)
    for i in range(4):                                # snapped top: splinters
        a = 2 * math.pi * i / 4
        off = V((math.cos(a), math.sin(a), 0)) * r0 * 0.2
        b.tube(pts[-1] + off, pts[-1] + off + d * rng.uniform(0.15, 0.5) + off,
               r0 * 0.14, "DeadWood", segments=4, radius1=0.004)
    roots(b, rng, r0, 5, "DeadWood")
    tips, mids = [], []
    for h, n in ((3, 2), (4, 2), (5, 1)):
        for _ in range(n):
            a = rng.uniform(0, 2 * math.pi)
            grow(b, rng, pts[h], V((math.cos(a), math.sin(a), 0.7)), 2.6, r0 * 0.4, 2,
                 "DeadWood", 5, tips, mids)
    fuse(b, 0.01, 2200)
    flat(b)
    b.to_object("Body", root)
    c.convex_collider("Collider", [((-r0, -r0, 0), (r0, r0, 3.5))], root)
    return root


def build_bush(name, size, lobes, seed):
    rng = random.Random(seed)
    root = c.empty(name, size=0.5)
    b = c.MeshBuilder()
    clumps = [((0, 0, size * 0.35), size * 0.5)]
    for i in range(lobes):
        a = 2 * math.pi * i / lobes + rng.uniform(-0.3, 0.3)
        rr = size * rng.uniform(0.35, 0.5)
        r = size * rng.uniform(0.28, 0.36)
        clumps.append(((rr * math.cos(a), rr * math.sin(a), r * 0.6 + rng.uniform(0, size * 0.3)), r))
    clumps += bumps(rng, clumps, size * 0.17, 12)
    crown(b, rng, (0, 0, size * 0.3), clumps, size * 0.02, int(1000 * size / 1.7) + 200, subdiv=4,
          flat_base=0.0, rough=0.02)
    for v in b.bm.verts:                             # sit on the ground
        v.co.z = max(v.co.z, -0.05)
    flat(b)
    leaf_tones(b, rng)
    b.to_object("Body", root)
    return root


# --------------------------------------------------------------------------
# rocks

def chisel(verts, center, rng, cuts, depth):
    """Flatten the rock against random planes for broken, faceted faces."""
    cen = V(center)
    rmax = max((v.co - cen).length for v in verts)
    for _ in range(cuts):
        n = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 1))).normalized()
        d = rmax * rng.uniform(1 - depth, 1 - depth * 0.3)
        for v in verts:
            k = (v.co - cen).dot(n) - d
            if k > 0:
                v.co -= n * k * 0.92


def boulder(b, rng, center, size, scale, subdiv, cuts, mat="Rock"):
    """Rounded, chipped boulder with a flat underside."""
    verts = icosphere(b, center, size, subdiv, scale)
    jitter(verts, rng, size * 0.06)
    chisel(verts, center, rng, cuts, 0.3)
    floor = center[2] - size * scale[2] * 0.75
    for v in verts:
        v.co.z = max(v.co.z, floor)
    b._tag({f for v in verts for f in v.link_faces}, mat)


def slab(b, rng, lo, hi, chip):
    """Angular block: a box with chipped corners, as a convex hull."""
    pts = []
    for x in (lo[0], hi[0]):
        for y in (lo[1], hi[1]):
            for z in (lo[2], hi[2]):
                cx, cy, cz = (chip * rng.uniform(0.4, 1.0) for _ in range(3))
                sx = 1 if x == lo[0] else -1
                sy = 1 if y == lo[1] else -1
                sz = 1 if z == lo[2] else -1
                pts += [(x + sx * cx, y, z), (x, y + sy * cy, z), (x, y, z + sz * cz)]
    pts = [(x + rng.uniform(-chip, chip) * 0.3, y + rng.uniform(-chip, chip) * 0.3, z) for x, y, z in pts]
    b.hull(pts, "Rock")


def scree(b, rng, radius, n, size, mat="Rock"):
    """Small chipped stones scattered round a rock's base."""
    for _ in range(n):
        a = rng.uniform(0, 6.3)
        r = radius * rng.uniform(1.0, 1.35)
        s = size * rng.uniform(0.6, 1.2)
        boulder(b, rng, (r * math.cos(a), r * math.sin(a), s * 0.45), s, (1.3, 1.0, 0.7), 1, 2, mat)


def build_rock(name, size, scale, pieces, mossy, seed, subdiv=3, mat="Rock"):
    rng = random.Random(seed)
    root = c.empty(name, size=0.5)
    b = c.MeshBuilder()
    boulder(b, rng, (0, 0, size * scale[2] * 0.7), size, scale, subdiv, 11, mat)
    for i in range(pieces - 1):
        a = 2 * math.pi * i / max(1, pieces - 1) + rng.uniform(-0.5, 0.5)
        s = size * rng.uniform(0.45, 0.65)
        boulder(b, rng, (size * scale[0] * 0.9 * math.cos(a), size * scale[1] * 0.9 * math.sin(a),
                         s * 0.6), s, (1, 1, 0.85), max(1, subdiv - 1), 7, mat)
    if size > 0.3:
        scree(b, rng, size * scale[0] * 1.1, 4, size * 0.12, mat)
    flat(b)
    light_tops(b, mat, mat + "Light", 0.55)
    if mossy:
        light_tops(b, mat + "Light", "Moss", mossy)
    b.to_object("Body", root)
    e = size * 1.3
    c.convex_collider("Collider", [((-e * scale[0], -e * scale[1], 0),
                                    (e * scale[0], e * scale[1], size * scale[2] * 1.4))], root)
    return root


def build_boulder_stack(name, mat, seed):
    """Rounded boulders piled up: two big at the bottom, one on top."""
    rng = random.Random(seed)
    root = c.empty(name, size=0.5)
    b = c.MeshBuilder()
    boulder(b, rng, (-0.55, 0, 0.75), 1.0, (1.2, 1.0, 0.85), 3, 9, mat)
    boulder(b, rng, (0.75, 0.2, 0.55), 0.75, (1.1, 1.0, 0.8), 3, 8, mat)
    boulder(b, rng, (-0.2, 0.1, 1.75), 0.6, (1.1, 1.0, 0.85), 3, 7, mat)
    boulder(b, rng, (0.6, -0.8, 0.25), 0.3, (1.1, 1.0, 0.8), 2, 5, mat)
    scree(b, rng, 1.4, 6, 0.14, mat)
    flat(b)
    light_tops(b, mat, mat + "Light", 0.55)
    b.to_object("Body", root)
    c.convex_collider("Collider", [((-1.8, -1.0, 0), (1.6, 1.0, 1.5)), ((-0.8, -0.5, 1.5), (0.4, 0.6, 2.3))], root)
    return root


def build_rock_slab(name, seed):
    """Grey angular slabs, one leaning on a bigger block."""
    rng = random.Random(seed)
    root = c.empty(name, size=0.5)
    b = c.MeshBuilder()
    slab(b, rng, (-1.3, -0.8, -0.1), (0.6, 0.8, 1.3), 0.18)
    slab(b, rng, (0.4, -0.6, -0.1), (1.6, 0.5, 0.8), 0.14)
    slab(b, rng, (-0.9, -0.5, 1.25), (0.2, 0.45, 1.75), 0.1)
    slab(b, rng, (-1.9, 0.2, -0.1), (-1.2, 0.8, 0.45), 0.08)
    slab(b, rng, (0.7, -0.5, 0.75), (1.3, 0.3, 1.05), 0.06)
    slab(b, rng, (-0.6, -1.3, -0.1), (0.1, -0.85, 0.35), 0.07)
    scree(b, rng, 1.6, 6, 0.13)
    flat(b)
    light_tops(b, "Rock", "RockLight", 0.6)
    light_tops(b, "RockLight", "Moss", 0.97)
    b.to_object("Body", root)
    c.convex_collider("Collider", [((-1.9, -0.8, 0), (1.6, 0.8, 1.3)), ((-0.9, -0.5, 1.3), (0.2, 0.45, 1.75))], root)
    return root


def build_pebbles(name, seed):
    rng = random.Random(seed)
    root = c.empty(name, size=0.3)
    b = c.MeshBuilder()
    for i in range(10):
        a = rng.uniform(0, 6.3)
        r = rng.uniform(0.1, 0.7)
        s = rng.uniform(0.05, 0.16)
        boulder(b, rng, (r * math.cos(a), r * math.sin(a), s * 0.5), s, (1.3, 1.0, 0.7), 2 if s > 0.1 else 1, 3)
    flat(b)
    light_tops(b, "Rock", "RockLight", 0.55)
    b.to_object("Body", root)
    return root


# --------------------------------------------------------------------------
# wood and ground cover

def ridge_bark(b, mat, axis, center, radius, ribs, depth=0.07):
    """Ridged bark: push the verts of `mat` faces in and out around the axis
    ("Y" or "Z") so the bark has raised ribs between the facets."""
    idx = b._mat_index(mat)
    cx, cz = center
    verts = {v for f in b.bm.faces if f.material_index == idx for v in f.verts}
    for v in verts:
        if axis == "Y":
            dx, dz = v.co.x - cx, v.co.z - cz
        else:
            dx, dz = v.co.x - cx, v.co.y - cz
        r = math.hypot(dx, dz)
        if r < radius * 0.7:
            continue
        a = math.atan2(dz, dx)
        k = 1 + depth * (1 if round(a / (2 * math.pi / ribs)) % 2 else -1)
        if axis == "Y":
            v.co.x, v.co.z = cx + dx * k, cz + dz * k
        else:
            v.co.x, v.co.y = cx + dx * k, cz + dz * k


def mushroom(b, rng, p, h, r):
    """Red cap with white spots on a white stem, base at p."""
    x, y, z = p
    b.lathe((x, y, z - 0.02), "Z", [(r * 0.32, 0, "MushroomStem"), (r * 0.24, h, "MushroomStem")], 6)
    b.lathe((x, y, z + h - 0.02), "Z", [(r * 0.3, 0.0, "MushroomStem"), (r, 0.02, "MushroomCap"),
                                        (r * 0.8, r * 0.45, "MushroomCap"), (r * 0.45, r * 0.7, "MushroomCap"),
                                        (0.0, r * 0.78, "MushroomCap")], 8, cap_start="MushroomStem")
    for k in range(4):                               # white spots
        a = rng.uniform(0, 6.3)
        q = V((x + math.cos(a) * r * 0.58, y + math.sin(a) * r * 0.58, z + h - 0.02 + r * 0.48))
        verts = icosphere(b, q, r * 0.13, 1)
        b._tag({f for v in verts for f in v.link_faces}, "MushroomStem")


def moss_lump(b, rng, p, size):
    verts = icosphere(b, p, size, 1, (1.3, 1.3, 0.45))
    jitter(verts, rng, size * 0.1)
    b._tag({f for v in verts for f in v.link_faces}, "Moss")


def build_log(name, length, radius, hollow, seed):
    """Fallen log along Y with ridged bark, moss and mushrooms. Hollow: open
    bore with a dark inside; otherwise a cut end with rings at the back and
    a splintered break at the front."""
    rng = random.Random(seed)
    root = c.empty(name, size=0.5)
    b = c.MeshBuilder()
    h, zc = length / 2, radius * 0.9
    bark = [(radius * rng.uniform(0.94, 1.05), -h + length * k / 8, "OakBark") for k in range(9)]
    if hollow:
        bore = radius * 0.62
        prof = ([(bore, -h, "WoodCut")] + bark[:-1] + [(bark[-1][0], h, "WoodCut"),
                (bore, h, "WoodRing"), (bore, -h, "WoodRing")])
        b.lathe((0, 0, zc), "Y", prof, 12)
        bmesh.ops.remove_doubles(b.bm, verts=b.bm.verts, dist=1e-4)
    else:
        prof = ([(radius * 0.35, -h, "WoodCut"), (radius * 0.6, -h, "WoodRing"),
                 (radius * 0.85, -h, "WoodCut")] + bark[:-1]
                + [(bark[-1][0], h, "WoodCut"), (radius * 0.5, h + 0.14, "WoodCut")])
        b.lathe((0, 0, zc), "Y", prof, 12, cap_start="WoodCut", cap_end="WoodCut")
        for i in range(7):                           # splinters on the break
            a = 2 * math.pi * i / 7 + rng.uniform(-0.2, 0.2)
            p = V((math.cos(a) * radius * 0.72, h + 0.02, zc + math.sin(a) * radius * 0.72))
            b.tube(p, p + V((rng.uniform(-0.04, 0.04), rng.uniform(0.15, 0.45), rng.uniform(-0.04, 0.04))),
                   radius * 0.16, "WoodCut", segments=4, radius1=0.004)
    ridge_bark(b, "OakBark", "Y", (0, zc), radius, 12)
    for t in (-0.25, 0.2):                           # snapped branch stubs
        a = rng.uniform(0.4, 2.7)
        p = V((math.cos(a) * radius * 0.9, t * length, zc + math.sin(a) * radius * 0.9))
        b.tube(p, p + V((math.cos(a), rng.uniform(-0.3, 0.3), math.sin(a))) * rng.uniform(0.25, 0.45),
               radius * 0.24, "OakBark", segments=6, radius1=radius * 0.15)
    fuse(b, radius * 0.05, 900)
    for t in (-0.32, -0.05, 0.12, 0.35):             # moss cushions on top
        moss_lump(b, rng, (rng.uniform(-0.1, 0.1) * radius, t * length, zc + radius * 0.92),
                  radius * rng.uniform(0.35, 0.55))
    for k in range(3):                               # mushrooms on the side
        p = (radius * 0.92, rng.uniform(-0.3, 0.1) * length + k * 0.18, zc - radius * 0.3)
        mushroom(b, rng, p, rng.uniform(0.06, 0.1), rng.uniform(0.05, 0.08))
    flat(b)
    oak, mss = b._mat_index("OakBark"), b._mat_index("Moss")
    for f in b.bm.faces:
        f.normal_update()
        if (f.material_index == oak and f.normal.z > 0.75
                and math.sin(f.calc_center_median().y * 2.1 + 1) > 0.2):
            f.material_index = mss
    b.to_object("Body", root)
    c.convex_collider("Collider", [((-radius, -h, 0), (radius, h, zc + radius))], root)
    return root


def build_stump(name, seed):
    rng = random.Random(seed)
    root = c.empty(name, size=0.5)
    b = c.MeshBuilder()
    r = 0.4
    b.lathe((0, 0, 0), "Z", [(r * 1.35, -0.2, "OakBark"), (r * 1.1, 0.15, "OakBark"),
                             (r * 1.02, 0.45, "OakBark"), (r, 0.55, "WoodCut"),
                             (r * 0.85, 0.58, "WoodRing"), (r * 0.65, 0.58, "WoodCut"),
                             (r * 0.45, 0.58, "WoodRing"), (r * 0.3, 0.58, "WoodCut")], 12,
            cap_start="OakBark", cap_end="WoodCut")
    ridge_bark(b, "OakBark", "Z", (0, 0), r, 12)
    for i in range(5):                               # broken bark teeth on the rim
        a = 2 * math.pi * i / 5 + rng.uniform(-0.3, 0.3)
        p = V((math.cos(a) * r * 0.98, math.sin(a) * r * 0.98, 0.5))
        b.tube(p, p + V((0, 0, rng.uniform(0.06, 0.13))), 0.09, "OakBark", segments=4, radius1=0.03)
    roots(b, rng, r * 0.8, 7, "OakBark")
    fuse(b, 0.02, 900)
    moss_lump(b, rng, (-r * 0.9, -r * 0.5, 0.12), 0.22)
    for k in range(3):
        a = 0.8 + k * 0.35
        mushroom(b, rng, (math.cos(a) * r * 1.25, math.sin(a) * r * 1.25, 0.0),
                 rng.uniform(0.07, 0.12), rng.uniform(0.05, 0.08))
    flat(b)
    b.to_object("Body", root)
    c.convex_collider("Collider", [((-r, -r, 0), (r, r, 0.58))], root)
    return root


def blade(b, base, d, length, width, mat, bend=0.0):
    """A thin three-sided grass blade from base along d, bending over by
    `bend` (m) at the tip: a base ring, a narrower mid ring and the tip."""
    side = perp(d)
    other = d.cross(side).normalized()

    def ring(p, w):
        return [b.bm.verts.new(q) for q in (p + side * w, p - side * w * 0.5 + other * w * 0.8,
                                            p - side * w * 0.5 - other * w * 0.8)]
    sag = (other if bend > 0 else -other) * abs(bend)
    r0 = ring(base, width)
    r1 = ring(base + d * length * 0.55 + sag * 0.3, width * 0.6)
    tip = b.bm.verts.new(base + d * length + sag)
    faces = [b.bm.faces.new((r0[i], r0[(i + 1) % 3], r1[(i + 1) % 3], r1[i])) for i in range(3)]
    faces += [b.bm.faces.new((r1[i], r1[(i + 1) % 3], tip)) for i in range(3)]
    b._tag(faces, mat)


def perp(d):
    p = d.cross(UP)
    return (p if p.length > 1e-4 else d.cross(V((1, 0, 0)))).normalized()


def build_grass(name, seed):
    rng = random.Random(seed)
    root = c.empty(name, size=0.3)
    b = c.MeshBuilder()
    for i in range(26):
        a = rng.uniform(0, 6.3)
        lean = rng.uniform(0.1, 0.5)
        d = V((math.cos(a) * lean, math.sin(a) * lean, 1)).normalized()
        base = V((math.cos(a) * rng.uniform(0, 0.16), math.sin(a) * rng.uniform(0, 0.16), -0.02))
        blade(b, base, d, rng.uniform(0.2, 0.55), 0.022,
              "GrassBladeLight" if i % 3 == 0 else "GrassBlade", rng.uniform(-0.12, 0.12))
    flat(b)
    b.to_object("Body", root)
    return root


def build_mushrooms(name, seed):
    rng = random.Random(seed)
    root = c.empty(name, size=0.3)
    b = c.MeshBuilder()
    for x, y, h, r in ((0, 0, 0.22, 0.12), (0.14, 0.06, 0.14, 0.08), (-0.08, 0.12, 0.1, 0.06),
                       (0.05, -0.13, 0.08, 0.05), (-0.15, -0.04, 0.16, 0.09)):
        mushroom(b, rng, (x, y, 0), h, r)
    for k in range(4):                               # grass around them
        a = rng.uniform(0, 6.3)
        d = V((math.cos(a) * 0.3, math.sin(a) * 0.3, 1)).normalized()
        blade(b, V((math.cos(a) * 0.2, math.sin(a) * 0.2, -0.02)), d, 0.2, 0.015, "GrassBlade", 0.04)
    flat(b)
    b.to_object("Body", root)
    return root


def build_fern(name, seed):
    """Fronds arching out from the middle. Each frond is a folded strip
    whose edges zigzag, so it reads as paired leaflets; double-sided."""
    rng = random.Random(seed)
    root = c.empty(name, size=0.3)
    b = c.MeshBuilder()
    for i in range(10):
        a = 2 * math.pi * i / 10 + rng.uniform(-0.15, 0.15)
        out = V((math.cos(a), math.sin(a), 0))
        side = V((-math.sin(a), math.cos(a), 0))
        L = rng.uniform(0.6, 0.85)
        lift = rng.uniform(0.38, 0.5)
        n = 13
        rows = []
        for k in range(n):
            t = k / (n - 1)
            p = out * L * t + UP * (lift * math.sin(math.pi * t * 0.85) - 0.04)
            w = 0.15 * math.sin(math.pi * min(1, (k + 0.5) / (n - 0.5)))
            w *= 1.0 if k % 2 else 0.55               # leaflet tips and notches
            fwd = out * (0.03 if k % 2 else 0)
            rows.append((p + side * w - UP * w * 0.35 + fwd, p + UP * 0.02, p - side * w - UP * w * 0.35 + fwd))
        faces = []
        for (l0, m0, r0), (l1, m1, r1) in zip(rows, rows[1:]):
            for quad in ((l0, m0, m1, l1), (m0, r0, r1, m1)):
                # both sides, each with its own verts so normals face out
                faces.append(b.bm.faces.new([b.bm.verts.new(q) for q in quad]))
                faces.append(b.bm.faces.new([b.bm.verts.new(q) for q in reversed(quad)]))
        b._tag(faces, "GrassBlade" if i % 2 else "GrassBladeLight")
    flat(b)
    b.to_object("Body", root, recalc=False)
    return root


# --------------------------------------------------------------------------
# roadside furniture

POLE_H = 10.0
ARM_Z = 9.3


def insulator(b, x, y, z, seg=12):
    """Porcelain pin insulator with three skirts on a steel pin."""
    b.cylinder((x, y, z + 0.05), 0.014, 0.1, "Z", "Galvanized", segments=8)
    b.lathe((x, y, z + 0.08), "Z", [(0.028, 0.0, "Insulator"), (0.075, 0.015, "Insulator"),
                                    (0.045, 0.045, "Insulator"), (0.065, 0.06, "Insulator"),
                                    (0.04, 0.09, "Insulator"), (0.055, 0.105, "Insulator"),
                                    (0.035, 0.13, "Insulator"), (0.03, 0.16, "Insulator"),
                                    (0.0, 0.17, "Insulator")], seg, cap_start="Insulator")


def bolt(b, p, axis, r=0.012, length=0.03):
    b.cylinder(p, r, length, axis, "Galvanized", segments=8)


def build_utility_pole(name):
    root = c.empty(name, size=1.0)
    b = c.MeshBuilder()
    b.lathe((0, 0, 0), "Z", [(0.17, -0.4, "PoleWood"), (0.155, 0.3, "PoleWood"),
                             (0.125, POLE_H - 0.15, "PoleWood"), (0.1, POLE_H, "PoleWood"),
                             (0.0, POLE_H + 0.06, "PoleWood")], 16)
    # crossarm with through-bolt, steel braces and insulators
    b.box((-1.2, -0.05, ARM_Z - 0.06), (1.2, 0.05, ARM_Z + 0.06), "PoleWood", bevel=0.012)
    bolt(b, (0, -0.07, ARM_Z), "Y", 0.02, 0.02)
    bolt(b, (0, 0.13, ARM_Z), "Y", 0.02, 0.02)
    for s in (1, -1):
        mid = V((0.43 * s, 0.065, ARM_Z - 0.38))
        d = V((0.62 * s, 0, 0.64))
        rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        b.block(c.Matrix.Translation(mid) @ rot, (0.045, 0.008, d.length), "Galvanized")
        bolt(b, (0.74 * s, 0.075, ARM_Z - 0.06), "Y")
    bolt(b, (0, 0.13, ARM_Z - 0.7), "Y", 0.016)
    wires = []
    for x in (-1.05, 0.45, 1.05):
        insulator(b, x, 0, ARM_Z + 0.06)
        wires.append((x, 0, ARM_Z + 0.26))
    insulator(b, 0, 0, POLE_H + 0.02)                    # pole-top pin
    # transformer can on a hanger bracket
    tz = 7.4
    b.box((-0.06, -0.23, tz + 0.35), (0.06, -0.12, tz + 0.95), "Galvanized", bevel=0.005)
    for z in (tz + 0.45, tz + 0.85):
        bolt(b, (0, -0.24, z), "Y", 0.016)
    b.lathe((0, -0.5, tz), "Z", [(0.27, 0.0, "Steel"), (0.29, 0.03, "Steel"), (0.29, 0.86, "Steel"),
                                 (0.31, 0.88, "Steel"), (0.31, 0.91, "Steel"), (0.24, 0.98, "Steel"),
                                 (0.0, 1.0, "Steel")], 16, cap_start="Steel")
    for i in range(7):                                    # cooling fins round the front
        a = math.radians(-160 + i * 23)
        p = V((math.cos(a) * 0.31, -0.5 + math.sin(a) * 0.31, tz + 0.45))
        rot = V((math.cos(a), math.sin(a), 0)).to_track_quat("X", "Z").to_matrix().to_4x4()
        b.block(c.Matrix.Translation(p) @ rot, (0.05, 0.012, 0.7), "Steel")
    for k in (-1, 1):                                     # bushings, leads up to the arm
        insulator(b, 0.13 * k, -0.5, tz + 0.98, 8)
        p0 = V((0.13 * k, -0.5, tz + 1.15))
        p1 = V((1.05 * k, 0, ARM_Z + 0.24))
        mid = (p0 + p1) / 2 - UP * 0.25
        b.tube(p0, mid, 0.008, "Metal", segments=5)
        b.tube(mid, p1, 0.008, "Metal", segments=5)
    # climbing steps, ground wire with staples, pole tag
    for i in range(8):
        z = 2.4 + i * 0.42
        s = 1 if i % 2 else -1
        p0 = V((s * 0.12, 0, z))
        b.tube(p0, p0 + V((s * 0.2, 0, 0)), 0.011, "Galvanized", segments=6)
        b.tube(p0 + V((s * 0.2, 0, 0)), p0 + V((s * 0.22, 0, 0.05)), 0.011, "Galvanized", segments=6)
    b.cylinder((0, 0.158, 3.7), 0.006, 7.4, "Z", "Metal", segments=5)
    for z in range(7):
        b.box((-0.02, 0.15, z + 0.5), (0.02, 0.166, z + 0.52), "Galvanized")
    b.box((-0.05, -0.17, 1.6), (0.05, -0.158, 1.72), "Galvanized", bevel=0.003)
    b.to_object("Body", root)
    for (x, y, z), n in zip(wires, ("Wire_L", "Wire_C", "Wire_R")):
        c.empty(n, (x, y, z), root, size=0.1)
    c.convex_collider("Collider", [((-0.16, -0.16, 0), (0.16, 0.16, POLE_H))], root)
    return root


def build_reflector_post(name):
    root = c.empty(name, size=0.5)
    b = c.MeshBuilder()
    # rounded-triangle section with a flat face towards traffic (+Y)
    sec = []
    for cx, cy, a0 in ((-0.045, 0.02, 90), (0.045, 0.02, -30), (0.0, -0.05, 210)):
        for k in range(4):
            a = math.radians(a0 + k * 40)
            sec.append((cx + 0.015 * math.cos(a), cy + 0.015 * math.sin(a)))
    sec.sort(key=lambda p: math.atan2(p[1] + 0.005, p[0]))

    def ring(z, top_slope=0.0):
        return [b.bm.verts.new((x, y, z - top_slope * y)) for x, y in sec]

    def wall(lo, hi, mat):
        n = len(sec)
        b._tag([b.bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
                for i in range(n)], mat)
    r0, r1, r2, top = ring(-0.4), ring(0.72), ring(0.95), ring(1.0, 0.4)
    wall(r0, r1, "PostWhite")
    wall(r1, r2, "SignBlack")                             # black band
    wall(r2, top, "PostWhite")
    b._tag([b.bm.faces.new(top), b.bm.faces.new(list(reversed(r0)))], "PostWhite")
    # reflector lens in a frame on the traffic face, a red one on the back
    b.box((-0.032, 0.033, 0.78), (0.032, 0.040, 0.91), "SignBlack", bevel=0.003)
    b.box((-0.026, 0.040, 0.79), (0.026, 0.043, 0.90), "Reflector")
    b.box((-0.012, -0.069, 0.80), (0.012, -0.062, 0.88), "Taillight")
    b.box((-0.09, -0.005, -0.4), (0.09, 0.005, -0.25), "PostWhite")   # ground anchor
    b.to_object("Body", root)
    c.convex_collider("Collider", [((-0.06, -0.07, 0), (0.06, 0.045, 1.0))], root)
    return root


def build_guardrail(name):
    root = c.empty(name, size=0.5)
    b = c.MeshBuilder()
    # W-beam section (y = towards traffic, z = up), two smooth waves:
    # peaks at z 0.628 / 0.783, valleys at 0.55 / 0.705 / 0.86
    front = []
    for i in range(17):
        z = 0.55 + 0.31 * i / 16
        w = 0.5 - 0.5 * math.cos(2 * math.pi * 2 * (i / 16))
        front.append((0.012 + 0.07 * w, z))
    front = [(0.0, 0.548)] + front + [(0.0, 0.862)]
    back = [(y - 0.005, z) for y, z in reversed(front)]
    b.prism(front + back, 0.0, 4.0, "Galvanized", smooth=range(1, 17))
    bmesh.ops.rotate(b.bm, verts=b.bm.verts, cent=(0, 0, 0),
                     matrix=c.Matrix.Rotation(math.radians(-90), 3, "Z"))
    for y in (-0.6, -2.6):
        # C-channel post: web and two flanges
        b.box((-0.40, y - 0.075, -0.7), (-0.392, y + 0.075, 0.8), "Galvanized")
        for s in (-1, 1):
            b.box((-0.40, y + s * 0.075 - 0.004, -0.7), (-0.33, y + s * 0.075 + 0.004, 0.8), "Galvanized")
        # timber blockout, post bolt through the middle valley
        b.box((-0.33, y - 0.075, 0.55), (-0.004, y + 0.075, 0.86), "PoleWood", bevel=0.01)
        bolt(b, (0.02, y, 0.705), "X", 0.016, 0.02)
        bolt(b, (-0.41, y, 0.705), "X", 0.02, 0.02)
    for k in range(4):                                     # splice bolts at the start
        for z in (0.628, 0.783):
            bolt(b, (0.09, -0.05 - 0.1 * k, z), "X", 0.012, 0.016)
    b.to_object("Body", root)
    c.empty("End", (0, -4.0, 0), root, size=0.3)
    c.convex_collider("Collider", [((-0.4, -4.0, 0.0), (0.09, 0.0, 0.86))], root)
    return root


def build_sign_curve(name):
    root = c.empty(name, size=0.5)
    b = c.MeshBuilder()
    zc, half = 2.1, 0.45

    def diamond(h, y0, y1, mat, rad=0.05):
        pts = []
        for ax, az in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            cx, cz = ax * (h - rad * 1.41), az * (h - rad * 1.41)
            base = math.atan2(az, ax)
            for k in range(5):
                a = base - math.radians(45) + math.radians(90) * k / 4
                for y in (y0, y1):
                    pts.append((cx + rad * math.cos(a), y, zc + cz + rad * math.sin(a)))
        b.hull(pts, mat)
    # square post with knock-out holes, and two clamp bars with U-bolts
    b.box((-0.032, -0.1, -0.6), (0.032, -0.036, zc + 0.4), "Galvanized", bevel=0.004)
    for i in range(14):
        z = 0.3 + i * 0.12
        if abs(z - zc) > half:
            b.box((-0.007, -0.0365, z), (0.007, -0.035, z + 0.014), "SignBlack")
    for dz in (-0.22, 0.22):
        b.box((-0.09, -0.035, zc + dz - 0.025), (0.09, -0.022, zc + dz + 0.025), "Galvanized", bevel=0.003)
        for s in (-1, 1):
            b.tube((s * 0.045, -0.1, zc + dz), (s * 0.045, -0.02, zc + dz), 0.006, "Galvanized", segments=6)
        bolt(b, (0, 0.012, zc + dz), "Y", 0.012, 0.008)
    diamond(half, -0.022, 0.0, "Galvanized")
    diamond(half - 0.004, 0.0, 0.004, "SignBlack")
    diamond(half - 0.032, 0.004, 0.007, "SignYellow", rad=0.035)
    # curve-left arrow: smooth stroke and head, 3 mm proud
    y0, y1 = 0.007, 0.010
    ctrl = [(0.05, -0.3), (0.05, -0.05), (0.03, 0.08), (-0.08, 0.14)]

    def bez(t):
        mt = 1 - t
        w = (mt ** 3, 3 * mt * mt * t, 3 * mt * t * t, t ** 3)
        return (sum(k * p[0] for k, p in zip(w, ctrl)), sum(k * p[1] for k, p in zip(w, ctrl)))
    stroke = [bez(i / 10) for i in range(11)]
    for (x0, z0), (x1, z1) in zip(stroke, stroke[1:]):
        dx, dz = x1 - x0, z1 - z0
        ln = math.hypot(dx, dz)
        nx, nz = -dz / ln * 0.038, dx / ln * 0.038
        b.hull([(x + sx * nx, y, zc + z + sx * nz) for x, z in ((x0, z0), (x1, z1))
                for sx in (-1, 1) for y in (y0, y1)], "SignBlack")
    hx, hz = stroke[-1]
    head = [(hx - 0.07, hz + 0.01), (hx + 0.04, hz + 0.1), (hx + 0.04, hz - 0.08)]
    b.hull([(x, y, zc + z) for x, z in head for y in (y0, y1)], "SignBlack")
    b.to_object("Body", root)
    c.convex_collider("Collider", [((-0.04, -0.1, 0), (0.04, -0.03, zc - half)),
                                   ((-half, -0.03, zc - half), (half, 0.012, zc + half))], root)
    return root


PROPS = [
    ("Prop_Spruce_A", lambda n: build_conifer(n, 13.0, 3.4, 6, 6, 1)),
    ("Prop_Spruce_B", lambda n: build_conifer(n, 8.0, 2.4, 7, 8, 2)),
    ("Prop_Pine_Tall", lambda n: build_conifer(n, 15.0, 2.6, 11, 8, 4, slim=0.75)),
    ("Prop_Oak_Large", lambda n: build_broadleaf(n, 11.0, 4.2, 11)),
    ("Prop_Oak_Medium", lambda n: build_broadleaf(n, 7.5, 3.0, 15)),
    ("Prop_Tree_Column", lambda n: build_column_tree(n, 10.0, 3.2, 16)),
    ("Prop_Sapling", lambda n: build_sapling(n, 17)),
    ("Prop_DeadTree", lambda n: build_dead_tree(n, 3)),
    ("Prop_Bush_A", lambda n: build_bush(n, 1.7, 8, 21)),
    ("Prop_Bush_B", lambda n: build_bush(n, 1.0, 6, 22)),
    ("Prop_Boulder_Large", lambda n: build_boulder_stack(n, "Rock", 31)),
    ("Prop_Boulder_Sandstone", lambda n: build_boulder_stack(n, "Sandstone", 35)),
    ("Prop_Rock_Slab", lambda n: build_rock_slab(n, 36)),
    ("Prop_Boulder_Mossy", lambda n: build_rock(n, 0.9, (1.2, 1.0, 0.75), 1, 0.6, 32)),
    ("Prop_Rock_A", lambda n: build_rock(n, 0.5, (1.2, 1.0, 0.8), 3, 0, 33)),
    ("Prop_Rock_Small", lambda n: build_rock(n, 0.22, (1.2, 1.0, 0.8), 1, 0.75, 34, 2)),
    ("Prop_Pebbles", lambda n: build_pebbles(n, 37)),
    ("Prop_Log_Hollow", lambda n: build_log(n, 4.5, 0.38, True, 41)),
    ("Prop_Log_Broken", lambda n: build_log(n, 3.8, 0.3, False, 42)),
    ("Prop_Stump", lambda n: build_stump(n, 43)),
    ("Prop_GrassTuft", lambda n: build_grass(n, 51)),
    ("Prop_Mushrooms", lambda n: build_mushrooms(n, 52)),
    ("Prop_Fern", lambda n: build_fern(n, 53)),
    ("Prop_UtilityPole", build_utility_pole),
    ("Prop_ReflectorPost", build_reflector_post),
    ("Prop_Guardrail4", build_guardrail),
    ("Prop_SignCurve", build_sign_curve),
]
BIG = {"Prop_Spruce_A", "Prop_Spruce_B", "Prop_Pine_Tall", "Prop_Oak_Large", "Prop_Oak_Medium",
       "Prop_Tree_Column", "Prop_DeadTree", "Prop_UtilityPole"}


# --------------------------------------------------------------------------
# previews

def import_fbx(name):
    """Import a built FBX (preview only); returns its root, colliders hidden."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(c.MODELS_DIR, name + ".fbx"),
                             axis_forward="-Z", axis_up="Y", bake_space_transform=True)
    new = set(bpy.data.objects) - before
    for ob in new:
        ob.hide_render = ob.name.startswith("Collider")
    return next(o for o in new if o.parent is None)


FOREST_LAYOUT = [("Prop_Spruce_A", -17, 4), ("Prop_Pine_Tall", -12, 5), ("Prop_Spruce_B", -8, 3),
                 ("Prop_Oak_Large", -2, 5), ("Prop_Tree_Column", 5, 4), ("Prop_Oak_Medium", 10, 4),
                 ("Prop_DeadTree", 15.5, 4), ("Prop_Boulder_Large", -13, -3),
                 ("Prop_Boulder_Sandstone", -8, -3.5), ("Prop_Rock_Slab", -3, -3),
                 ("Prop_Sapling", 1, -3), ("Prop_Bush_A", 3.5, -3), ("Prop_Bush_B", 5.8, -3.5),
                 ("Prop_Log_Hollow", 9, -4), ("Prop_Stump", 13, -3.5),
                 ("Prop_Boulder_Mossy", -6, -9), ("Prop_Rock_A", -3.5, -9.5),
                 ("Prop_Rock_Small", -1.8, -10), ("Prop_Pebbles", -0.5, -10.5),
                 ("Prop_GrassTuft", 1, -10.5), ("Prop_Mushrooms", 2.2, -10.5),
                 ("Prop_Fern", 3.6, -10.2), ("Prop_Log_Broken", 7, -10)]
GROUND_LAYOUT = [("Prop_Stump", -1.6, 0.4), ("Prop_Rock_Small", -0.6, -0.6), ("Prop_Pebbles", 0.4, 0.6),
                 ("Prop_GrassTuft", 0.2, -0.7), ("Prop_Mushrooms", 1.0, -0.3), ("Prop_Fern", 1.9, 0.4),
                 ("Prop_GrassTuft", -1.0, -1.2), ("Prop_Sapling", 3.0, 1.2)]
ROADSIDE_LAYOUT = [("Prop_UtilityPole", -3, -8), ("Prop_ReflectorPost", 1.2, 0),
                   ("Prop_Guardrail4", 3.2, 2.5), ("Prop_Guardrail4", 3.2, -1.5),
                   ("Prop_SignCurve", -0.8, -1.5)]


def roadside_scene():
    """A stretch of asphalt road dressed with the props (preview only)."""
    assert os.path.isdir(os.path.join(c.REPO_DIR, "Assets", "Art", "Textures", "Roads")), \
        "build the roads first (build_roads.py)"
    for i in range(5):
        import_fbx("Road_Asphalt_Straight20").location = (0, -20 * i, 0)
    for i in range(16):                                    # guardrail on the right
        import_fbx("Prop_Guardrail4").location = (-5.9, -6 - 4 * i, -0.06)
    for y in range(0, -90, 25):                            # reflector posts, left
        import_fbx("Prop_ReflectorPost").location = (6.0, y - 3, -0.1)
    import_fbx("Prop_SignCurve").location = (6.3, -34, -0.15)
    for y in (-12, -50, -88):
        import_fbx("Prop_UtilityPole").location = (8.2, y, -0.3)
    rng = random.Random(5)
    kinds = (["Prop_Spruce_A"] * 3 + ["Prop_Spruce_B"] * 3 + ["Prop_Pine_Tall"] * 2 + [
        "Prop_Oak_Large", "Prop_Oak_Medium", "Prop_Tree_Column", "Prop_DeadTree", "Prop_Bush_A",
        "Prop_Bush_B", "Prop_Boulder_Mossy", "Prop_Rock_Slab", "Prop_Rock_A", "Prop_Log_Hollow",
        "Prop_Stump"])
    for _ in range(34):
        t = import_fbx(rng.choice(kinds))
        t.location = (rng.choice((-1, 1)) * rng.uniform(10, 26), rng.uniform(-95, 5), -0.3)
        t.rotation_euler.z = rng.uniform(0, 6.3)


def main():
    for name, build in PROPS:
        if c.only() and name not in c.only():
            continue
        c.reset_scene()
        root = build(name)
        if name in REBUILT:
            c.check_joints(root)
        tris = c.visible_tris(root)
        budget = BIG_BUDGET if name in BIG else TRI_BUDGET
        print(f"TRIS {name}={tris} budget={budget}")
        assert tris <= budget, f"{name} over budget: {tris} > {budget}"
        exp = c.expected(root)
        c.check_fbx(c.export_fbx(root, name + ".fbx"), exp)

    if c.only():
        return

    # Daylight sets: the forest, then the roadside furniture from the traffic side.
    for layout, out, lens, cam_at, look in (
            (FOREST_LAYOUT, "props_forest.png", 26, (-1, -40, 9), (-1, -2, 3.5)),
            (GROUND_LAYOUT, "props_ground.png", 35, (0.6, -5.5, 1.6), (0.6, 0, 0.3)),
            (ROADSIDE_LAYOUT, "props_roadside.png", 24, (5.5, 8, 2.4), (-0.5, -2, 3.2))):
        c.reset_scene()
        for name, x, y in layout:
            import_fbx(name).location = (x, y, 0)
        cam = c.preview_scene()
        c.studio_mode()
        cam.data.lens = lens
        cam.location = cam_at
        c.look_at(cam, look)
        c.render(out)

    # Night, from the truck's cab on a dressed road.
    c.reset_scene()
    roadside_scene()
    cab = import_fbx("Truck_Cab")
    cab.location = (-1.75, 4.0, 0)
    bpy.context.view_layer.update()
    cam = c.preview_scene(moon=0.3)
    ground = bpy.data.objects["PreviewGround"]
    ground.location = (0, -40, -0.32)
    ground.scale = (3, 3, 1)
    c.headlamps(cab)
    cam.data.lens = 24
    cam.location = (-1.6, -0.2, 3.0)    # just ahead of the cab, lamps behind
    c.look_at(cam, (-0.5, -40, 2.0))
    c.render("props_night.png")

    # .blend with every prop: the forest set, the roadside set 20 m behind
    c.reset_scene()
    pos = {n: (x, y) for n, x, y in FOREST_LAYOUT}
    pos.update({n: (x, y - 20) for n, x, y in ROADSIDE_LAYOUT})
    for name, build in PROPS:
        build(name).location = (*pos[name], 0)
    c.save_blend("props.blend")


main()
