"""bpy helpers: scene reset, materials, and a mesh builder working in millimetres."""

import math

import bpy
from mathutils import Matrix, Vector

MM = 0.001  # Blender scene is in metres; all helper inputs are in mm.


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    sc.unit_settings.length_unit = "MILLIMETERS"
    return sc


# --- materials -------------------------------------------------------------------

MATERIALS = {
    # name: (base colour, linear RGB; metallic; roughness; texture kind or None)
    # Metals use measured reflectances (F0) toned down for aged, lacquered brass and
    # polished steel; a brushed-roughness texture breaks up flat plates. Oak gets a grain.
    "brass_polished": ((0.86, 0.64, 0.28), 1.0, 0.20, "brushed"),
    "brass_satin": ((0.78, 0.58, 0.26), 1.0, 0.38, "brushed"),
    "steel": ((0.55, 0.56, 0.58), 1.0, 0.28, "brushed"),
    "steel_dark": ((0.10, 0.11, 0.13), 1.0, 0.35, "brushed"),
    "bronze": ((0.36, 0.25, 0.13), 1.0, 0.42, "brushed"),
    # the pentagons: brass (Badur Pos. 22; every photo of the replicas), named apart so the Carry
    # view can draw them half-transparent (js/scene/teachScene.js, veil)
    "brass_pentagon": ((0.78, 0.58, 0.26), 1.0, 0.38, "brushed"),
    # the end crank's steel, named apart from its lead screw's so that "Color by part" can tell
    # the two apart within the screw's node (js/scene/teachScene.js, PART_COLOURS)
    "steel_crank": ((0.55, 0.56, 0.58), 1.0, 0.28, "brushed"),
    # the detent strip's fixed part and the lead screw's nut (with its bracket and pins), named
    # apart from the carriage's frame that holds them: "Color by part" colours them as their own
    # parts, and hiding the frame keeps them (js/app/stage.js, KEEP_SHOWN)
    "steel_strip": ((0.55, 0.56, 0.58), 1.0, 0.28, "brushed"),
    "brass_nut": ((0.78, 0.58, 0.26), 1.0, 0.38, "brushed"),
    "brass_nut_pin": ((0.86, 0.64, 0.28), 1.0, 0.20, "brushed"),
    # the detent springs' strips: spring bronze (BADUR2026 sheet 4, 'Federbronze'), a coppery tone
    "bronze_spring": ((0.74, 0.47, 0.27), 1.0, 0.30, "brushed"),
    "enamel_white": ((0.85, 0.83, 0.76), 0.0, 0.30, None),
    # wax filling the engraved figures, as on engraved brass of the period: an aged lampblack
    # (#2B2620) and an aged vermilion (#8E3A2C), matte (the owner, 2026-12-03)
    "ink_black": ((0.024, 0.019, 0.015), 0.0, 0.8, None),
    "ink_red": ((0.27, 0.042, 0.025), 0.0, 0.8, None),
    "wood_dark": ((0.035, 0.022, 0.016), 0.0, 0.35, None),
    "oak": ((0.16, 0.085, 0.04), 0.0, 0.55, "oak"),
    "oak_handle": ((0.16, 0.085, 0.04), 0.0, 0.5, "oak"),   # the cranks' handles: a lighter oak than the board's (owner), not the casing's (A2-12)
    "oak_dark": ((0.045, 0.021, 0.01), 0.0, 0.9, "oak"),   # the board and blocks the machine stands on: dark and matte, so no sheen makes it look as light as the handles (owner)
}

# Textures repeat every UV_MM millimetres (box-projected UVs, see MeshBuilder.build).
UV_MM = 250.0
TEX_SIZE = {"brushed": 512, "oak": 1024}


