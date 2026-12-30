"""Werkzeugkasten für die Kino-Welt in Blender: Formen, Material, Licht, Bewegung.

Alles besteht aus festen Teilen, die nur verschoben und gedreht werden. Darum kann sich nichts verbiegen oder verknoten.
Einheiten in Metern, Z ist oben, Figuren schauen nach -Y.
"""
import math
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector, noise

WURZEL = Path(__file__).resolve().parent.parent
SCHRIFT = WURZEL / "bibliothek/schriften"
V = Vector


# ---------- Rechnen ----------
def klemme(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def sanft(x):
    x = klemme(x)
    return x * x * (3 - 2 * x)


def raus(x, p=3):
    return 1 - (1 - klemme(x)) ** p


def rein(x, p=3):
    return klemme(x) ** p


def feder(x, wucht=1.5):
    """Kommt mit leichtem Überschwung an."""
    x = klemme(x) - 1
    return x * x * ((wucht + 1) * x + wucht) + 1


def mische(a, b, u):
    return a + (b - a) * u


def stufe(t, a, dauer, art=sanft):
    return art((t - a) / dauer) if dauer > 0 else float(t >= a)


def rausche(t, s=0.0):
    return noise.noise(V((t, s * 7.13 + .37, s * 3.1)))


def spur(t, *punkte):
    """Wert zur Zeit t. Punkte: (zeit, wert[, übergangsart]). Zwischen zwei Punkten wird mit der Art des zweiten überblendet."""
    if t <= punkte[0][0]:
        return punkte[0][1]
    for p, q in zip(punkte, punkte[1:]):
        if t < q[0]:
            u = (q[2] if len(q) > 2 else sanft)((t - p[0]) / (q[0] - p[0]))
            a, b = p[1], q[1]
            return tuple(mische(x, y, u) for x, y in zip(a, b)) if isinstance(a, (tuple, list, Vector)) else mische(a, b, u)
    return punkte[-1][1]


# ---------- Material ----------
_stoffe = {}


def farbe(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (a,)


def stoff(name, hexwert="#808080", rau=.55, metall=0.0, glut=0.0, haut=0.0, korn=.0, lack=0.0, glas=False, korngroesse=60, glutfarbe=None, spiegel=None):
    if name in _stoffe:
        return _stoffe[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = farbe(hexwert)
    b.inputs["Roughness"].default_value = rau
    b.inputs["Metallic"].default_value = metall
    b.inputs["Coat Weight"].default_value = lack
    b.inputs["Coat Roughness"].default_value = .12
    if spiegel is not None:
        b.inputs["Specular IOR Level"].default_value = spiegel
    if glut:
        b.inputs["Emission Color"].default_value = farbe(glutfarbe or hexwert)
        b.inputs["Emission Strength"].default_value = glut
    if haut:
        b.inputs["Subsurface Weight"].default_value = haut
        b.inputs["Subsurface Radius"].default_value = (.06, .025, .012)
        b.inputs["Subsurface Scale"].default_value = .35
    if korn:
        k, h, u = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeBump"), n.new("ShaderNodeTexCoord")
        k.inputs["Scale"].default_value = korngroesse
        k.inputs["Detail"].default_value = 3
        h.inputs["Strength"].default_value = korn
        h.inputs["Distance"].default_value = .01
        l.new(u.outputs["Object"], k.inputs["Vector"])
        l.new(k.outputs["Fac"], h.inputs["Height"])
        l.new(h.outputs["Normal"], b.inputs["Normal"])
    if glas:
        b.inputs["Transmission Weight"].default_value = 1
        b.inputs["Alpha"].default_value = .18
        m.surface_render_method = "BLENDED"
    _stoffe[name] = m
    return m


def lichtkegel_stoff(name, hexwert, kraft):
    """Sichtbarer Lichtstrahl ohne Rauschen: durchsichtig, oben hell, unten weich weg."""
    if name in _stoffe:
        return _stoffe[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.surface_render_method = "BLENDED"
    m.use_backface_culling = False
    n, l = m.node_tree.nodes, m.node_tree.links
    n.clear()
    aus, add = n.new("ShaderNodeOutputMaterial"), n.new("ShaderNodeAddShader")
    e, tr = n.new("ShaderNodeEmission"), n.new("ShaderNodeBsdfTransparent")
    uv, sep = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ")
    rand = n.new("ShaderNodeLayerWeight")
    rand.inputs["Blend"].default_value = .35
    inv, pot, mal, mal2 = (n.new("ShaderNodeMath") for _ in range(4))
    inv.operation, pot.operation, mal.operation, mal2.operation = "SUBTRACT", "POWER", "MULTIPLY", "MULTIPLY"
    inv.inputs[0].default_value = 1
    e.inputs["Color"].default_value = farbe(hexwert)
    l.new(uv.outputs["Generated"], sep.inputs[0])
    l.new(sep.outputs["Z"], pot.inputs[0])
    pot.inputs[1].default_value = 2.2
    l.new(rand.outputs["Facing"], inv.inputs[1])
    l.new(inv.outputs[0], mal.inputs[0])
    l.new(pot.outputs[0], mal.inputs[1])
    l.new(mal.outputs[0], mal2.inputs[0])
    mal2.inputs[1].default_value = kraft
    l.new(mal2.outputs[0], e.inputs["Strength"])
    l.new(e.outputs[0], add.inputs[0])
    l.new(tr.outputs[0], add.inputs[1])
    l.new(add.outputs[0], aus.inputs[0])
    _stoffe[name] = m
    return m


# ---------- Formen ----------
def objekt(name, mesh, mat=None, eltern=None, ort=None, glatt=True):
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    if mat:
        for x in mat if isinstance(mat, (list, tuple)) else [mat]:
            mesh.materials.append(x)
    if eltern:
        o.parent = eltern
    if ort is not None:
        o.location = ort
    if glatt and hasattr(mesh, "shade_smooth"):
        mesh.shade_smooth()
    o.rotation_mode = "QUATERNION"
    return o


def leer(name, ort=(0, 0, 0), eltern=None):
    return objekt(name, None, None, eltern, ort)


def netz(name, punkte, flaechen):
    m = bpy.data.meshes.new(name)
    m.from_pydata([tuple(p) for p in punkte], [], flaechen)
    m.validate()
    m.update()
    return m


def loft(name, ringe, n=36):
    """Glatter Körper aus Ringen: (z, rx, ry[, eckig, cx, cy]). eckig 2 = rund, 4+ = kantiger."""
    p, f = [], []
    for r in ringe:
        z, rx, ry, e, cx, cy = (*r, *(2, 0, 0)[len(r) - 3:]) if len(r) < 6 else r
        for i in range(n):
            a = 2 * math.pi * i / n
            c, s = math.cos(a), math.sin(a)
            p.append((cx + rx * math.copysign(abs(c) ** (2 / e), c), cy + ry * math.copysign(abs(s) ** (2 / e), s), z))
    for k in range(len(ringe) - 1):
        for i in range(n):
            j = (i + 1) % n
            f.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    f.append(tuple(reversed(range(n))))
    f.append(tuple((len(ringe) - 1) * n + i for i in range(n)))
    return netz(name, p, f)


def kapsel(name, lang, r1, r2=None, n=24, k=7, flach=1.0):
    """Rundes Glied von 0 bis -lang entlang Z."""
    r2 = r1 if r2 is None else r2
    ringe = [(r1 * math.sin(a), r1 * math.cos(a), r1 * math.cos(a) * flach) for a in np.linspace(math.pi / 2 * .985, 0, k)]
    ringe += [(-lang - r2 * math.sin(a), r2 * math.cos(a), r2 * math.cos(a) * flach) for a in np.linspace(0, math.pi / 2 * .985, k)]
    return loft(name, list(reversed(ringe)), n)


def kugel(name, rx, ry=None, rz=None, n=32, k=20):
    ry, rz = rx if ry is None else ry, rx if rz is None else rz
    return loft(name, [(-rz * math.cos(a), rx * math.sin(a), ry * math.sin(a)) for a in np.linspace(.03, math.pi - .03, k)], n)


def kiste(name, x, y, z, fase=.02, stufen=3, unten=False):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(x, y, z), verts=bm.verts)
    if unten:
        bmesh.ops.translate(bm, vec=(0, 0, z / 2), verts=bm.verts)
    if fase:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(fase, min(x, y, z) * .49), segments=stufen, profile=.5, affect="EDGES")
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    return m


def rohr(name, punkte, radius, mat=None, eltern=None, glatt=True):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions = "3D"
    c.bevel_depth = radius
    c.bevel_resolution = 5
    c.resolution_u = 14
    c.use_fill_caps = True
    s = c.splines.new("NURBS" if glatt else "POLY")
    s.points.add(len(punkte) - 1)
    for q, p in zip(s.points, punkte):
        q.co = (*p, 1)
    if glatt:
        s.use_endpoint_u = True
        s.order_u = 4
    o = objekt(name, c, mat, eltern, glatt=False)
    return o


def schrift(name, text, groesse, mat, ort=(0, 0, 0), dreh=(math.pi / 2, 0, 0), eltern=None, tief=.0, datei="Poppins-ExtraBold.ttf", links=False, fase=0.0):
    c = bpy.data.curves.new(name, "FONT")
    c.body = text
    c.size = groesse
    c.align_x = "LEFT" if links else "CENTER"
    c.align_y = "CENTER"
    c.extrude = tief
    c.bevel_depth = fase
    c.font = next((f for f in bpy.data.fonts if Path(f.filepath).name == datei), None) or bpy.data.fonts.load(str(SCHRIFT / datei))
    o = objekt(name, c, mat, eltern, ort, glatt=False)
    o.rotation_quaternion = Matrix.Rotation(dreh[2], 3, "Z").to_quaternion() @ Matrix.Rotation(dreh[1], 3, "Y").to_quaternion() @ Matrix.Rotation(dreh[0], 3, "X").to_quaternion()
    return o


def verschmelze(name, teile, mat, koernung=.008, glaetten=6, eltern=None):
    """Verschmilzt mehrere Körper zu einem glatten Stück wie Knete."""
    bm = bmesh.new()
    for m, mx in teile:
        k = m.copy()
        k.transform(mx)
        bm.from_mesh(k)
        bpy.data.meshes.remove(k)
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    o = objekt(name, m, mat)
    r = o.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", koernung, True
    s = o.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = .6, glaetten
    fertig = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    o = objekt(name, fertig, None, eltern)
    return o


# ---------- Licht ----------
def flaeche(name, ort, ziel, kraft, groesse, hexwert="#ffffff", hoch=None, schatten=True):
    d = bpy.data.lights.new(name, "AREA")
    d.energy, d.size, d.color = kraft, groesse, farbe(hexwert)[:3]
    if hoch:
        d.shape, d.size_y = "RECTANGLE", hoch
    d.use_shadow = schatten
    o = objekt(name, d, ort=ort)
    o.rotation_quaternion = (V(ziel) - V(ort)).to_track_quat("-Z", "Y")
    return o


def spot(name, ort, ziel, kraft, winkel, hexwert="#ffffff", weich=.4, radius=.15):
    d = bpy.data.lights.new(name, "SPOT")
    d.energy, d.color, d.spot_size, d.spot_blend, d.shadow_soft_size = kraft, farbe(hexwert)[:3], math.radians(winkel), weich, radius
    o = objekt(name, d, ort=ort)
    o.rotation_quaternion = (V(ziel) - V(ort)).to_track_quat("-Z", "Y")
    return o


def punkt(name, ort, kraft, hexwert="#ffffff", radius=.1, schatten=True, eltern=None):
    d = bpy.data.lights.new(name, "POINT")
    d.energy, d.color, d.shadow_soft_size, d.use_shadow = kraft, farbe(hexwert)[:3], radius, schatten
    return objekt(name, d, ort=ort, eltern=eltern)


def strahl(name, ort, ziel, r_oben, r_unten, hexwert, kraft):
    """Sichtbarer Scheinwerferkegel."""
    d = V(ziel) - V(ort)
    m = loft(name, [(-d.length, r_unten, r_unten), (0, r_oben, r_oben)], 48)
    bm = bmesh.new()
    bm.from_mesh(m)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4], context="FACES_ONLY")
    bm.to_mesh(m)
    bm.free()
    o = objekt(name, m, lichtkegel_stoff("strahl_" + hexwert + str(kraft), hexwert, kraft), ort=ort)
    o.rotation_quaternion = d.to_track_quat("-Z", "Y")
    o.visible_shadow = False
    return o


