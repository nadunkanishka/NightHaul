"""Seamless road surface textures, generated with numpy (no downloads).

make_all() writes, for each surface material:
  Assets/Art/Textures/Roads/<Material>_Albedo.png   colour (sRGB)
  Assets/Art/Textures/Roads/<Material>_Normal.png   tangent normal (OpenGL, +Y up,
                                                     as Unity expects)
Every texture wraps on both axes and covers 4 x 4 m.
  GravelRoad, DirtRoad, MudRoad: the whole road width (STRIP_W x STRIP_L), the
    materials above painted over each other with ragged edges; wraps along the road
  GravelMudRoad: 20 m of gravel turning into mud, for the blend tile
  These four keep smoothness in the albedo's alpha channel (wet mud, dry grass).
Same seed, same pixels: re-running the build does not change the files.
"""
import os

import bpy
import numpy as np

import common as c

N = 1024                          # texture size (px), 256 px per metre
TEX_DIR = os.path.join(c.REPO_DIR, "Assets", "Art", "Textures", "Roads")


# --------------------------------------------------------------------------
# tileable building blocks (all wrap at the edges)

def value_noise(rng, cells):
    """Smooth periodic noise in 0..1 with `cells` cells across."""
    g = rng.random((cells, cells))
    x = np.arange(N) * cells / N
    i0 = np.floor(x).astype(int)
    i1 = (i0 + 1) % cells
    t = x - i0
    t = t * t * (3 - 2 * t)
    rows = g[i0] * (1 - t)[:, None] + g[i1] * t[:, None]          # (N, cells)
    return rows[:, i0] * (1 - t)[None, :] + rows[:, i1] * t[None, :]


def fbm(rng, cells, octaves=5, gain=0.5):
    out, amp, total = np.zeros((N, N)), 1.0, 0.0
    for k in range(octaves):
        out += amp * value_noise(rng, cells * 2 ** k)
        total += amp
        amp *= gain
    return out / total