def _periodic_noise(rng, n, stretch_u, scale, beta=1.0):
    """Seamless (periodic) noise, n x n, rows = v and columns = u, normalised to 0..1.

    White noise filtered in Fourier space with a 1/f^beta falloff above 1/scale cycles
    per tile; stretch_u > 1 makes features long along u (grain, brushing)."""
    import numpy as np

    fv = np.fft.fftfreq(n)[:, None] * n
    fu = np.fft.fftfreq(n)[None, :] * n
    f = np.sqrt((fu * stretch_u) ** 2 + fv ** 2)
    amp = 1.0 / np.maximum(f, 1.0) ** beta * np.exp(-((f / scale) ** 2))
    amp[0, 0] = 0.0
    w = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * amp).real
    w -= w.min()
    return w / max(w.max(), 1e-9)


def _image(name, rgb, non_color):
    """Blender image from an (n, n, 3) array of linear values (rows = v, bottom row first)."""
    import numpy as np

    n = rgb.shape[0]
    img = bpy.data.images.new(name, n, n, alpha=False, float_buffer=False)
    # set the colour space first: changing it regenerates (blanks) a generated image
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    c = np.clip(rgb, 0.0, 1.0)
    if not non_color:  # pixels of an sRGB byte image are sRGB-encoded
        c = np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
    px = np.ones((n, n, 4), np.float32)
    px[..., :3] = c
    img.pixels.foreach_set(px.ravel())
    return img


def _texture_images(name, kind, rgb, metallic, rough):
    """(base colour image or None, ORM image: G = roughness, B = metallic) for a material.

    Generated with a fixed seed, so rebuilds give the same .glb."""
    import numpy as np

    rng = np.random.default_rng(sum(map(ord, name)))
    n = TEX_SIZE[kind]
    if kind == "brushed":
        streak = _periodic_noise(rng, n, 40.0, n / 3)        # fine brushing along u
        patch = _periodic_noise(rng, n, 2.0, 12.0)           # soft wear patches
        r = rough * (0.82 + 0.28 * streak + 0.18 * (patch - 0.5))
        color = None
    else:  # oak: long, gently wandering growth rings, open pores, a little figure
        v = np.arange(n)[:, None] / n
        warp = _periodic_noise(rng, n, 1.5, 3.0) - 0.5
        jitter = _periodic_noise(rng, n, 6.0, 40.0) - 0.5
        rings = 0.5 + 0.5 * np.sin(2 * np.pi * (22.0 * v + 1.4 * warp + 0.25 * jitter))
        late = rings ** 4                                     # narrow dark latewood bands
        pores = _periodic_noise(rng, n, 30.0, n / 4)
        pores = np.clip((pores - 0.6) * 4.0, 0.0, 1.0)       # sparse dark streaks
        figure = _periodic_noise(rng, n, 3.0, 10.0)
        t = np.clip(0.4 * late + 0.3 * pores + 0.45 * (figure - 0.5) + 0.2, 0.0, 1.0)[..., None]
        base = np.array(rgb)
        light, dark = base * 1.3, base * 0.6
        color = light * (1 - t) + dark * t
        r = rough * (0.85 + 0.35 * pores + 0.1 * late)
    orm = np.stack([np.ones_like(r), r, np.full_like(r, metallic)], -1)
    img_c = _image(f"{name}_color", color, False) if color is not None else None
    return img_c, _image(f"{name}_orm", orm, True)


