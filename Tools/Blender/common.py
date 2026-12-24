"""Shared helpers for the Night Haul asset build scripts.

Conventions (Blender side): 1 unit = 1 m, Z up, models face -Y.
The FBX export maps this to Unity: Y up, models face +Z.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.normpath(os.path.join(TOOLS_DIR, "..", ".."))
MODELS_DIR = os.path.join(REPO_DIR, "Assets", "Art", "Models")
PREVIEWS_DIR = os.path.join(TOOLS_DIR, "previews")
BUILD_DIR = os.path.join(TOOLS_DIR, "build")  # .blend output, ignored by Git

# Shared flat-colour palette. Unity remaps these by name.
# name: (base colour RGB, metallic, roughness, emission strength)
PALETTE = {
    "Paint":     ((0.42, 0.03, 0.02), 0.3, 0.40, 0.0),
    "Trailer":   ((0.70, 0.70, 0.66), 0.1, 0.55, 0.0),
    "Tank":      ((0.80, 0.25, 0.04), 0.2, 0.45, 0.0),
    "Steel":     ((0.38, 0.39, 0.40), 0.7, 0.45, 0.0),
    "Chrome":    ((0.80, 0.80, 0.82), 1.0, 0.15, 0.0),
    "Metal":     ((0.06, 0.06, 0.06), 0.6, 0.6, 0.0),
    "Glass":     ((0.02, 0.03, 0.04), 0.0, 0.05, 0.0),
    "Tire":      ((0.015, 0.015, 0.015), 0.0, 0.9, 0.0),
    "Rim":       ((0.50, 0.50, 0.50), 0.8, 0.30, 0.0),
    "RimDirty":  ((0.10, 0.095, 0.085), 0.5, 0.70, 0.0),
    # cab interior
    "Dash":      ((0.030, 0.030, 0.032), 0.0, 0.60, 0.0),
    "Trim":      ((0.15, 0.14, 0.13), 0.0, 0.75, 0.0),
    "Headliner": ((0.38, 0.36, 0.33), 0.0, 0.90, 0.0),
    "FloorMat":  ((0.025, 0.025, 0.025), 0.0, 0.95, 0.0),
    "Seat":      ((0.055, 0.040, 0.030), 0.0, 0.50, 0.0),
    "Fabric":    ((0.13, 0.11, 0.09), 0.0, 0.95, 0.0),
    "Gauge":     ((0.85, 0.82, 0.72), 0.0, 0.40, 0.4),
    "Needle":    ((0.95, 0.20, 0.05), 0.0, 0.40, 1.0),
    "Bark":      ((0.20, 0.11, 0.06), 0.0, 0.9, 0.0),
    "Wood":      ((0.62, 0.42, 0.24), 0.0, 0.8, 0.0),
    "DeckWood":  ((0.22, 0.15, 0.09), 0.0, 0.85, 0.0),
    "Strap":     ((0.80, 0.50, 0.02), 0.0, 0.6, 0.0),
    "Pulp":      ((0.42, 0.39, 0.33), 0.0, 0.95, 0.0),
    "Egg":       ((0.86, 0.80, 0.67), 0.0, 0.45, 0.0),
    "EggBrown":  ((0.55, 0.30, 0.15), 0.0, 0.50, 0.0),
    "Gold":      ((0.80, 0.45, 0.08), 0.9, 0.28, 0.0),
    "DuckYellow": ((0.95, 0.46, 0.0), 0.0, 0.42, 0.0),
    "DuckBill":  ((0.82, 0.085, 0.005), 0.0, 0.40, 0.0),
    "HatBlue":   ((0.045, 0.36, 0.54), 0.0, 0.75, 0.0),
    "Shades":    ((0.012, 0.012, 0.014), 0.0, 0.08, 0.0),
    "PoolBlue":  ((0.05, 0.22, 0.62), 0.0, 0.20, 0.0),
    "PoolLight": ((0.28, 0.52, 0.76), 0.0, 0.20, 0.0),
    "CartonCream": ((0.84, 0.76, 0.63), 0.0, 0.55, 0.0),
    "CartonBlue": ((0.10, 0.33, 0.66), 0.0, 0.55, 0.0),
    "CartonText": ((0.035, 0.15, 0.36), 0.0, 0.55, 0.0),
    "BottleGlass": ((0.55, 0.58, 0.57), 0.0, 0.10, 0.0),
    "MilkCream": ((0.86, 0.79, 0.66), 0.0, 0.15, 0.0),
    "GnomeRed":  ((0.62, 0.035, 0.025), 0.0, 0.55, 0.0),
    "GnomeBlue": ((0.045, 0.17, 0.42), 0.0, 0.55, 0.0),
    "Skin":      ((0.82, 0.45, 0.29), 0.0, 0.50, 0.0),
    "Blush":     ((0.80, 0.20, 0.15), 0.0, 0.55, 0.0),
    "White":     ((0.82, 0.80, 0.75), 0.0, 0.60, 0.0),
    "Black":     ((0.012, 0.012, 0.012), 0.0, 0.30, 0.0),
    "Boot":      ((0.11, 0.045, 0.02), 0.0, 0.50, 0.0),
    "Lawn":      ((0.09, 0.22, 0.045), 0.0, 0.85, 0.0),
    "ToyRed":    ((0.66, 0.05, 0.03), 0.0, 0.40, 0.0),
    "ToyTeal":   ((0.02, 0.30, 0.32), 0.0, 0.40, 0.0),
    "ToyYellow": ((0.86, 0.46, 0.03), 0.0, 0.40, 0.0),
    "TractorGreen": ((0.07, 0.30, 0.25), 0.1, 0.55, 0.0),
    "Rust":      ((0.27, 0.085, 0.025), 0.1, 0.90, 0.0),
    "CowWhite":  ((0.80, 0.77, 0.70), 0.0, 0.70, 0.0),
    "CowBlack":  ((0.022, 0.020, 0.020), 0.0, 0.65, 0.0),
    "CowPink":   ((0.78, 0.32, 0.28), 0.0, 0.60, 0.0),
    "BullBrown": ((0.46, 0.15, 0.035), 0.0, 0.70, 0.0),
    "BullCream": ((0.78, 0.60, 0.38), 0.0, 0.70, 0.0),
    "BarnRed":   ((0.40, 0.035, 0.022), 0.0, 0.75, 0.0),
    "BarnWhite": ((0.70, 0.66, 0.57), 0.0, 0.70, 0.0),
    "Straw":     ((0.62, 0.40, 0.10), 0.0, 0.90, 0.0),
    "Headlight": ((1.00, 0.92, 0.75), 0.0, 0.2, 4.0),
    "Taillight": ((0.80, 0.02, 0.01), 0.0, 0.3, 3.0),
    "Reflector": ((1.00, 0.55, 0.05), 0.0, 0.3, 1.0),
    # Lamp lenses. Emission here is the default (parked at night) state;
    # game scripts drive each Lamp_* object's emission at runtime.
    "Turn":      ((1.00, 0.42, 0.02), 0.0, 0.2, 0.6),
    "Reverse":   ((0.95, 0.95, 0.92), 0.0, 0.15, 0.0),
    "Marker":    ((1.00, 0.50, 0.03), 0.0, 0.2, 2.5),
    "MarkerRed": ((0.85, 0.03, 0.02), 0.0, 0.2, 2.0),
    "Plastic":   ((0.03, 0.03, 0.03), 0.0, 0.5, 0.0),
    # Mirror glass carries UVs 0..1 so Unity can show a RenderTexture on it.
    "MirrorGlass": ((0.85, 0.88, 0.92), 1.0, 0.02, 0.0),
    # Road. Values sit in the same dark range as the truck's Metal and Tire so
    # the truck never looks pasted on; wet surfaces (Mud, Pothole, Water) are
    # glossier so headlights glint off them.
    "Asphalt":     ((0.035, 0.035, 0.038), 0.0, 0.85, 0.0),
    "AsphaltWorn": ((0.060, 0.058, 0.056), 0.0, 0.90, 0.0),
    "Patch":       ((0.022, 0.022, 0.024), 0.0, 0.75, 0.0),
    "Crack":       ((0.008, 0.008, 0.008), 0.0, 0.95, 0.0),
    "Pothole":     ((0.020, 0.018, 0.016), 0.0, 0.35, 0.0),
    "LinePaint":   ((0.85, 0.85, 0.80), 0.0, 0.5, 0.0),
    "LineFaded":   ((0.42, 0.42, 0.39), 0.0, 0.7, 0.0),
    "Gravel":      ((0.13, 0.12, 0.10), 0.0, 0.95, 0.0),
    "GravelPacked": ((0.085, 0.080, 0.070), 0.0, 0.85, 0.0),
    "Dirt":        ((0.11, 0.075, 0.048), 0.0, 1.0, 0.0),
    "Mud":         ((0.040, 0.028, 0.018), 0.0, 0.40, 0.0),
    "Water":       ((0.022, 0.018, 0.013), 0.0, 0.12, 0.0),
    "Grass":       ((0.046, 0.060, 0.030), 0.0, 0.95, 0.0),
    "Stone":       ((0.17, 0.16, 0.15), 0.0, 0.9, 0.0),
    # Whole-road pictures (road_textures.make_strip); only the roughness counts
    "GravelRoad":  ((0.13, 0.12, 0.10), 0.0, 0.92, 0.0),
    "DirtRoad":    ((0.11, 0.075, 0.048), 0.0, 0.94, 0.0),
    "MudRoad":     ((0.040, 0.028, 0.018), 0.0, 0.60, 0.0),
    "GravelMudRoad": ((0.11, 0.075, 0.048), 0.0, 0.80, 0.0),
    # Props: muted, so they sit in the same dark range as the ground
    "Needles":     ((0.020, 0.046, 0.024), 0.0, 0.9, 0.0),
    "NeedlesLight": ((0.040, 0.074, 0.036), 0.0, 0.9, 0.0),
    "PineBark":    ((0.052, 0.034, 0.025), 0.0, 0.9, 0.0),
    "DeadWood":    ((0.120, 0.105, 0.090), 0.0, 0.9, 0.0),
    "PoleWood":    ((0.085, 0.058, 0.038), 0.0, 0.8, 0.0),
    "Galvanized":  ((0.240, 0.245, 0.245), 0.6, 0.65, 0.0),
    "Insulator":   ((0.22, 0.10, 0.04), 0.0, 0.15, 0.0),
    "PostWhite":   ((0.78, 0.78, 0.75), 0.0, 0.5, 0.0),
    "SignYellow":  ((0.85, 0.58, 0.02), 0.0, 0.4, 0.0),
    "SignBlack":   ((0.015, 0.015, 0.015), 0.0, 0.6, 0.0),
    "OakBark":     ((0.058, 0.042, 0.031), 0.0, 0.9, 0.0),
    "Leaves":      ((0.044, 0.066, 0.026), 0.0, 0.9, 0.0),
    "LeavesLight": ((0.074, 0.096, 0.038), 0.0, 0.9, 0.0),
    "LeavesDark":  ((0.024, 0.040, 0.019), 0.0, 0.9, 0.0),
    "Rock":        ((0.085, 0.085, 0.080), 0.0, 0.9, 0.0),
    "RockLight":   ((0.140, 0.140, 0.128), 0.0, 0.9, 0.0),
    "Moss":        ((0.048, 0.072, 0.022), 0.0, 0.95, 0.0),
    "WoodCut":     ((0.300, 0.205, 0.120), 0.0, 0.85, 0.0),
    "WoodRing":    ((0.160, 0.095, 0.050), 0.0, 0.85, 0.0),
    "Sandstone":   ((0.190, 0.130, 0.095), 0.0, 0.9, 0.0),
    "SandstoneLight": ((0.270, 0.195, 0.145), 0.0, 0.9, 0.0),
    "GrassBlade":  ((0.050, 0.072, 0.028), 0.0, 0.95, 0.0),
    "GrassBladeLight": ((0.085, 0.105, 0.045), 0.0, 0.95, 0.0),
    "MushroomCap": ((0.260, 0.050, 0.030), 0.0, 0.6, 0.0),
    "MushroomStem": ((0.450, 0.410, 0.340), 0.0, 0.8, 0.0),
}

# Textured materials: name -> (albedo png, normal png), filled by the build
# script that makes the textures (road_textures.make_all) before building.
TEXTURES = {}

BEVEL_SEGMENTS = 2
GLOSSY = {"Paint", "Tank", "Trailer"}


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    rgb, metallic, roughness, emission = PALETTE[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    if name in GLOSSY and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.6  # clear-coat paint
    if name in TEXTURES:
        albedo, normal = TEXTURES[name]
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(albedo, check_existing=True)
        tex.image.alpha_mode = "CHANNEL_PACKED"   # alpha may hold smoothness
        links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        ntex = nodes.new("ShaderNodeTexImage")
        ntex.image = bpy.data.images.load(normal, check_existing=True)
        ntex.image.colorspace_settings.name = "Non-Color"
        nmap = nodes.new("ShaderNodeNormalMap")
        links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    mat.diffuse_color = (*rgb, 1.0)
    return mat


def xr(s, a, b):
    """x range for side s (+1 left, -1 right) between |a| and |b|."""
    return tuple(sorted((s * a, s * b)))


AXIS_ROT = {
    "X": Matrix.Rotation(math.radians(90), 4, "Y"),   # local Z -> +X
    "Y": Matrix.Rotation(math.radians(-90), 4, "X"),  # local Z -> +Y
    "Z": Matrix.Identity(4),
}


class MeshBuilder:
    """Collects parts into one bmesh, each part with a named material.

    box/prism get flat-shaded bevelled edges; lathe/cylinder get smooth sides
    with sharp creases where the profile turns more than sharp_angle.
    """

    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    def _mat_index(self, name):
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def _tag(self, faces, mat, smooth=False):
        idx = self._mat_index(mat)
        for f in faces:
            f.material_index = idx
            f.smooth = smooth

    def _bevel(self, verts, width, mat):
        """Round all edges of a part. Bevel faces are smooth-shaded so they
        read as rounded panels; the big faces stay flat."""
        if width <= 0:
            return
        edges = list({e for v in verts for e in v.link_edges})
        # material must be given: bmesh's default (0) paints every bevel with
        # the mesh's first material
        res = bmesh.ops.bevel(
            self.bm, geom=list(verts) + edges, offset=width,
            offset_type="OFFSET", segments=BEVEL_SEGMENTS if width > 0.02 else 1, profile=0.5,
            affect="EDGES", clamp_overlap=True, material=self._mat_index(mat))
        for f in res["faces"]:
            f.smooth = True

    def box(self, lo, hi, mat, bevel=0.0):
        """Axis-aligned box from corner lo to corner hi."""
        lo, hi = Vector(lo), Vector(hi)
        verts = bmesh.ops.create_cube(self.bm, size=1.0)["verts"]
        for v in verts:
            v.co = Vector((lo.x if v.co.x < 0 else hi.x,
                           lo.y if v.co.y < 0 else hi.y,
                           lo.z if v.co.z < 0 else hi.z))
        self._tag({f for v in verts for f in v.link_faces}, mat)
        self._bevel(verts, bevel, mat)

    def prism(self, profile, x0, x1, mat, bevel=0.0, chamfer=(), smooth=()):
        """Side profile [(y, z), ...] (may be concave) extruded across x0..x1.

        chamfer: [(y, width)] cuts the vertical corner edges where the side
        faces meet the profile edge at that y (e.g. a cab's front corners),
        so the part is not a plain box in plan view.
        smooth: indices of profile segments to shade smooth (curved panels).
        """
        a = [self.bm.verts.new((x0, y, z)) for y, z in profile]
        b = [self.bm.verts.new((x1, y, z)) for y, z in profile]
        n = len(profile)
        faces = [self.bm.faces.new(a), self.bm.faces.new(b)]
        sides = [self.bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
                 for i in range(n)]
        self._tag(faces + sides, mat)
        for i in smooth:
            sides[i].smooth = True
        part = set(a + b)
        for yv, width in chamfer:
            edges = [e for e in {e for v in part for e in v.link_edges}
                     if all(abs(v.co.y - yv) < 1e-4 for v in e.verts)
                     and abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-6
                     and abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-4]
            res = bmesh.ops.bevel(self.bm, geom=edges, offset=width, offset_type="OFFSET",
                                  segments=1, affect="EDGES", clamp_overlap=True,
                                  material=self._mat_index(mat))
            part = {v for v in part if v.is_valid} | set(res["verts"])
        self._bevel(list(part), bevel, mat)

    def hull(self, points, mat, bevel=0.0):
        """Convex solid around the points, for angled parts (tapered hood,
        wrap-around bumper). Coplanar triangles are merged back into flat
        faces before the bevel."""
        vs = [self.bm.verts.new(p) for p in points]
        res = bmesh.ops.convex_hull(self.bm, input=vs)
        # a vert can be listed as both interior and unused: dedupe
        kill = list({g for g in res["geom_interior"] + res["geom_unused"]
                     if isinstance(g, bmesh.types.BMVert)})
        bmesh.ops.delete(self.bm, geom=kill, context="VERTS")
        part = [v for v in vs if v.is_valid]
        edges = list({e for v in part for e in v.link_edges})
        bmesh.ops.dissolve_limit(self.bm, angle_limit=math.radians(0.5),
                                 verts=part, edges=edges)
        part = [v for v in part if v.is_valid]
        self._tag({f for v in part for f in v.link_faces}, mat)
        self._bevel(part, bevel, mat)

    def warp(self, fn, where, cut_z=None):
        """Move every vertex whose position passes where() to fn(position).
        cut_z first slices those parts at that height, so a warp that starts
        there bends faces along a clean edge instead of twisting them."""
        if cut_z is not None:
            verts = [v for v in self.bm.verts if where(v.co)]
            faces = list({f for v in verts for f in v.link_faces})
            edges = list({e for f in faces for e in f.edges})
            fverts = list({v for f in faces for v in f.verts})
            bmesh.ops.bisect_plane(self.bm, geom=fverts + edges + faces, dist=1e-5,
                                   plane_co=(0, 0, cut_z), plane_no=(0, 0, 1))
        for v in self.bm.verts:
            if where(v.co):
                v.co = fn(v.co.copy())

    def lathe(self, center, axis, profile, segments=16, cap_start=None,
              cap_end=None, flip=False, scale=(1, 1, 1), sharp_angle=35.0):
        """Revolve profile [(radius, t, mat), ...] around axis through center.

        Band i (between points i and i+1) uses point i's material. t runs
        along the axis (negated when flip). scale is applied in world axes
        around center. Caps are flat; give a material to close an end.
        """
        rings = []
        for r, t, _ in profile:
            t = -t if flip else t
            if r <= 1e-6:
                rings.append([self.bm.verts.new((0, 0, t))])
            else:
                rings.append([self.bm.verts.new((
                    r * math.cos(2 * math.pi * k / segments),
                    r * math.sin(2 * math.pi * k / segments), t))
                    for k in range(segments)])
        for i in range(len(rings) - 1):
            A, B = rings[i], rings[i + 1]
            faces = []
            for k in range(segments):
                k2 = (k + 1) % segments
                if len(A) == 1:
                    vs = (A[0], B[k], B[k2])
                elif len(B) == 1:
                    vs = (A[k], A[k2], B[0])
                else:
                    vs = (A[k], A[k2], B[k2], B[k])
                faces.append(self.bm.faces.new(vs))
            self._tag(faces, profile[i][2], smooth=True)
        if cap_start and len(rings[0]) > 1:
            self._tag([self.bm.faces.new(rings[0])], cap_start)
        if cap_end and len(rings[-1]) > 1:
            self._tag([self.bm.faces.new(rings[-1])], cap_end)
        # crease where the profile turns sharply
        for i in range(1, len(rings) - 1):
            if len(rings[i]) == 1:
                continue
            d0 = Vector((profile[i][0] - profile[i - 1][0], profile[i][1] - profile[i - 1][1]))
            d1 = Vector((profile[i + 1][0] - profile[i][0], profile[i + 1][1] - profile[i][1]))
            if d0.length and d1.length and math.degrees(d0.angle(d1)) > sharp_angle:
                R = rings[i]
                for k in range(segments):
                    self.bm.edges.get((R[k], R[(k + 1) % segments])).smooth = False
        verts = [v for ring in rings for v in ring]
        rot = AXIS_ROT[axis] if isinstance(axis, str) else axis
        m = Matrix.Translation(center) @ Matrix.Diagonal((*scale, 1)) @ rot
        bmesh.ops.transform(self.bm, matrix=m, verts=verts)

    def cylinder(self, center, radius, length, axis, mat, segments=16,
                 cap_mat=None, scale=(1, 1, 1)):
        h = length / 2
        self.lathe(center, axis, [(radius, -h, mat), (radius, h, mat)],
                   segments, cap_start=cap_mat or mat, cap_end=cap_mat or mat,
                   scale=scale)

    def tube(self, p0, p1, radius, mat, segments=12, radius1=None):
        """Cylinder (or cone, with radius1) from point p0 to point p1."""
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
        h = d.length / 2
        r1 = radius if radius1 is None else radius1
        self.lathe((p0 + p1) / 2, rot, [(radius, -h, mat), (r1, h, mat)],
                   segments, cap_start=mat, cap_end=mat)

    def pipe(self, points, radii, mats, segments=12, bend=0.0, turns=4):
        """One bent tube through points. bend rounds each corner by that radius;
        radii and mats are one value or one per point (a mat covers what follows)."""
        pts = [Vector(p) for p in points]
        radii = [radii] * len(pts) if isinstance(radii, (int, float)) else list(radii)
        mats = [mats] * len(pts) if isinstance(mats, str) else list(mats)
        path = [(pts[0], radii[0], mats[0])]
        for i in range(1, len(pts) - 1):
            a, b, c = pts[i - 1:i + 2]
            u, w = (a - b), (c - b)
            if bend and u.normalized().dot(w.normalized()) > -0.99:
                cut = min(bend, 0.48 * u.length, 0.48 * w.length)
                p0, p1 = b + u.normalized() * cut, b + w.normalized() * cut
                path += [(p0.lerp(b, t).lerp(b.lerp(p1, t), t), radii[i], mats[i])
                         for t in (k / turns for k in range(turns + 1))]
            else:
                path.append((b, radii[i], mats[i]))
        path.append((pts[-1], radii[-1], mats[-1]))
        rings, up = [], None
        for i, (p, rad, _) in enumerate(path):
            t = (path[min(i + 1, len(path) - 1)][0] - path[max(i - 1, 0)][0]).normalized()
            up = t.orthogonal().normalized() if up is None else (up - t * up.dot(t)).normalized()
            side = t.cross(up)
            rings.append([self.bm.verts.new(p + rad * (math.cos(a) * up + math.sin(a) * side))
                          for a in (2 * math.pi * k / segments for k in range(segments))])
        for (_, _, mat), r0, r1 in zip(path, rings, rings[1:]):
            self._tag([self.bm.faces.new((r0[k], r0[(k + 1) % segments], r1[(k + 1) % segments], r1[k]))
                       for k in range(segments)], mat, smooth=True)
        self._tag([self.bm.faces.new(rings[0][::-1])], mats[0])
        self._tag([self.bm.faces.new(rings[-1])], mats[-1])

    def block(self, matrix, size, mat):
        """Unit cube scaled to size (x, y, z), then moved by matrix."""
        verts = bmesh.ops.create_cube(self.bm, size=1.0)["verts"]
        bmesh.ops.transform(self.bm, matrix=matrix @ Matrix.Diagonal((*size, 1)),
                            verts=verts)
        self._tag({f for v in verts for f in v.link_faces}, mat)

    def arch(self, cy, cz, r_in, r_out, a0, a1, x0, x1, mat, segments=8):
        """Faceted arch in the YZ plane around (cy, cz), e.g. a wheel arch.
        Angles in degrees: 0 points to +Y (rear), 90 up, 180 to -Y (front)."""
        def pt(r, a):
            a = math.radians(a)
            return (cy + r * math.cos(a), cz + r * math.sin(a))
        for i in range(segments):
            a, b = (a0 + (a1 - a0) * i / segments,
                    a0 + (a1 - a0) * (i + 1) / segments)
            self.prism([pt(r_in, a), pt(r_out, a), pt(r_out, b), pt(r_in, b)],
                       x0, x1, mat)

    def merge(self, other):
        """Move all of other's geometry into this builder, keeping materials."""
        me = bpy.data.meshes.new("_merge")
        other.bm.to_mesh(me)
        other.bm.free()
        n0 = len(self.bm.faces)
        self.bm.from_mesh(me)
        self.bm.faces.ensure_lookup_table()
        idx = [self._mat_index(m) for m in other.mats]
        for f in self.bm.faces[n0:]:
            f.material_index = idx[f.material_index]
        bpy.data.meshes.remove(me)

    def cut(self, other):
        """Boolean difference: carve other's volume out of this mesh (exact
        solver). Faces made by the cut take other's materials. Frees other."""
        def obj(bld, name):
            bmesh.ops.recalc_face_normals(bld.bm, faces=bld.bm.faces)
            me = bpy.data.meshes.new(name)
            bld.bm.to_mesh(me)
            for m in bld.mats:
                me.materials.append(material(m))
            ob = bpy.data.objects.new(name, me)
            bpy.context.scene.collection.objects.link(ob)
            return ob
        a, k = obj(self, "_cut_a"), obj(other, "_cut_b")
        mod = a.modifiers.new("cut", "BOOLEAN")
        mod.operation, mod.solver, mod.object = "DIFFERENCE", "EXACT", k
        mod.material_mode = "TRANSFER"
        mod.use_self = True   # cutter parts may overlap each other
        me = bpy.data.meshes.new_from_object(a.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        self.bm.free()
        other.bm.free()
        self.bm = bmesh.new()
        self.bm.from_mesh(me)
        self.mats = [m.name for m in me.materials]
        for ob in (a, k):
            data = ob.data
            bpy.data.objects.remove(ob)
            bpy.data.meshes.remove(data)
        bpy.data.meshes.remove(me)

    def to_object(self, name, parent=None, origin=(0, 0, 0), recalc=True):
        """Make a mesh object. Geometry is given in parent space; origin is
        where the object's pivot sits in that space. recalc=False keeps the
        winding as built (open flat strips can come out flipped)."""
        origin = Vector(origin)
        bmesh.ops.translate(self.bm, vec=-origin, verts=self.bm.verts)
        if recalc:
            bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(name)
        normals = loop_normals(self.bm)
        self.bm.to_mesh(me)
        self.bm.free()
        me.normals_split_custom_set(normals)
        for m in self.mats:
            me.materials.append(material(m))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = origin
        ob.parent = parent
        return ob


def loop_normals(bm, crease=55.0):
    """Shading normals, one per face corner. Skins bring their own. On other smooth
    faces the big neighbours decide (up to the crease angle), so a rounded edge runs
    into the flat panels beside it without a visible line."""
    layer = bm.verts.layers.float_vector.get("skin_normal")
    bm.normal_update()
    area = {f: f.calc_area() for f in bm.faces}
    limit = math.cos(math.radians(crease))
    out = []
    for f in bm.faces:
        for v in f.verts:
            if layer and v[layer].length_squared > 0.5:
                out.append(v[layer].normalized())
            elif f.smooth:
                n = sum((g.normal * area[g] for g in v.link_faces if g.normal.dot(f.normal) > limit), Vector())
                out.append(n.normalized() if n.length_squared > 0 else f.normal.copy())
            else:
                out.append(f.normal.copy())
    return out


def top(up, i):
    """Root of i in a union-find list."""
    while up[i] != i:
        up[i] = up[up[i]]
        i = up[i]
    return i


def piece_of(ob):
    """Vertices of a mesh object in root space, grouped into connected pieces."""
    me = ob.data
    up = list(range(len(me.vertices)))
    for e in me.edges:
        up[top(up, e.vertices[0])] = top(up, e.vertices[1])
    out = {}
    for i, v in enumerate(me.vertices):
        out.setdefault(top(up, i), []).append(ob.matrix_world @ v.co)
    return list(out.values())


def _all_pieces(objs):
    """[(object name, points)] and a BVH tree for every connected piece of objs."""
    pieces, tris = [], []
    for ob in objs:
        me = ob.data
        me.calc_loop_triangles()
        own = {}
        for pts in piece_of(ob):
            for p in pts:
                own[tuple(p)] = len(pieces)
            pieces.append((ob.name, pts))
            tris.append(([], []))
        for t in me.loop_triangles:
            vs = [ob.matrix_world @ me.vertices[i].co for i in t.vertices]
            pv, pt = tris[own[tuple(vs[0])]]
            pt.append(tuple(range(len(pv), len(pv) + 3)))
            pv += vs
    return pieces, [BVHTree.FromPolygons(v, t) for v, t in tris]


def check_joints(root, reach=0.006, loose=()):
    """No part may hang in the air: every piece must touch another one."""
    bpy.context.view_layer.update()
    pieces, trees = _all_pieces([o for o in hierarchy(root) if o.type == "MESH" and o.name not in loose
                                 and not o.name.startswith("Collider")])
    box = [([min(p[i] for p in q) - reach for i in range(3)], [max(p[i] for p in q) + reach for i in range(3)])
           for _, q in pieces]
    up = list(range(len(pieces)))
    for i in range(len(pieces)):
        for j in range(i):
            if top(up, i) == top(up, j) or any(box[i][0][k] > box[j][1][k] or box[j][0][k] > box[i][1][k] for k in range(3)):
                continue
            if trees[i].overlap(trees[j]) or any(
                    trees[b].find_nearest(p, reach)[0] is not None
                    for a, b in ((i, j), (j, i)) for p in pieces[a][1]):
                up[top(up, i)] = top(up, j)
    groups = {}
    for i, (name, pts) in enumerate(pieces):
        groups.setdefault(top(up, i), []).append((name, tuple(round(sum(p[k] for p in pts) / len(pts), 2) for k in range(3))))
    groups = sorted(groups.values(), key=len)
    if os.environ.get("PIECES"):
        for name, pts in pieces:
            print("PIECE", name, len(pts), [tuple(round(f(p[k] for p in pts), 2) for k in range(3)) for f in (min, max)])
    print(f"JOINTS {root.name}: {len(pieces)} pieces, {len(groups) - 1} loose groups")
    assert len(groups) == 1, f"{root.name} has parts hanging in the air: {groups[:-1]}"


def check_hitbox(root, slack, skip=(), clear=lambda p: False):
    """The hit boxes must follow the model: no visible vertex may stick out of them
    by more than slack metres, and no hit box may stick out of the model by more.
    skip: objects with no hit box; clear(p): places that have none on purpose."""
    bpy.context.view_layer.update()
    seen = [ob.matrix_world @ v.co for ob in hierarchy(root) if ob.type == "MESH"
            and not ob.name.startswith(("Collider", "Straps") + tuple(skip)) for v in ob.data.vertices]
    hulls = []
    for ob in hierarchy(root):
        if ob.name.startswith("Collider"):
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.transform(ob.matrix_world)
            bm.normal_update()
            hulls.append(([(f.normal.copy(), f.calc_center_median()) for f in bm.faces], BVHTree.FromBMesh(bm),
                          [v.co.copy() for v in bm.verts]))
            bm.free()
    worst = (0, None)
    for p in seen:
        if clear(p) or any(all((p - q).dot(n) <= slack for n, q in planes) for planes, _, _ in hulls):
            continue
        gap = min(tree.find_nearest(p)[3] for _, tree, _ in hulls)
        worst = max(worst, (gap, tuple(round(k, 2) for k in p)), key=lambda w: w[0])
    model = BVHTree.FromPolygons(*_soup(root, skip))
    over = max(((model.find_nearest(p)[3], tuple(round(k, 2) for k in p)) for _, _, vs in hulls for p in vs),
               key=lambda w: w[0])
    print(f"HITBOX {root.name}: model out {worst[0]:.2f} at {worst[1]}, box out {over[0]:.2f} at {over[1]}")
    assert worst[0] <= slack, f"{root.name}: the hit boxes miss {worst[1]} by {worst[0]:.2f} m"
    assert over[0] <= 2 * slack, f"{root.name}: a hit box corner {over[1]} is {over[0]:.2f} m off the model"


def _soup(root, skip):
    verts, faces = [], []
    for ob in hierarchy(root):
        if ob.type == "MESH" and not ob.name.startswith(("Collider", "Straps") + tuple(skip)):
            n = len(verts)
            verts += [ob.matrix_world @ v.co for v in ob.data.vertices]
            faces += [tuple(n + i for i in p.vertices) for p in ob.data.polygons]
    return verts, faces


def mirror_glass(name, center, size, parent, origin=(0, 0, 0), round_segments=0):
    """Flat glass facing +Y (backwards, toward the driver) with UVs 0..1.

    UV u runs to the viewer's right when looking at the glass from behind
    the truck, v runs up. Unity: put the rear camera's RenderTexture on it
    and flip u, since a mirror shows the scene left-right reversed.
    size: (width, height) for a rectangle, or (diameter, diameter) when
    round_segments > 0.
    """
    cx, cy, cz = center
    w, h = size
    if round_segments:
        uvs = [(0.5 + 0.5 * math.cos(2 * math.pi * k / round_segments),
                0.5 + 0.5 * math.sin(2 * math.pi * k / round_segments))
               for k in range(round_segments)]
    else:
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    bm = bmesh.new()
    # counter-clockwise as seen from +Y: viewer's right is -X, up is +Z
    ox, oy, oz = origin  # pivot, in parent space
    verts = [bm.verts.new((cx - (u - 0.5) * w - ox, cy - oy, cz + (v - 0.5) * h - oz))
             for u, v in uvs]
    face = bm.faces.new(verts)
    uv = bm.loops.layers.uv.new("UVMap")
    for loop, (u, v) in zip(face.loops, uvs):
        loop[uv].uv = (u, v)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material("MirrorGlass"))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = origin
    ob.parent = parent
    assert me.polygons[0].normal.y > 0.99, f"{name} glass must face +Y"
    return ob


def empty(name, location=(0, 0, 0), parent=None, size=0.3):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = size
    ob.location = location
    ob.parent = parent
    bpy.context.scene.collection.objects.link(ob)
    return ob


def convex_collider(name, boxes, parent, max_tris=255):
    """Convex hull of the given (lo, hi) boxes, for a Unity convex
    MeshCollider (<=255 tris). Boxes are in parent space."""
    bm = bmesh.new()
    for lo, hi in boxes:
        for x in (lo[0], hi[0]):
            for y in (lo[1], hi[1]):
                for z in (lo[2], hi[2]):
                    bm.verts.new((x, y, z))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    ob.display_type = "WIRE"
    ob.hide_render = True
    tris = len(me.polygons)
    assert tris <= max_tris, f"{name}: {tris} tris > {max_tris} (Unity convex limit)"
    return ob


def hull_collider(name, points, parent, max_tris=255):
    """Convex hull of loose points: the close-fitting kind of convex_collider."""
    return convex_collider(name, [(p, p) for p in points], parent, max_tris)


def only():
    """Model names given after -- on the command line: build just those, no previews."""
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def tri_count(objects):
    return sum(sum(len(p.vertices) - 2 for p in ob.data.polygons)
               for ob in objects if ob.type == "MESH")


def visible_tris(root):
    return tri_count([o for o in hierarchy(root) if not o.name.startswith("Collider")])


def hierarchy(root):
    return [root] + list(root.children_recursive)


def expected(root):
    """Snapshot of names, world pivots and tri counts, for check_fbx."""
    bpy.context.view_layer.update()
    out = {}
    for ob in hierarchy(root):
        assert "." not in ob.name, f"name clash: {ob.name}"
        out[ob.name] = (tuple(ob.matrix_world.translation),
                        tri_count([ob]) if ob.type == "MESH" else None,
                        ob.matrix_world.to_quaternion())
    return out


def export_fbx(root, filename):
    os.makedirs(MODELS_DIR, exist_ok=True)
    path = os.path.join(MODELS_DIR, filename)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in hierarchy(root):
        ob.hide_render = False  # hidden objects can be skipped by the exporter
        ob.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={"EMPTY", "MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z", axis_up="Y", bake_space_transform=True,
        mesh_smooth_type="FACE", use_mesh_modifiers=True,
        add_leaf_bones=False, bake_anim=False,
        path_mode="RELATIVE")  # texture paths relative to the FBX
    return path


def check_fbx(path, expected):
    """Re-import the FBX into a clean scene and compare it with what was built.

    expected: {object name: (world location, tris or None, world rotation)}.
    Fails loudly, listing every mismatch.
    """
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path, axis_forward="-Z", axis_up="Y",
                             bake_space_transform=True)
    found = {ob.name: ob for ob in bpy.context.scene.objects}
    assert len(found) == len(expected), \
        f"{os.path.basename(path)}: {len(found)} objects, expected {len(expected)}"
    errors = []
    for name, (loc, tris, rot) in expected.items():
        if name not in found:
            errors.append(f"missing {name}")
            continue
        got = found[name].matrix_world.translation
        if (got - Vector(loc)).length >= 1e-3:
            errors.append(f"{name}: pivot at {tuple(round(c, 3) for c in got)}, "
                          f"expected {tuple(round(c, 3) for c in loc)}")
        if rot.rotation_difference(found[name].matrix_world.to_quaternion()).angle > 1e-3:
            errors.append(f"{name}: rotation changed")
        if tris is not None and tri_count([found[name]]) != tris:
            errors.append(f"{name}: tri count changed")
    assert not errors, f"{os.path.basename(path)}:\n  " + "\n  ".join(errors)
    print(f"CHECK OK {os.path.basename(path)}: {len(expected)} objects match")


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def preview_scene(moon=0.8, fill_at=None, fill_target=(0, 0, 0)):
    """Night preview setup: dark ground, moonlight, optional fill, camera."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.6

    world = bpy.data.worlds.new("Night")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.03, 0.035, 0.06, 1)
    scene.world = world

    ground = bpy.data.meshes.new("PreviewGround")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=80)
    bm.to_mesh(ground)
    bm.free()
    gmat = bpy.data.materials.new("PreviewGround")
    gmat.use_nodes = True
    gmat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.04, 0.04, 0.045, 1)
    gmat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
    ground.materials.append(gmat)
    scene.collection.objects.link(bpy.data.objects.new("PreviewGround", ground))

    add_light("SUN", "Moon", (0, 0, 10), moon, (0.55, 0.65, 1.0), target=(-4, 6, 0))
    if fill_at:
        add_light("AREA", "Fill", fill_at, 900, (0.6, 0.7, 1.0),
                  target=fill_target, size=6)

    cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def studio_mode():
    """Switch a preview scene to bright daytime so shape and chrome read."""
    for ob in list(bpy.data.objects):
        if ob.name.startswith(("Headlamp", "Fill")):
            bpy.data.objects.remove(ob)
    bpy.context.scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.32, 0.42, 0.52, 1)
    bpy.data.materials["PreviewGround"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.30, 0.34, 0.38, 1)
    moon = bpy.data.objects["Moon"]
    moon.data.energy = 3.5
    moon.data.color = (1.0, 0.97, 0.92)
    moon.data.angle = math.radians(8)
    moon.location = (0, 0, 10)
    look_at(moon, (-3, 4, 0))
    bpy.context.scene.view_settings.exposure = 0.0
    # soft boxes give chrome and paint something to reflect
    add_light("AREA", "SoftTop", (4, -6, 12), 2500, (1.0, 1.0, 1.0),
              target=(0, 2, 0), size=10)
    add_light("AREA", "SoftSide", (-12, -4, 4), 1200, (0.85, 0.9, 1.0),
              target=(0, 2, 1.5), size=8)


def add_light(kind, name, loc, energy, color, target=None, **kw):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    data.color = color
    for k, v in kw.items():
        setattr(data, k, v)
    ob = bpy.data.objects.new(name, data)
    ob.location = loc
    bpy.context.scene.collection.objects.link(ob)
    if target is not None:
        look_at(ob, target)
    return ob


def headlamps(root):
    """Spot lights at a cab's Headlight_* points, aimed down the road."""
    for o in root.children:
        if o.name.startswith("Headlight"):
            p = o.matrix_world.translation.copy()
            add_light("SPOT", "Headlamp", p, 1500, (1.0, 0.9, 0.7),
                      target=p + Vector((0, -12, -1.2)),
                      spot_size=math.radians(55), spot_blend=0.6)


def render(filename):
    os.makedirs(PREVIEWS_DIR, exist_ok=True)
    scene = bpy.context.scene
    scene.render.filepath = os.path.join(PREVIEWS_DIR, filename)
    bpy.ops.render.render(write_still=True)
    print(f"PREVIEW {scene.render.filepath}")


def save_blend(filename):
    os.makedirs(BUILD_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BUILD_DIR, filename))
