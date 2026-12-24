"""Continuous skins: soft shapes that melt into each other with real fillets.

A Skin is a signed distance field (negative inside) made of simple shapes. add()
joins a shape with a fillet k metres wide, cut() carves one out the same way, so
an arm grows out of a shoulder instead of being pushed into it. mesh() turns the
field into one closed surface of about `target` triangles whose normals come from
the field itself, so it shades smooth however few triangles it has.
"""
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

NORMALS = "skin_normal"   # vertex layer read by common.set_normals


# ------------------------------------------------------------ shapes
# each one is (field, lo, hi): field takes an (n, 3) array and returns n distances

def ellipsoid(center, radii):
    c, r = np.array(center, float), np.array(radii, float)

    def field(p):
        q = p - c
        k0 = np.linalg.norm(q / r, axis=1)
        k1 = np.linalg.norm(q / (r * r), axis=1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
    return field, c - r, c + r


def curve(points, radii, steps=6):
    """The points and radii of a smooth curve through the given ones."""
    pts = np.array([(*p, r) for p, r in zip(points, radii)], float)
    ext = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    out = []
    for i in range(1, len(ext) - 2):
        a, b, c, d = ext[i - 1:i + 3]
        for t in np.arange(steps) / steps:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                              + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(pts[-1])
    return np.array(out)


def limb(points, radii, steps=6):
    """Round limb along a smooth curve, with its own radius at each point."""
    k = curve(points, radii, steps)

    def field(p):
        best = np.full(len(p), np.inf)
        for a, b in zip(k, k[1:]):
            ab = b[:3] - a[:3]
            t = np.clip((p - a[:3]) @ ab / max(ab @ ab, 1e-12), 0, 1)
            best = np.minimum(best, np.linalg.norm(p - a[:3] - t[:, None] * ab, axis=1) - (a[3] + (b[3] - a[3]) * t))
        return best
    r = k[:, 3:]
    return field, (k[:, :3] - r).min(0), (k[:, :3] + r).max(0)


def _polygon(poly):
    v = np.array(poly, float)

    def field(x, y):
        q = np.stack([x, y], 1)
        d, inside = np.full(len(q), np.inf), np.zeros(len(q), bool)
        for a, b in zip(v, np.roll(v, -1, 0)):
            e, w = b - a, q - a
            t = np.clip(w @ e / max(e @ e, 1e-12), 0, 1)
            d = np.minimum(d, ((w - t[:, None] * e) ** 2).sum(1))
            if a[1] != b[1]:
                cross = (a[1] > q[:, 1]) != (b[1] > q[:, 1])
                inside ^= cross & (q[:, 0] < (b[0] - a[0]) * (q[:, 1] - a[1]) / (b[1] - a[1]) + a[0])
        return np.where(inside, -1, 1) * np.sqrt(d)
    return field


def lathe(profile, center=(0, 0, 0), scale=(1, 1), round=0.0):
    """Solid of revolution about Z from [(radius, z), ...], listed bottom to top.
    scale squashes it in x and y; round softens its edges."""
    prof = [(0, profile[0][1])] + list(profile) + [(0, profile[-1][1])]
    prof = prof + [(-r, z) for r, z in reversed(profile)]
    poly, c = _polygon(prof), np.array(center, float)
    s = np.array(scale, float)

    def field(p):
        q = p - c
        return poly(np.hypot(q[:, 0] / s[0], q[:, 1] / s[1]), q[:, 2]) * s.min() - round
    r = max(q[0] for q in profile) + round
    zs = [q[1] for q in profile]
    return field, c + (-r * s[0], -r * s[1], min(zs) - round), c + (r * s[0], r * s[1], max(zs) + round)


def box(lo, hi, round=0.02, matrix=None):
    """Box with rounded edges; matrix places it (its corners are in local space)."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    c, h = (lo + hi) / 2, (hi - lo) / 2 - round
    m = np.array(matrix or Matrix.Identity(4))
    inv = np.linalg.inv(m)

    def field(p):
        q = np.abs(p @ inv[:3, :3].T + inv[:3, 3] - c) - h
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - round
    corners = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    corners = corners @ m[:3, :3].T + m[:3, 3]
    return field, corners.min(0), corners.max(0)


def plate(outline, axis, lo, hi, round=0.02):
    """Outline [(u, v), ...] pushed along an axis (0 x, 1 y, 2 z) from lo to hi."""
    poly = _polygon(outline)
    u, v = [i for i in range(3) if i != axis]
    mid, half = (lo + hi) / 2, (hi - lo) / 2

    def field(p):
        a, b = poly(p[:, u], p[:, v]) + round, np.abs(p[:, axis] - mid) - half + round
        return np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - round
    out = np.array(outline, float)
    a, b = np.empty(3), np.empty(3)
    a[u], a[v], a[axis] = *out.min(0), lo
    b[u], b[v], b[axis] = *out.max(0), hi
    return field, a, b


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


# ------------------------------------------------------------ the skin

class Skin:
    def __init__(self, mirror=False):
        """mirror: describe the left half (x > 0) only, the right one follows."""
        self.mirror = mirror
        self.ops, self.lo, self.hi = [], np.full(3, np.inf), np.full(3, -np.inf)

    def add(self, shape, k=0.0):
        field, lo, hi = shape
        self.lo, self.hi = np.minimum(self.lo, lo), np.maximum(self.hi, hi)
        self.ops.append((lambda d, p: smin(d, field(p), k)))
        return self

    def cut(self, shape, k=0.0):
        self.ops.append((lambda d, p: -smin(-d, shape[0](p), k)))
        return self

    def bend(self, fn):
        """fn(d, p) returns new distances: grooves, bands, anything else."""
        self.ops.append(fn)
        return self

    def __call__(self, p):
        if self.mirror:
            p = np.column_stack([np.abs(p[:, 0]), p[:, 1:]])
        d = np.full(len(p), 1e3)
        for op in self.ops:
            d = op(d, p)
        return d

    def slope(self, p, h=2e-3):
        return np.stack([self(p + e) - self(p - e) for e in np.eye(3) * h], 1) / (2 * h)

    def settle(self, p, steps=4):
        """Move points onto the surface; returns them and the normals there."""
        for _ in range(steps):
            g = self.slope(p)
            step = -(self(p) / np.maximum((g * g).sum(1), 0.05))[:, None] * g
            length = np.linalg.norm(step, axis=1, keepdims=True)
            p = p + step * np.minimum(1, 0.03 / np.maximum(length, 1e-9))
        g = self.slope(p)
        return p, g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)

    def _nets(self, voxel):
        """Surface nets: one vertex per grid cell the surface passes through."""
        if self.mirror:
            self.lo[0] = -self.hi[0]
        lo = self.lo - 2.5 * voxel
        n = np.ceil((self.hi + 2.5 * voxel - lo) / voxel).astype(int) + 1
        assert n.prod() < 6e6, f"grid too fine: {n}"
        axes = [lo[i] + voxel * np.arange(n[i]) for i in range(3)]
        d = np.empty(n)
        for i, x in enumerate(axes[0]):
            y, z = np.meshgrid(axes[1], axes[2], indexing="ij")
            d[i] = self(np.stack([np.full(y.size, x), y.ravel(), z.ravel()], 1)).reshape(n[1:])
        neg = d < 0
        total, count = np.zeros((*(n - 1), 3)), np.zeros(n - 1)
        grid = np.stack(np.meshgrid(*[np.arange(k - 1) for k in n], indexing="ij"), -1).astype(float)
        view = lambda a, o: a[o[0]:n[0] - 1 + o[0], o[1]:n[1] - 1 + o[1], o[2]:n[2] - 1 + o[2]]
        for ax in range(3):
            for u in (0, 1):
                for v in (0, 1):
                    o = [u, v]
                    o.insert(ax, 0)
                    q = list(o)
                    q[ax] = 1
                    a, b = view(d, o), view(d, q)
                    hit = (a < 0) != (b < 0)
                    at = grid + o
                    at[..., ax] += np.where(hit, a / np.where(hit, a - b, 1), 0)
                    total += at * hit[..., None]
                    count += hit
        used = count > 0
        index = np.full(count.shape, -1)
        index[used] = np.arange(used.sum())
        verts = lo + voxel * total[used] / count[used][:, None]
        faces = []
        for ax in range(3):
            u, v = [i for i in range(3) if i != ax]
            a = np.take(neg, range(n[ax] - 1), ax)
            hit = np.argwhere(a != np.take(neg, range(1, n[ax]), ax))
            hit = hit[(hit[:, u] > 0) & (hit[:, v] > 0) & (hit[:, u] < n[u] - 1) & (hit[:, v] < n[v] - 1)]
            ring = []
            for du, dv in ((1, 1), (0, 1), (0, 0), (1, 0)):
                k = hit.copy()
                k[:, u] -= du
                k[:, v] -= dv
                ring.append(index[tuple(k.T)])
            ring = np.stack(ring, 1)
            turn = neg[tuple(hit.T)] != (ax == 1)
            ring[~turn] = ring[~turn][:, ::-1]
            faces.append(ring)
        return verts, np.concatenate(faces)

    def mesh(self, b, mat, voxel, target, regions=()):
        """Add the surface to builder b. regions: [(field, material), ...] paints
        where a field (a shape or a function of points) is negative, last one wins."""
        verts, faces = self._nets(voxel)
        verts, _ = self.settle(verts)
        me = bpy.data.meshes.new("_skin")
        me.from_pydata(verts.tolist(), [], faces.tolist())
        ob = bpy.data.objects.new("_skin", me)
        bpy.context.scene.collection.objects.link(ob)
        mod = ob.modifiers.new("thin", "DECIMATE")
        mod.ratio = min(1.0, target / (2 * len(faces)))
        mod.use_collapse_triangulate = True
        thin = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)

        bm = bmesh.new()
        bm.from_mesh(thin)
        bpy.data.meshes.remove(thin)
        self._settle_bm(bm, 2)
        paint = {}
        for field, name in regions:
            self._border(bm, field[0] if isinstance(field, tuple) else field)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.faces.ensure_lookup_table()
        mids = np.array([f.calc_center_median() for f in bm.faces])
        paint = np.full(len(mids), b._mat_index(mat))
        for field, name in regions:
            paint[(field[0] if isinstance(field, tuple) else field)(mids) < 0] = b._mat_index(name)
        for f, i in zip(bm.faces, paint):
            f.material_index, f.smooth = int(i), True
        self._settle_bm(bm, 0)
        out = bpy.data.meshes.new("_skin")
        bm.to_mesh(out)
        bm.free()
        if NORMALS not in b.bm.verts.layers.float_vector:
            b.bm.verts.layers.float_vector.new(NORMALS)
        b.bm.from_mesh(out)
        bpy.data.meshes.remove(out)

    def _settle_bm(self, bm, steps):
        layer = bm.verts.layers.float_vector.get(NORMALS) or bm.verts.layers.float_vector.new(NORMALS)
        verts = list(bm.verts)
        p, n = self.settle(np.array([v.co for v in verts]), steps)
        for v, q, m in zip(verts, p, n):
            v.co, v[layer] = q, Vector(m)

    def _border(self, bm, field):
        """Run an edge loop along field = 0, so a colour ends in a clean line."""
        verts = list(bm.verts)
        at = dict(zip(verts, field(np.array([v.co for v in verts]))))
        line = set()                                     # vertices on the border
        for e in bm.edges:                               # close enough: pull the vertex over
            for v, w in (e.verts, reversed(e.verts)):
                if at[v] * at[w] < 0 and at[v] / (at[v] - at[w]) < 0.2:
                    v.co = v.co.lerp(w.co, at[v] / (at[v] - at[w]))
                    at[v] = 0.0
                    line.add(v)
        for e in list(bm.edges):
            v, w = e.verts
            if at[v] * at[w] < 0:
                _, new = bmesh.utils.edge_split(e, v, at[v] / (at[v] - at[w]))
                at[new] = 0.0
                line.add(new)
        for f in list(bm.faces):
            on = [v for v in f.verts if v in line]
            if len(f.verts) > 3 and len(on) >= 2:
                bmesh.ops.connect_verts(bm, verts=on)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