def material(name):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    rgb, metallic, rough, kind = MATERIALS[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    mat.diffuse_color = (*rgb, 1.0)
    if kind:
        img_c, img_orm = _texture_images(name, kind, rgb, metallic, rough)
        orm = nodes.new("ShaderNodeTexImage")
        orm.image = img_orm
        sep = nodes.new("ShaderNodeSeparateColor")
        links.new(orm.outputs["Color"], sep.inputs["Color"])
        links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
        if img_c:
            col = nodes.new("ShaderNodeTexImage")
            col.image = img_c
            links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def is_textured(name):
    return MATERIALS[name][3] is not None


# glTF export settings shared by the build scripts: textures as JPEG.
EXPORT_IMAGES = dict(export_image_format="JPEG", export_image_quality=88)


# --- mesh building -------------------------------------------------------------------

# Plane mappings for 2D profiles (u, w) and the extrusion axis.
# "XZ": profile in the X-Z plane, extruded along +Y (shafts running front to back).
# "XY": profile in the X-Y plane, extruded along +Z (vertical shafts).
def _map(plane, u, w, t):
    if plane == "XZ":
        return (u, t, w)
    if plane == "XY":
        return (u, w, t)
    if plane == "YZ":
        return (t, u, w)
    raise ValueError(plane)


def _signed_area(poly):
    a = 0.0
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % len(poly)]
        a += x0 * y1 - x1 * y0
    return a / 2.0


