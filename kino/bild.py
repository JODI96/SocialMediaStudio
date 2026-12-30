"""Bildqualität: Renderer, Unschärfe, Bewegungsunschärfe, Glühen, Farblook, Kamera."""
import math

import bpy
from mathutils import Matrix, Vector

from welt import V, farbe, objekt, rausche


def einrichten(breite=1080, hoehe=1920, proben=32, fps=24, wisch=.5, kontrast="AgX - Medium High Contrast", belichtung=0.0, glut=.22):
    s = bpy.context.scene
    r = s.render
    r.engine = "BLENDER_EEVEE_NEXT"
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = breite, hoehe, 100, fps
    r.use_motion_blur, r.motion_blur_shutter = wisch > 0, wisch
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 97
    r.use_persistent_data = True
    e = s.eevee
    e.taa_render_samples = proben
    e.use_shadows, e.shadow_ray_count, e.shadow_step_count = True, 2, 6
    e.shadow_pool_size = "1024"  # sonst fehlen und flackern Schatten in Szenen mit vielen Figuren
    e.use_raytracing = True
    e.ray_tracing_method = "SCREEN"
    e.ray_tracing_options.resolution_scale = "2"
    e.use_fast_gi, e.fast_gi_method = True, "GLOBAL_ILLUMINATION"
    e.fast_gi_distance = 0
    e.motion_blur_steps = 1
    s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = "AgX", kontrast, belichtung
    # Nachbearbeitung: Glühen der Lichter und feine Vignette
    s.use_nodes = True
    n, l = s.node_tree.nodes, s.node_tree.links
    n.clear()
    ein, aus = n.new("CompositorNodeRLayers"), n.new("CompositorNodeComposite")
    g = n.new("CompositorNodeGlare")
    g.glare_type, g.quality = "BLOOM", "MEDIUM"
    for name, w in (("Threshold", 1.1), ("Strength", glut), ("Size", .55), ("Saturation", 1.0)):
        if name in g.inputs:
            g.inputs[name].default_value = w
    l.new(ein.outputs["Image"], g.inputs["Image"])
    l.new(g.outputs["Image"], aus.inputs["Image"])
    r.compositor_device = "GPU"


class Kamera:
    def __init__(self, bahn, mm=35):
        d = bpy.data.cameras.new("Kamera")
        d.sensor_fit, d.sensor_height, d.sensor_width = "VERTICAL", 36, 24
        d.clip_start, d.clip_end, d.lens = .02, 900, mm
        d.dof.use_dof, d.dof.aperture_blades = True, 0
        self.d, self.o, self.bahn = d, objekt("Kamera", d), bahn
        bpy.context.scene.camera = self.o

    def stelle(self, b, t, von, nach, mm=35, blende=4.0, scharf=None, rolle=0.0, hand=1.0, beben=0.0):
        """scharf = Punkt, auf den scharf gestellt wird. hand = Stärke der lebendigen Kamera, beben = Erschütterung."""
        von, nach = V(von), V(nach)
        weit = (nach - von).length
        von = von + V([rausche(t * .45, 60 + i) * .010 * hand * max(1, weit * .35) + rausche(t * 13, 70 + i) * beben for i in range(3)])
        nach = nach + V([rausche(t * .5, 80 + i) * .012 * hand * max(1, weit * .3) + rausche(t * 15, 90 + i) * beben for i in range(3)])
        q = (nach - von).to_track_quat("-Z", "Y")
        self.bahn.setze(self.o, b, Matrix.Translation(von) @ q.to_matrix().to_4x4() @ Matrix.Rotation(rolle + rausche(t * .4, 99) * .004 * hand, 4, "Z"))
        self.bahn.wert(self.d, "lens", b, mm)
        self.bahn.wert(self.d, "dof.aperture_fstop", b, blende)
        self.bahn.wert(self.d, "dof.focus_distance", b, max(.05, (V(scharf) - von).length if scharf is not None else weit))
        self.von = von