def himmel(unten, oben, kraft=1.0):
    w = bpy.data.worlds.new("Himmel")
    bpy.context.scene.world = w
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    tc, sep, r = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeValToRGB")
    l.new(tc.outputs["Generated"], sep.inputs[0])
    l.new(sep.outputs["Z"], r.inputs[0])
    r.color_ramp.elements[0].position, r.color_ramp.elements[0].color = 0.0, farbe(unten)
    r.color_ramp.elements[1].position, r.color_ramp.elements[1].color = .55, farbe(oben)
    l.new(r.outputs[0], n["Background"].inputs[0])
    n["Background"].inputs[1].default_value = kraft
    return w


# ---------- Bewegung ----------
class Bahn:
    """Sammelt für jedes Bild Ort, Drehung und Werte und schreibt sie am Schluss als Animation."""

    def __init__(self):
        self.lage, self.werte, self.sicht = {}, {}, {}
        self.stumm = False  # stumm: nur rechnen, nichts merken

    def setze(self, o, b, mx):
        if not self.stumm:
            self.lage.setdefault(o.name, (o, []))[1].append((b, mx.copy()))

    def wert(self, ding, pfad, b, w, index=-1):
        if not self.stumm:
            self.werte.setdefault((ding.as_pointer(), 0, pfad, index), (ding, []))[1].append((b, float(w)))

    def zeige(self, o, b, ja):
        if not self.stumm:
            self.sicht.setdefault(o.name, (o, []))[1].append((b, not ja))

    @staticmethod
    def _kurve(ding, pfad, index, zeiten, werte, art="LINEAR"):
        ding.keyframe_insert(pfad, index=index, frame=zeiten[0]) if index >= 0 else ding.keyframe_insert(pfad, frame=zeiten[0])
        ad = ding.animation_data
        fk = next((f for f in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves if f.data_path == pfad and (index < 0 or f.array_index == index)), None)
        if fk is None:
            raise RuntimeError(f'Keine Kurve für {ding} {pfad}: {[f.data_path for f in ad.action.fcurves]}')
        fk.keyframe_points.clear()
        fk.keyframe_points.add(len(zeiten))
        k = np.empty(len(zeiten) * 2, np.float32)
        k[0::2], k[1::2] = zeiten, werte
        fk.keyframe_points.foreach_set("co", k)
        fk.keyframe_points.foreach_set("interpolation", [{"CONSTANT": 0, "LINEAR": 1}[art]] * len(zeiten))
        fk.update()

    def schreibe(self):
        for o, liste in self.lage.values():
            z = [b for b, _ in liste]
            ort, dreh, gross, vor = [], [], [], None
            for _, m in liste:
                p, q, s = m.decompose()
                if vor and vor.dot(q) < 0:
                    q.negate()
                vor = q
                ort.append(p), dreh.append(q), gross.append(s)
            o.rotation_mode = "QUATERNION"
            for pfad, w, n in (("location", ort, 3), ("rotation_quaternion", dreh, 4), ("scale", gross, 3)):
                w = np.array([tuple(x) for x in w])
                if np.ptp(w, 0).max() < 1e-6:
                    setattr(o, pfad, w[0])
                else:
                    for i in range(n):
                        self._kurve(o, pfad, i, z, w[:, i])
        for ding, liste in self.werte.items():
            (_, _, pfad, i), (d, l) = ding, liste
            w = np.array([x for _, x in l])
            self._kurve(d, pfad, i, [b for b, _ in l], w)
        for o, liste in self.sicht.values():
            z, w = [b for b, _ in liste], [float(x) for _, x in liste]
            if min(w) == max(w):
                o.hide_render = bool(w[0])
            else:
                self._kurve(o, "hide_render", -1, z, w, "CONSTANT")


def lage(ort=(0, 0, 0), dreh=(0, 0, 0), gross=1.0):
    """Matrix aus Ort, Drehung (x nicken, y kippen, z drehen, in Radiant) und Grösse."""
    s = gross if isinstance(gross, (tuple, list)) else (gross,) * 3
    return Matrix.Translation(ort) @ Matrix.Rotation(dreh[2], 4, "Z") @ Matrix.Rotation(dreh[1], 4, "Y") @ Matrix.Rotation(dreh[0], 4, "X") @ Matrix.Diagonal((*s, 1))