class MeshBuilder:
    """Accumulates polygons (mm, in the node's local frame) with material slots."""

    def __init__(self):
        self.verts = []
        self.faces = []
        self.mat_idx = []
        self.smooth = []
        self.mats = []
        self.cyl_uv = {}

    def cylinder_uvs(self, mat, origin, axis, radius):
        """Map the faces of material `mat` round an axis (origin and direction, mm) rather than
        by box projection: u along the axis, v round it (a turned part's grain runs along it).
        v is the angle times a reference radius chosen so a full turn holds a whole number of
        texture repeats (at least one), which hides the seam: for a part much smaller round than
        a texture repeat (UV_MM), one repeat fills the turn, so its grain is finer than on a
        board (the handles: r about 10, the grain about 4x finer)."""
        self.cyl_uv[mat] = (origin, axis, radius)

    def _mat(self, name):
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def prism(self, poly, plane, t0, t1, mat, smooth=False, offset=(0.0, 0.0, 0.0), fan=None):
        """Extrude a closed 2D polygon from t0 to t1 along the plane's normal axis. fan: a point
        (u, w) from which every vertex is seen (a star-shaped outline): the caps are then fans of
        triangles from it, not one polygon, whose triangulation can leave long slivers."""
        if _signed_area(poly) < 0:
            poly = list(reversed(poly))
        mi = self._mat(mat)
        n = len(poly)
        base = len(self.verts)
        ox, oy, oz = offset
        for t in (t0, t1):
            for u, w in poly:
                x, y, z = _map(plane, u, w, t)
                self.verts.append((x + ox, y + oy, z + oz))
        # Orientation: for XZ the extrusion axis +Y gives a left-handed (u,w,t) frame.
        flip = plane == "XZ"
        cap0 = list(range(base, base + n))
        cap1 = list(range(base + n, base + 2 * n))
        if fan is not None:
            centres = []
            for t in (t0, t1):
                x, y, z = _map(plane, fan[0], fan[1], t)
                centres.append(len(self.verts))
                self.verts.append((x + ox, y + oy, z + oz))
            for i in range(n):
                j = (i + 1) % n
                f0, f1 = [cap0[i], cap0[j], centres[0]], [cap1[i], cap1[j], centres[1]]
                if flip:   # wound as the polygon caps below
                    self._add(f0, mi, False)
                    self._add(list(reversed(f1)), mi, False)
                else:
                    self._add(list(reversed(f0)), mi, False)
                    self._add(f1, mi, False)
        elif flip:
            self._add(cap0, mi, False)
            self._add(list(reversed(cap1)), mi, False)
        else:
            self._add(list(reversed(cap0)), mi, False)
            self._add(cap1, mi, False)
        for i in range(n):
            a, b = base + i, base + (i + 1) % n
            c, d = b + n, a + n
            self._add([a, d, c, b] if flip else [a, b, c, d], mi, smooth)

    def prism_holes(self, rim, holes, plane, t0, t1, mat, offset=(0.0, 0.0, 0.0), islands=()):
        """Extrude a plate: the closed outline `rim` with the closed outlines `holes` cut out,
        from t0 to t1 along the plane's normal axis. The faces are triangulated with Blender's
        polygon filler, which takes the holes as loops inside the rim."""
        from mathutils import Vector
        from mathutils.geometry import tessellate_polygon

        rim = rim if _signed_area(rim) > 0 else list(reversed(rim))
        holes = [h if _signed_area(h) < 0 else list(reversed(h)) for h in holes]
        # islands: solid again inside a hole (the inside of a 0 cut into a plate), walls facing out
        islands = [h if _signed_area(h) > 0 else list(reversed(h)) for h in islands]
        loops = [rim] + holes + islands
        pts = [p for lp in loops for p in lp]
        tris = tessellate_polygon([[Vector((u, w, 0.0)) for u, w in lp] for lp in loops])
        mi = self._mat(mat)
        n = len(pts)
        base = len(self.verts)
        ox, oy, oz = offset
        for t in (t0, t1):
            for u, w in pts:
                x, y, z = _map(plane, u, w, t)
                self.verts.append((x + ox, y + oy, z + oz))
        flip = plane == "XZ"
        for a, b, c in tris:
            if _signed_area([pts[a], pts[b], pts[c]]) < 0:
                b, c = c, b
            top = [base + n + a, base + n + b, base + n + c]
            bottom = [base + c, base + b, base + a]
            self._add(list(reversed(top)) if flip else top, mi, False)
            self._add(list(reversed(bottom)) if flip else bottom, mi, False)
        start = 0
        for lp in loops:
            m = len(lp)
            for i in range(m):
                a, b = base + start + i, base + start + (i + 1) % m
                c, d = b + n, a + n
                self._add([a, d, c, b] if flip else [a, b, c, d], mi, False)
            start += m

    def polygon(self, pts, normal, mat):
        """A flat face, convex or not, from 3D points in one plane, facing `normal` (its winding
        is set from it); triangulated with Blender's polygon filler."""
        from mathutils import Vector
        from mathutils.geometry import tessellate_polygon

        n = Vector(normal).normalized()
        ref = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
        u = n.cross(ref).normalized()
        w = n.cross(u)
        flat = [Vector((Vector(p).dot(u), Vector(p).dot(w), 0.0)) for p in pts]
        mi = self._mat(mat)
        base = len(self.verts)
        self.verts.extend(tuple(p) for p in pts)
        for a, b, c in tessellate_polygon([flat]):
            pa, pb, pc = (Vector(pts[i]) for i in (a, b, c))
            if (pb - pa).cross(pc - pa).dot(n) < 0:
                b, c = c, b
            self._add([base + a, base + b, base + c], mi, False)

    def flat_fill(self, outer, holes, z, mat):
        """A flat face at height z facing +Z: the loops `outer` (each filled) with `holes` cut out
        of them, triangulated with Blender's polygon filler."""
        from mathutils.geometry import tessellate_polygon

        loops = list(outer) + list(holes)
        pts = [p for lp in loops for p in lp]
        tris = tessellate_polygon([[Vector((u, w, 0.0)) for u, w in lp] for lp in loops])
        mi = self._mat(mat)
        base = len(self.verts)
        self.verts.extend((u, w, z) for u, w in pts)
        for a, b, c in tris:
            if _signed_area([pts[a], pts[b], pts[c]]) < 0:
                b, c = c, b
            self._add([base + a, base + b, base + c], mi, False)

    def plate(self, pts, normal, thickness, mat):
        """A thin plate: the flat outline `pts` (3D, convex or not) and its copy `thickness`
        along `normal`, joined by its edges."""
        from mathutils import Vector

        n = Vector(normal).normalized()
        back = [tuple(Vector(p) + n * thickness) for p in pts]
        self.polygon(pts, tuple(-n), mat)
        self.polygon(back, tuple(n), mat)
        mi = self._mat(mat)
        m = len(pts)
        for i in range(m):
            a, b = Vector(pts[i]), Vector(pts[(i + 1) % m])
            quad = [tuple(a), tuple(b), tuple(Vector(back[(i + 1) % m])), tuple(Vector(back[i]))]
            # facing out of the plate: away from its middle
            mid = sum((Vector(p) for p in pts), Vector()) / m
            out = ((a + b) / 2 - mid)
            base = len(self.verts)
            self.verts.extend(quad)
            e = (b - a).cross(n)
            self._add([base, base + 1, base + 2, base + 3] if e.dot(out) >= 0 else [base + 3, base + 2, base + 1, base], mi, False)

    def _add(self, face, mi, smooth):
        self.faces.append(face)
        self.mat_idx.append(mi)
        self.smooth.append(smooth)

    def add_mesh_data(self, verts, faces, matrix, mat):
        """Append raw mesh data (e.g. a converted text glyph) transformed by matrix (mm)."""
        mi = self._mat(mat)
        base = len(self.verts)
        for v in verts:
            p = matrix @ Vector(v)
            self.verts.append((p.x, p.y, p.z))
        for f in faces:
            self._add([base + i for i in f], mi, False)

    def build(self, name, collection, location_mm=(0, 0, 0)):
        me = bpy.data.meshes.new(name)
        me.from_pydata([(x * MM, y * MM, z * MM) for x, y, z in self.verts], [], self.faces)
        me.update()
        for m in self.mats:
            me.materials.append(material(m))
        me.polygons.foreach_set("material_index", self.mat_idx)
        me.polygons.foreach_set("use_smooth", self.smooth)
        me.validate()
        if any(is_textured(m) for m in self.mats):
            _box_uvs(me)
            if self.cyl_uv:
                self._cylinder_uvs(me)
        if hasattr(me, "set_sharp_from_angle"):
            me.set_sharp_from_angle(angle=math.radians(40))
        obj = bpy.data.objects.new(name, me)
        obj.location = tuple(c * MM for c in location_mm)
        collection.objects.link(obj)
        return obj

    def _cylinder_uvs(self, me):
        """Overwrite the box-projected UVs of the faces whose material was mapped round an axis."""
        uv = me.uv_layers["UVMap"].data
        for poly in me.polygons:
            mname = self.mats[poly.material_index]
            if mname not in self.cyl_uv:
                continue
            origin, axis, radius = self.cyl_uv[mname]
            pts = [self.verts[me.loops[li].vertex_index] for li in poly.loop_indices]
            for li, (u, v) in zip(poly.loop_indices, _cyl_face_uvs(pts, origin, axis, radius)):
                uv[li].uv = (u, v)


