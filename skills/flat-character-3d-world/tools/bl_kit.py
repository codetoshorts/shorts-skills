"""Small helpers for scene scripts. Runs INSIDE Blender (started by blender.py, which puts this folder on the path):

    import bl_kit as kit
    kit.fresh()                                     empty scene, honest colors (#RRGGBB in = #RRGGBB out for flat pictures)
    kit.render_setup(samples=16, scale=.5)          vertical 1080x1920 times scale; engine "eevee" (fast) or "cycles" (soft light)
    cam = kit.camera((0,-12,3), (0,0,1), lens=50)   looks from the first point at the second
    kit.sun(elevation=35, azimuth=-40, strength=4)  kit.sky("#84DAFB")
    m = kit.paint("name", "#6E9842")                lit material      kit.glow("name", "#FFE9B0")  unlit material
    c = kit.card("hero", "cards/hero.png", height=1.8, at=(0,0,0))    flat picture standing on the ground, its feet at 'at'
    kit.face(c, cam)  kit.swap(c, "cards/hero_panic.png")
    kit.still("renders/still_1.png")                one picture
    kit.frames("renders/draft_1", 0, 90, update)    update(frame) moves things; finished frames are skipped, so it can go on later
    kit.box([objects])                              where they are in the picture: x0,y0,x1,y1 in 1080x1920 pixels
"""
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

W, H = 1080, 1920


def args():
    """what comes after -- in the command"""
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def linear(h, a=1.0):
    h = h.lstrip("#")
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v) + (a,)


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.world = bpy.data.worlds.new("world")
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    s.render.fps = 30
    return s


def use_gpu():
    """Cycles on the graphics card if there is one. Returns what it found"""
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
    except KeyError:
        return None
    for k in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            p.compute_device_type = k
            p.get_devices()
        except Exception:
            continue
        g = [d for d in p.devices if d.type == k]
        if g:
            for d in p.devices:
                d.use = d.type == k
            bpy.context.scene.cycles.device = "GPU"
            return k
    return None


def render_setup(samples=16, scale=.5, engine="eevee", transparent=False):
    s = bpy.context.scene
    r = s.render
    if engine == "cycles":
        r.engine = "CYCLES"
        s.cycles.samples = samples
        s.cycles.use_denoising = True
        print("KIT cycles on", use_gpu() or "the processor (slow)")
    else:
        for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):       # its name changed between versions
            try:
                r.engine = e
                break
            except TypeError:
                pass
        s.eevee.taa_render_samples = samples
    r.resolution_x, r.resolution_y, r.resolution_percentage = int(W * scale) // 2 * 2, int(H * scale) // 2 * 2, 100
    r.film_transparent = transparent
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA" if transparent else "RGB"
    return r


def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    return o


def aim(o, target):
    o.rotation_euler = (Vector(target) - Vector(o.location)).to_track_quat("-Z", "Y").to_euler()


def camera(at, target, lens=50., ortho=None):
    """lens in mm, measured across the HEIGHT of the frame (36 mm). ortho = height of the frame in meters, no perspective"""
    d = bpy.data.cameras.new("cam")
    d.sensor_fit = "VERTICAL"
    d.sensor_height = 36.
    d.lens = lens
    d.clip_end = 5000
    if ortho:
        d.type, d.ortho_scale = "ORTHO", ortho
    o = link(bpy.data.objects.new("cam", d))
    o.location = at
    aim(o, target)
    bpy.context.scene.camera = o
    return o


def sun(elevation=35., azimuth=-40., strength=4., color="#FFF4E0", softness=1.):
    """elevation: 90 = noon. azimuth: 0 = light comes from behind the camera (-Y), 90 = from the right (+X), 180 = from the back"""
    d = bpy.data.lights.new("sun", "SUN")
    d.energy, d.angle, d.color = strength, math.radians(softness), linear(color)[:3]
    o = link(bpy.data.objects.new("sun", d))
    e, a = math.radians(elevation), math.radians(azimuth)
    o.location = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * 50
    aim(o, (0, 0, 0))
    return o


def sky(color="#84DAFB", strength=1.):
    w = bpy.context.scene.world
    w.use_nodes = True
    b = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
    if b is None:
        b = w.node_tree.nodes.new("ShaderNodeBackground")
        o = next((n for n in w.node_tree.nodes if n.type == "OUTPUT_WORLD"), None) or w.node_tree.nodes.new("ShaderNodeOutputWorld")
        w.node_tree.links.new(b.outputs[0], o.inputs[0])
    b.inputs[0].default_value, b.inputs[1].default_value = linear(color), strength


