"""The wristband as worn, rendered by Blender (run by make_mockup.py, not by hand):

    blender -b --factory-startup --python mockup_blender.py -- <print.png> <samples> <out.png> <loop_mm> <facing_mm> <px_w> <px_h> [<out.png> <loop_mm> ...]

loop_mm    the length of one turn round the wrist once the band is closed
facing_mm  which point of the band (mm from the adhesive end) faces the camera

1 unit = 1 cm. The band is a spiral: it starts with the adhesive tab on top, goes once round, and everything after one turn
lies underneath its own beginning. The paper thickness is exaggerated (0.3 mm, real Tyvek is about 0.15) so the step shows.
The arm is a plain, slightly tapered form: a diagram, not a hand.
"""
import bpy, math, sys
from mathutils import Vector

L, WID, BLEED = 25.0, 2.5, .2                       # the band, cm; the print file carries the bleed all round
TH, PITCH = .03, .045                               # paper thickness and the distance between two layers
RATIO = .74                                         # wrist section: thickness / width
N = 4000

def perimeter(x, y): return math.pi * (3 * (x + y) - math.sqrt((3 * x + y) * (x + 3 * y)))
def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def lin(h):                                         # '#rrggbb' -> linear rgb
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v)

def mesh(name, verts, faces, uvs=None):
    m = bpy.data.meshes.new(name); m.from_pydata(verts, [], faces)
    for p in m.polygons: p.use_smooth = True
    if uvs:
        lay = m.uv_layers.new(name='uv')
        for p in m.polygons:
            for li, vi in zip(p.loop_indices, p.vertices): lay.data[li].uv = uvs[vi]
    m.update(); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); return o

def material(name, colour=None, image=None, rough=.85, spec=.15):
    m = bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in bsdf.inputs: bsdf.inputs['Specular IOR Level'].default_value = spec
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = image; t.extension = 'EXTEND'
        m.node_tree.links.new(t.outputs['Color'], bsdf.inputs['Base Color'])
    else:
        bsdf.inputs['Base Color'].default_value = (*colour, 1)
    return m

def aim(obj, at): obj.rotation_euler = (Vector(at) - obj.location).to_track_quat('-Z', 'Y').to_euler()

def render(tex, samples, out, C, facing, pw, ph):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    scene = bpy.context.scene
    # ---- the section of the wrist: an ellipse whose perimeter is the loop ----
    A = C / perimeter(1, RATIO); B = A * RATIO; table = [0.0]
    for i in range(N):
        t0, t1 = 2 * math.pi * i / N, 2 * math.pi * (i + 1) / N
        table.append(table[-1] + math.hypot(A * (math.cos(t1) - math.cos(t0)), B * (math.sin(t1) - math.sin(t0))))
    per = table[-1]
    def on_section(u):
        """point and outward normal at arc length u (from the +X end, counter-clockwise seen from above)"""
        u = u % per; lo, hi = 0, N
        while hi - lo > 1:
            m = (lo + hi) // 2
            if table[m] <= u: lo = m
            else: hi = m
        t = 2 * math.pi * (lo + (u - table[lo]) / (table[lo + 1] - table[lo])) / N
        n = Vector((math.cos(t) / A, math.sin(t) / B)); n.normalize()
        return Vector((A * math.cos(t), B * math.sin(t))), n
    front = .75 * per                               # the point that faces the camera (the camera sits at -Y)
    # ---- the band ----
    cols = int(round(L / .04)); verts = []; uvs = []; faces = []
    for i in range(cols + 1):
        s = L * i / cols; p, n = on_section(front + s - facing); q = p + n * (PITCH * (L - s) / C + TH / 2)
        u = (BLEED + s) / (L + 2 * BLEED)
        for z, v in ((-WID / 2, BLEED / (WID + 2 * BLEED)), (WID / 2, (BLEED + WID) / (WID + 2 * BLEED))):
            verts.append((q.x, q.y, z)); uvs.append((u, v))
    for i in range(cols): faces.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    band = mesh('band', verts, faces, uvs)
    band.data.materials.append(material('print', image=tex)); band.data.materials.append(material('paper', lin('#f3f3ec')))
    sol = band.modifiers.new('thickness', 'SOLIDIFY'); sol.thickness = TH; sol.offset = 0; sol.use_rim = True; sol.material_offset = 1; sol.material_offset_rim = 1
    # ---- the arm: the wrist section under the band, a little wider towards the hand and rounder towards the elbow ----
    seg = 128; rings = []; z = -13.0
    while z <= 10.01: rings.append(z); z += .25
    verts = []; faces = []
    for z in rings:
        if z > 1.6:    k = ease((z - 1.6) / 7.0); ka, kb = 1 + .16 * k, 1 - .05 * k
        elif z < -1.6: k = ease((-z - 1.6) / 10.0); ka, kb = 1 + .13 * k, 1 + .20 * k
        else: ka = kb = 1.0
        for j in range(seg):
            t = 2 * math.pi * j / seg; verts.append(((A - .012) * ka * math.cos(t), (B - .012) * kb * math.sin(t), z))
    for r in range(len(rings) - 1):
        for j in range(seg):
            j2 = (j + 1) % seg; faces.append((r * seg + j, r * seg + j2, (r + 1) * seg + j2, (r + 1) * seg + j))
    arm = mesh('arm', verts, faces); arm.data.materials.append(material('arm', lin('#e9e2d6'), rough=.9, spec=.05))
    # ---- light, camera, render ----
    w = bpy.data.worlds.new('w'); scene.world = w
    if not w.node_tree: w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs['Color'].default_value = (1, 1, 1, 1); bg.inputs['Strength'].default_value = .5
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); scene.collection.objects.link(sun)
    sun.data.energy = 1.5; sun.data.angle = math.radians(28); sun.location = (-13, -30, 19); aim(sun, (0, 0, 0))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scene.collection.objects.link(cam); scene.camera = cam
    cam.data.lens = 90; cam.data.sensor_width = 36; cam.data.clip_start = .5; cam.data.clip_end = 400
    elev, dist = math.radians(18), 27.0
    cam.location = (0, -dist * math.cos(elev), dist * math.sin(elev) + .1); aim(cam, (0, 0, .1))
    scene.render.engine = 'CYCLES'; scene.cycles.samples = samples; scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = pw, ph, 100
    scene.render.film_transparent = True; scene.render.image_settings.file_format = 'PNG'; scene.render.image_settings.color_mode = 'RGBA'
    scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'
    scene.render.filepath = out; bpy.ops.render.render(write_still=True)

a = sys.argv[sys.argv.index('--') + 1:]
image = bpy.data.images.load(a[0]); n_samples = int(a[1]); jobs = a[2:]
for i in range(0, len(jobs), 5):
    render(image, n_samples, jobs[i], float(jobs[i + 1]) / 10, float(jobs[i + 2]) / 10, int(jobs[i + 3]), int(jobs[i + 4]))