def _cyl_face_uvs(pts, origin, axis, radius):
    """u, v (UV units) of one face's points (mm) mapped round an axis; see cylinder_uvs."""
    ax = Vector(axis).normalized()
    ref = Vector((1.0, 0.0, 0.0)) if abs(ax.x) < 0.9 else Vector((0.0, 1.0, 0.0))
    e1 = (ref - ax * ref.dot(ax)).normalized()
    e2 = ax.cross(e1)
    turns = max(1, round(2.0 * math.pi * radius / UV_MM))
    r_ref = turns * UV_MM / (2.0 * math.pi)
    o = Vector(origin)
    along, ang = [], []
    for q in pts:
        d = Vector(q) - o
        along.append(d.dot(ax))
        x, y = d.dot(e1), d.dot(e2)
        ang.append(math.atan2(y, x) if x * x + y * y > 1e-8 else None)
    known = [a for a in ang if a is not None]
    if not known:
        known = [0.0]
    base = known[0]
    # unwrap round the face's first known angle, so a face across the seam does not span the turn
    unwrapped = [base + math.remainder(a - base, 2.0 * math.pi) for a in known]
    mean = sum(unwrapped) / len(unwrapped)
    it = iter(unwrapped)
    out = []
    for a, t in zip(ang, along):
        a2 = next(it) if a is not None else mean            # a point on the axis takes its face's angle
        out.append((t / UV_MM, a2 * r_ref / UV_MM))
    return out