def _mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, m.node_tree, m.node_tree.nodes.new("ShaderNodeOutputMaterial")


def paint(name, color, rough=.8):
    m, t, o = _mat(name)
    p = t.nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = linear(color)
    p.inputs["Roughness"].default_value = rough
    t.links.new(p.outputs[0], o.inputs[0])
    m.diffuse_color = linear(color)
    return m


def glow(name, color, strength=1.):
    m, t, o = _mat(name)
    e = t.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value, e.inputs[1].default_value = linear(color), strength
    t.links.new(e.outputs[0], o.inputs[0])
    return m


def picture(name, png, opacity=1.):
    """unlit material that shows a PNG with its transparency"""
    m, t, o = _mat(name)
    i, e, tr, mix, mul = (t.nodes.new(k) for k in ("ShaderNodeTexImage", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeMath"))
    i.name, i.extension = "picture", "CLIP"
    i.image = bpy.data.images.load(os.path.abspath(png), check_existing=True)
    mul.operation, mul.name = "MULTIPLY", "opacity"
    mul.inputs[1].default_value = opacity
    L = t.links.new
    L(i.outputs["Color"], e.inputs[0]); L(i.outputs["Alpha"], mul.inputs[0]); L(mul.outputs[0], mix.inputs[0])
    L(tr.outputs[0], mix.inputs[1]); L(e.outputs[0], mix.inputs[2]); L(mix.outputs[0], o.inputs[0])
    if opacity < 1 and hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    return m


def mesh(name, verts, faces, mat=None, at=(0, 0, 0), parent=None):
    d = bpy.data.meshes.new(name)
    d.from_pydata([tuple(v) for v in verts], [], faces)
    d.update()
    o = link(bpy.data.objects.new(name, d), parent)
    o.location = at
    if mat:
        d.materials.append(mat)
    return o


def card(name, png, height, at=(0, 0, 0), foot=0., opacity=1., parent=None):
    """flat picture, 'height' meters tall, standing at 'at' and looking to -Y. foot = empty share of the picture under the feet (0..1)"""
    m = picture(name, png, opacity)
    im = m.node_tree.nodes["picture"].image
    w = height * im.size[0] / im.size[1]
    z = -foot * height
    o = mesh(name, [(-w / 2, 0, z), (w / 2, 0, z), (w / 2, 0, z + height), (-w / 2, 0, z + height)], [(0, 1, 2, 3)], m, at, parent)
    u = o.data.uv_layers.new(name="uv")
    for k, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        u.data[k].uv = q
    return o


def swap(o, png):
    """another drawing on the same card (same size of picture)"""
    o.data.materials[0].node_tree.nodes["picture"].image = bpy.data.images.load(os.path.abspath(png), check_existing=True)


def face(o, cam, lean=False):
    """turn a card to the camera; lean=True also tips it back when the camera looks from above"""
    v = Vector(cam.location) - Vector(o.location)
    o.rotation_euler = (-math.atan2(v.z, math.hypot(v.x, v.y)) if lean else 0., 0., math.atan2(v.x, -v.y))


def box(objs):
    """x0, y0, x1, y1 of these objects in the picture, in 1080x1920 pixels"""
    s = bpy.context.scene
    bpy.context.view_layer.update()
    p = [world_to_camera_view(s, s.camera, o.matrix_world @ Vector(c)) for o in (objs if isinstance(objs, (list, tuple)) else [objs]) for c in o.bound_box]
    return [round(min(q.x for q in p) * W, 1), round((1 - max(q.y for q in p)) * H, 1), round(max(q.x for q in p) * W, 1), round((1 - min(q.y for q in p)) * H, 1)]


def still(path):
    s = bpy.context.scene
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("KIT picture", path)


def frames(folder, first, last, update=None, step=1):
    """renders first..last-1 as f_00000.png. A new version of the movement needs a NEW folder: finished frames are skipped"""
    folder = os.path.abspath(folder)
    os.makedirs(folder, exist_ok=True)
    s, n = bpy.context.scene, 0
    for f in range(first, last, step):
        p = os.path.join(folder, f"f_{f:05d}.png")
        if os.path.exists(p):
            continue
        s.frame_set(f)
        if update:
            update(f)
        s.render.filepath = os.path.join(folder, f"part_{f:05d}.png")
        bpy.ops.render.render(write_still=True)
        os.replace(s.render.filepath, p)                # a frame cut in half never counts as finished
        n += 1
    print(f"KIT frames {first}-{last - 1}: {n} new in {folder}")