def blur(a, r=1):
    out = a.copy()
    for _ in range(r):
        out = (out + np.roll(out, 1, 0) + np.roll(out, -1, 0)
               + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 5
    return out


def speckle(rng, density, r=1):
    """Small random dots, softened, 0..1."""
    a = (rng.random((N, N)) < density).astype(float)
    a = blur(a, r)
    return np.clip(a / max(a.max(), 1e-6), 0, 1)


def voronoi(rng, cells):
    """Periodic jittered-grid cells (cells x cells of them): F1, F2 distances
    (px) and the nearest cell's id. Checks only the 3x3 neighbouring cells."""
    jit = rng.random((cells, cells, 2))
    u = (np.arange(N) + 0.5) * cells / N
    ci = np.floor(u).astype(int)
    f1 = np.full((N, N), 1e9)
    f2 = np.full((N, N), 1e9)
    ids = np.zeros((N, N), dtype=int)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            cy, cx = (ci + oy) % cells, (ci + ox) % cells
            py = (ci + oy)[:, None] + jit[cy[:, None], cx[None, :], 0]
            px = (ci + ox)[None, :] + jit[cy[:, None], cx[None, :], 1]
            d = np.hypot(py - u[:, None], px - u[None, :]) * N / cells
            closer = d < f1
            f2 = np.where(closer, f1, np.minimum(f2, d))
            ids = np.where(closer, cy[:, None] * cells + cx[None, :], ids)
            f1 = np.where(closer, d, f1)
    return f1, f2, ids


def stones(rng, cells, roundness=4.0):
    """Packed stones: height 0..1 (domed per cell), cell ids, gap mask."""
    f1, f2, ids = voronoi(rng, cells)
    edge = f2 - f1                      # 0 on the boundary between stones
    h = np.clip(edge / roundness, 0, 1) ** 0.6
    return h, ids, (edge < 1.2).astype(float)


def small_stones(rng, cells, chance, radius):
    """Scattered round pebbles (0..1 domes), radius in px."""
    f1, _, ids = voronoi(rng, cells)
    keep = rng.random(cells * cells)[ids] < chance
    r = radius * (0.6 + 0.8 * rng.random(cells * cells)[ids])
    return np.where(keep, np.clip(1 - f1 / r, 0, 1) ** 0.5, 0.0)


# Rut centres in texture space. Road UVs are (d / 4, s / 4), so the ruts at
# d = +-0.95 m (build_roads.Dirt.rut) always land on these columns.
RUT_U = (0.95 / 4, 1 - 0.95 / 4)
TREAD_HALF = 0.26 / 4            # half the dual-tyre print width, in U
TREAD_PITCH = N // 16            # one lug every 0.25 m along the road


def treads(rng, alb, strength):
    """Chevron tyre prints along the ruts, broken up so they look pressed in
    by many trucks. strength 0..1. Returns darkened albedo and a height
    offset (<= 0)."""
    x = (np.arange(N) + 0.5) / N
    y = np.arange(N)[:, None]
    groove = np.zeros((N, N))
    keep = np.clip((fbm(rng, 6) - 0.3) * 3, 0, 1)
    for u in RUT_U:
        lx = (x - u) / TREAD_HALF                               # -1..1 across
        across = (np.abs(lx) < 1) & (np.abs(lx) > 0.06)          # gap between duals
        phase = (y / TREAD_PITCH + 0.35 * np.abs(lx)[None, :]) % 1.0
        groove += (phase < 0.4) * across[None, :] * keep
    groove *= strength
    return alb * (1 - 0.4 * groove)[..., None], -0.5 * groove


def mix(a, b, t):
    t = t[..., None]
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def tint(rgb, amount):
    """Base colour (linear) scaled per pixel by amount (N x N)."""
    return np.asarray(rgb)[None, None, :] * amount[..., None]


# --------------------------------------------------------------------------
# one function per material: returns (albedo linear RGB NxNx3, height 0..1)

def asphalt(rng, base, worn=False):
    stain = fbm(rng, 4)
    grain = fbm(rng, 64, 3)
    agg = speckle(rng, 0.035 if worn else 0.02)            # light aggregate
    dark = speckle(rng, 0.02)
    v = 0.75 + 0.45 * stain + 0.25 * grain + (1.4 if worn else 0.9) * agg - 0.35 * dark
    alb = tint(base, v)
    h = 0.5 * grain + 0.6 * agg - 0.3 * dark
    if worn:
        # fine crack network, only in some areas
        f1, f2, _ = voronoi(rng, 10)
        cracks = (f2 - f1 < 1.4) & (fbm(rng, 3) > 0.66)
        alb[cracks] *= 0.25
        h = np.where(cracks, h - 0.6, h)
        oil = np.clip((fbm(rng, 6) - 0.62) * 5, 0, 1)
        alb = mix(alb, alb * 0.55, oil)
    return alb, h


def gravel(rng, base, cells, spread):
    h, ids, gaps = stones(rng, cells)
    cell = rng.random(cells * cells)[ids]                    # per-stone shade
    hue = rng.random(cells * cells)[ids]
    v = 0.65 + spread * cell + 0.25 * fbm(rng, 16, 3)
    alb = tint(base, v)
    alb[..., 0] *= 1 + 0.12 * (hue - 0.5)                    # warm / cool stones
    alb[..., 2] *= 1 - 0.12 * (hue - 0.5)
    dust = np.asarray(c.PALETTE["Dirt"][0])
    alb = mix(alb, dust * 0.8, gaps * 0.8)
    return alb, h * (0.6 + 0.4 * cell)


def dirt(rng, base):
    n = fbm(rng, 6)
    fine = fbm(rng, 48, 3)
    v = 0.7 + 0.5 * n + 0.25 * fine
    alb = tint(base, v)
    pebbles = small_stones(rng, 90, 0.3, 4.0)
    alb = mix(alb, np.asarray(c.PALETTE["Stone"][0]) * 0.55, pebbles * 0.8)
    alb, h_tread = treads(rng, alb, 0.4)
    return alb, 0.6 * n + 0.3 * fine + 0.8 * pebbles + h_tread


def mud(rng, base):
    n = fbm(rng, 5)
    fine = fbm(rng, 40, 4)
    wet = np.clip((fbm(rng, 8) - 0.5) * 4, 0, 1)            # darker wet patches
    clods = speckle(rng, 0.01, 2)
    dry = np.clip((fbm(rng, 6) - 0.58) * 4, 0, 1)            # lighter dried crust
    v = 0.75 + 0.5 * n + 0.3 * fine + 0.6 * clods
    alb = tint(base, v)
    alb = mix(alb, np.asarray(c.PALETTE["Dirt"][0]) * (0.6 + 0.4 * fine[..., None]), dry * 0.8)
    alb = mix(alb, alb * 0.5, wet)
    alb, h_tread = treads(rng, alb, 1.0)
    return alb, 0.5 * n + 0.4 * fine + 0.5 * clods - 0.3 * wet + h_tread


def grass(rng, base):
    patches = fbm(rng, 5)
    blades = blur(rng.random((N, N)), 1)                     # fine blade noise
    blades2 = rng.random((N, N))
    dry = np.clip((fbm(rng, 7) - 0.55) * 3, 0, 1)           # straw patches
    v = 0.55 + 0.55 * patches + 0.6 * (blades2 - 0.5) * 0.6
    alb = tint(base, v)
    straw = np.asarray((0.16, 0.13, 0.06))
    alb = mix(alb, straw * (0.7 + 0.5 * blades2[..., None]), dry * 0.45)
    soil = np.clip((0.35 - patches) * 4, 0, 1) * 0.6         # bare soil showing
    alb = mix(alb, np.asarray(c.PALETTE["Dirt"][0]) * 0.7, soil)
    return alb, 0.6 * blades + 0.3 * patches


SURFACES = {
    # material: (generator, normal strength)
    "Asphalt":      (lambda r: asphalt(r, c.PALETTE["Asphalt"][0]), 2.0),
    "AsphaltWorn":  (lambda r: asphalt(r, c.PALETTE["AsphaltWorn"][0], worn=True), 2.5),
    "Gravel":       (lambda r: gravel(r, c.PALETTE["Gravel"][0], 110, 0.6), 4.0),
    "GravelPacked": (lambda r: gravel(r, c.PALETTE["GravelPacked"][0], 150, 0.35), 2.5),
    "Dirt":         (lambda r: dirt(r, c.PALETTE["Dirt"][0]), 3.0),
    "Mud":          (lambda r: mud(r, c.PALETTE["Mud"][0]), 3.0),
    "Grass":        (lambda r: grass(r, c.PALETTE["Grass"][0]), 3.0),
}


# --------------------------------------------------------------------------

def normal_map(h, strength):
    """Tangent-space normal from height, OpenGL convention (+Y = up the
    image = +V)."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * strength
    n = np.stack([-dx, -dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def to_srgb(lin):
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)


def save_png(path, rgb, alpha=None):
    """rgb: n x n x 3 in 0..1, row 0 = bottom (Blender's pixel order)."""
    name = os.path.basename(path)
    n = len(rgb)
    img = bpy.data.images.new(name, n, n, alpha=alpha is not None)
    a = np.ones((n, n)) if alpha is None else alpha
    rgba = np.concatenate([rgb, a[..., None]], -1).astype(np.float32)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


# --------------------------------------------------------------------------
# whole-road pictures: d metres across (left positive), s metres along

STRIP_W, STRIP_L = 10.8, 10.0     # m covered by one picture; tiles are multiples of 10 m
STRIP_N = 2048                    # px
SMOOTHNESS = {"Grass": 0.03, "Gravel": 0.08, "GravelPacked": 0.12, "Dirt": 0.06, "Mud": 0.15}


def sample(a, u, v):
    """Bilinear, wrapping lookup; u across, v along, in repeats of a."""
    n = len(a)
    x, y = u * n - 0.5, v * n - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    if a.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    x0, x1, y0, y1 = x0 % n, (x0 + 1) % n, y0 % n, (y0 + 1) % n
    return ((a[y0, x0] * (1 - fx) + a[y0, x1] * fx) * (1 - fy)
            + (a[y1, x0] * (1 - fx) + a[y1, x1] * fx) * fy)


def soft(x, width):
    """0..1 ramp centred on x = 0."""
    t = np.clip(x / width + 0.5, 0, 1)
    return t * t * (3 - 2 * t)


def strip_layers(kind, d, rag):
    """(material, cover 0..1) painted in this order; rag is noise, -1..1.
    Edges and rut positions follow the cross-sections in build_roads.py."""
    d = np.abs(d)
    edge = {"Gravel": 3.0, "Dirt": 2.5, "Mud": 2.7}[kind]
    layers = [("Grass", np.ones_like(d)),
              ("Dirt", 0.65 * soft(edge + 0.35 - d + 0.6 * rag, 0.5)),
              (kind, soft(edge - d + 0.45 * rag, 0.35))]
    if kind == "Gravel":
        for t in (0.55, 2.45):
            layers.append(("GravelPacked", 0.75 * soft(0.36 - np.abs(d - t) + 0.25 * rag, 0.4)))
    if kind == "Dirt":
        layers.append(("Grass", 0.85 * soft(0.45 - d + 0.35 * rag, 0.3)))
    return layers


def make_strip(kind, sources):
    """Linear RGB + height + smoothness, STRIP_N square, 5 channels."""
    rng = np.random.default_rng(sum(map(ord, kind)) * 104729)
    t = (np.arange(STRIP_N) + 0.5) / STRIP_N
    u, v = np.meshgrid(t, t)
    d = (u - 0.5) * STRIP_W
    rag = np.clip((sample(fbm(rng, 10), u, v) - 0.5) * 4, -1, 1)
    out = np.zeros((STRIP_N, STRIP_N, 5))
    for name, cover in strip_layers(kind, d, rag):
        # 2 repeats along the picture, so it wraps
        out = mix(out, sample(sources[name], d / 4, v * 2), cover)
    if kind == "Mud":                                      # water stands in the ruts
        wet = soft(0.4 - np.abs(np.abs(d) - 0.95) + 0.2 * rag, 0.4)
        out[..., :3] *= (1 - 0.35 * wet)[..., None]
        out[..., 4] += 0.2 * wet
    return out


def make_blend(gravel, dirt, mud):
    """20 m, twice a strip: gravel, then bare dirt, then mud. The first and
    last rows are pure gravel and pure mud, so the neighbours match."""
    rng = np.random.default_rng(4242)
    t = (np.arange(STRIP_N) + 0.5) / STRIP_N
    u, v = np.meshgrid(t, t)
    s, d = v * 2 * STRIP_L, np.abs((u - 0.5) * STRIP_W)
    n = np.clip((sample(fbm(rng, 9), u, v) - 0.5) * 3, -1, 1)
    ruts = soft(0.45 - np.abs(d - 0.95), 0.5)             # tyres carry the mud furthest
    to_dirt = soft(s - 7.0 + 3.0 * n, 3.0)
    to_mud = soft(s - 13.5 + 3.0 * n + 2.0 * ruts, 2.5)
    # two rows of the 10 m strips per row here
    half = [np.tile((a[0::2] + a[1::2]) / 2, (2, 1, 1)) for a in (gravel, dirt, mud)]
    out = mix(mix(half[0], half[1], to_dirt), half[2], to_mud)
    assert to_dirt[0].max() == 0 and to_mud[-1].min() == 1, "blend must be pure at its ends"
    return out


def save_material(name, alb, normal, smoothness=None):
    paths = tuple(os.path.join(TEX_DIR, f"{name}_{k}.png") for k in ("Albedo", "Normal"))
    save_png(paths[0], to_srgb(alb), smoothness)
    save_png(paths[1], normal)
    c.TEXTURES[name] = paths
    print(f"TEXTURE {name}")


def make_all():
    """Write every texture and register it with common.material()."""
    os.makedirs(TEX_DIR, exist_ok=True)
    sources = {}
    for name, (gen, strength) in SURFACES.items():
        alb, h = gen(np.random.default_rng(sum(map(ord, name)) * 7919))
        # tileable check: wrapping must not create a seam (edge rows alike)
        seam = np.abs(alb[0] - alb[-1]).mean()
        inner = np.abs(alb[N // 2] - alb[N // 2 - 1]).mean()
        assert seam < inner * 4 + 1e-3, f"{name}: texture seam {seam:.4f} vs {inner:.4f}"
        save_material(name, alb, normal_map(h, strength))
        if name in SMOOTHNESS:                             # scaled height: strength is baked in
            sources[name] = np.dstack([alb, h * strength, np.full((N, N), SMOOTHNESS[name])])
    strips = {k: make_strip(k, sources) for k in ("Gravel", "Dirt", "Mud")}
    strips["GravelMud"] = make_blend(strips["Gravel"], strips["Dirt"], strips["Mud"])
    for kind, a in strips.items():
        normal = normal_map(a[..., 3], 1.0)
        normal = (normal[0::2, 0::2] + normal[1::2, 0::2] + normal[0::2, 1::2] + normal[1::2, 1::2]) / 4
        save_material(kind + "Road", a[..., :3], normal, a[..., 4])