def _box_uvs(me):
    """Box-projected UVs (1 unit = UV_MM): each face uses the plane across its normal's
    largest axis, with u along X where it can (grain and brushing run along the machine)."""
    import numpy as np

    n = len(me.polygons)
    nrm = np.empty(n * 3, np.float32)
    me.polygons.foreach_get("normal", nrm)
    axis = np.abs(nrm.reshape(n, 3)).argmax(1)
    loop_start = np.empty(n, np.int64)
    loop_total = np.empty(n, np.int64)
    me.polygons.foreach_get("loop_start", loop_start)
    me.polygons.foreach_get("loop_total", loop_total)
    lv = np.empty(len(me.loops), np.int64)
    me.loops.foreach_get("vertex_index", lv)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) / (UV_MM * MM)
    loop_axis = np.repeat(axis, loop_total)
    p = co[lv]
    u = np.where(loop_axis == 0, p[:, 1], p[:, 0])
    v = np.where(loop_axis == 2, p[:, 1], p[:, 2])
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", np.stack([u, v], 1).ravel().astype(np.float32))


def empty(name, collection, location_mm=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    obj.location = tuple(c * MM for c in location_mm)
    collection.objects.link(obj)
    return obj


def parent(child, par):
    """Parent keeping the child's world position (build-time objects are unrotated).

    The child's location becomes relative to the parent and no parent-inverse matrix
    is used, so the glTF local transforms stay clean and easy to animate."""
    child.parent = par
    child.matrix_parent_inverse.identity()
    child.location = child.location - par.location


_FONTS = {}


def _font(path):
    """A font loaded once (None: Blender's built-in one)."""
    if path is None:
        return None
    if path not in _FONTS:
        _FONTS[path] = bpy.data.fonts.load(path)
    return _FONTS[path]


def glyph_loops(text, size_mm, font_path=None, tol_mm=0.02, _raw=False):
    """The outline loops of a centred text string (mm, in its plane), as [(loop, is_counter)]: a
    counter is a loop inside another (the hole in a 0). With the built-in font centred as
    glyph_mesh centres it; with a font of old-style figures, on the small figures' middle."""
    curve = bpy.data.curves.new("glyph_tmp", "FONT")
    curve.body = text
    if font_path:
        curve.font = _font(font_path)
    curve.size = size_mm
    curve.fill_mode = "NONE"
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.resolution_u = 3 if font_path is None else 2
    obj = bpy.data.objects.new("glyph_tmp", curve)
    bpy.context.scene.collection.objects.link(obj)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    pts = [(v.co.x, v.co.y) for v in me.vertices]
    nb = {}
    for e in me.edges:
        a, b = e.vertices
        nb.setdefault(a, []).append(b)
        nb.setdefault(b, []).append(a)
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(curve)
    bpy.data.meshes.remove(me)
    seen, loops = set(), []
    for start in nb:
        if start in seen:
            continue
        loop, prev, cur = [start], None, start
        seen.add(start)
        while True:
            nxt = [q for q in nb[cur] if q != prev and q not in seen]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
            seen.add(cur)
            loop.append(cur)
        if len(loop) >= 3:
            lp = [pts[i] for i in loop]
            if font_path:
                from .svgplate import _simplify
                lp = _simplify(lp, tol_mm)
            if len(lp) >= 3:
                loops.append(lp)

    def inside(pt, lp):
        x, y, c = pt[0], pt[1], False
        for i in range(len(lp)):
            (x0, y0), (x1, y1) = lp[i], lp[i - 1]
            if (y0 > y) != (y1 > y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0):
                c = not c
        return c
    if font_path and not _raw and loops:
        # an old-style figure: centred on its own visible middle, so that a row or circle of
        # figures lines up on one centre line (the owner, 2026-12-03); the font's line would leave
        # them low, and its baseline would set the rising 6, 8 above the falling 3, 4, 5
        ys = [q[1] for lp in loops for q in lp]
        dy = -(min(ys) + max(ys)) / 2.0
        loops = [[(x, y + dy) for x, y in lp] for lp in loops]
    return [(lp, sum(inside(lp[0], o) for o in loops if o is not lp) % 2 == 1) for lp in loops]


def glyph_mesh(text, size_mm, depth_mm, font_path=None):
    """Mesh data (verts in mm, faces) of a centred, extruded text string, facing +Z."""
    curve = bpy.data.curves.new("glyph_tmp", "FONT")
    curve.body = text
    if font_path:
        curve.font = _font(font_path)
    curve.size = size_mm
    curve.extrude = depth_mm / 2.0
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.resolution_u = 3 if font_path is None else 2
    obj = bpy.data.objects.new("glyph_tmp", curve)
    bpy.context.scene.collection.objects.link(obj)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    verts = [tuple(v.co) for v in me.vertices]
    faces = [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(curve)
    bpy.data.meshes.remove(me)
    return verts, faces


def frame_matrix(origin, x_axis, y_axis):
    """4x4 matrix mapping local X/Y/Z (Z = X x Y) to the given axes at origin (mm)."""
    x = Vector(x_axis).normalized()
    y = Vector(y_axis).normalized()
    z = x.cross(y)
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2], m[i][3] = x[i], y[i], z[i], origin[i]
    return m


def gltf_point(p_mm):
    """Blender-local point (mm) -> glTF-local point (m, Y-up)."""
    x, y, z = p_mm
    return [x * MM, z * MM, -y * MM]


def zone(mb, start, key, pad=0.3):
    """A named part of a node's mesh, for its hover label: the box (node-local mm, padded) round
    the vertices added to mb since start (mb.verts length then)."""
    vs = mb.verts[start:]
    lo = tuple(min(v[i] for v in vs) - pad for i in range(3))
    hi = tuple(max(v[i] for v in vs) + pad for i in range(3))
    return (key, lo, hi)


def set_zones(obj, zones):
    """Named parts of a node (zone() boxes, the first that holds a point wins): extras zone_keys
    (comma-separated message keys) and zone_boxes (6 glTF-local numbers each, min then max)."""
    keys, flat = [], []
    for key, lo, hi in zones:
        a, b = gltf_point(lo), gltf_point(hi)
        keys.append(key)
        flat += [min(a[i], b[i]) for i in range(3)] + [max(a[i], b[i]) for i in range(3)]
    obj["zone_keys"] = ",".join(keys)
    obj["zone_boxes"] = flat


def set_anchors(obj, key, points_mm):
    """Store points (node-local, Blender mm) as a flat glTF-local list in extras[key].

    Acceptance tests use anchors to identify features (which glyph is which digit,
    where the gear plane is) without re-deriving the build geometry."""
    flat = []
    for p in points_mm:
        flat += gltf_point(p)
    obj[key] = flat


def set_labels(obj, label_en, label_de):
    """Hover/callout names in English and German (glTF extras), for parts without motion too."""
    obj["label_en"] = label_en
    obj["label_de"] = label_de


def set_explode(obj, offset_mm):
    """Exploded-view offset (Blender mm, in the parent's frame) as glTF-frame mm in extras."""
    x, y, z = offset_mm
    obj["explode"] = [x, z, -y]


def set_motion(obj, motion, axis_blender, label_en, label_de, unit="deg"):
    """Record how the web code animates this node (glTF extras, axis in glTF Y-up)."""
    bx, by, bz = axis_blender
    obj["motion"] = motion
    obj["axis"] = [bx, bz, -by]  # Blender (x, y, z) -> glTF (x, z, -y)
    obj["unit"] = unit
    obj["label_en"] = label_en
    obj["label_de"] = label_de
