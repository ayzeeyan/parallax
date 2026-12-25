"""A virtual photographic stage, including the gradients on the softboxes."""

import bpy
import numpy as np
from mathutils import Vector


def environment():
    # Split key, knife lights and a low bounce. Coordinates are directions
    # from the part towards the source, in the module's fixed reference frame.
    h, w = 768, 1536
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    a = (0.5 - (u + 0.5) / w) * (2 * np.pi)
    b = ((v + 0.5) / h - 0.5) * np.pi
    x, y, z = np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)
    rgba = np.ones((h, w, 4), np.float32)
    rgb = rgba[:, :, :3]
    rgb[:] = (0.016, 0.021, 0.038)

    def dot(d):
        return x * d[0] + y * d[1] + z * d[2]

    def card(direction, width, height, color, tilt=0.0, feather=0.06, ramp=0.5):
        n = Vector(direction).normalized()
        right = Vector((0, 0, 1)).cross(n).normalized()
        right = right * np.cos(tilt) + n.cross(right) * np.sin(tilt)
        scale = np.maximum(0.0001, dot(n))
        s, t = dot(right) / (scale * width), dot(n.cross(right)) / (scale * height)
        dist = np.maximum(abs(s), abs(t))
        weight = np.clip((1 - dist) / feather, 0, 1) * (dot(n) > 0)
        weight *= np.clip(1 - ramp * (0.5 + 0.5 * s), 0, 1)
        rgb[:] += weight[:, :, None] * np.array(color, np.float32)

    card((-0.9, -0.48, 0.95), 0.5, 1.15, (7, 8.6, 12), -0.44, 0.12, 0.92)
    card((-0.8, -0.65, 0.26), 0.064, 1.2, (5, 5.6, 6.5), -0.44)
    card((0.36, 0.9, 0.58), 0.092, 1.35, (11, 16, 25), 0.55)
    card((0.84, 0.57, 0.08), 0.31, 1.5, (1.7, 3.9, 6.7), 0.55, 0.27, 0.99)
    card((0.96, -0.25, 0.64), 0.11, 0.85, (5.8, 3.9, 2.5), -0.24)
    card((0.16, -0.89, -0.28), 0.88, 0.22, (1.4, 1.2, 1.14), -0.25, 0.25)
    card((-0.58, 0.81, -0.24), 0.18, 0.81, (0.12, 0.25, 0.48), 0.15, 0.45)
    card((-0.19, 0.93, -0.27), 0.17, 0.65, (0.48, 0.96, 1.68), -0.7, 0.37, 0.97)
    card((-0.3, 0.89, -0.48), 0.025, 0.43, (1.4, 2.2, 3.5), -0.7, 0.08)
    card((-0.55, 0.66, -0.34), 0.02, 0.77, (1.4, 2.7, 4.7), -0.88)
    card((0.45, -0.68, -0.66), 0.08, 0.78, (4.0, 2.1, 1.3), 0.5)
    card((-0.1, 0.15, -1), 1.6, 0.58, (0.55, 0.62, 0.85), 0.6, 0.45)
    card((-0.43, 0.32, 0.86), 0.038, 0.45, (4.5, 10.0, 14.0), -0.91)
    card((0.37, -0.55, 0.8), 0.04, 0.39, (7, 4, 2.8), -0.95)
    im = bpy.data.images.new("Cyclorama", w, h, float_buffer=True)
    im.pixels.foreach_set(rgba.ravel())
    im.pack()
    return im


def ramp(tree, fac, stops):
    node = tree.nodes.new("ShaderNodeValToRGB")
    colors = node.color_ramp
    colors.interpolation = "EASE"
    colors.elements.remove(colors.elements[1])
    for i, (pos, color) in enumerate(stops):
        entry = colors.elements.new(pos) if i else colors.elements[0]
        entry.position = pos
        entry.color = (*color, 1)
    tree.links.new(fac, node.inputs[0])
    return node.outputs[0]


def studio(scene):
    world = scene.world
    world.use_nodes = True
    t = world.node_tree
    new, link = t.nodes.new, t.links.new
    env = new("ShaderNodeTexEnvironment")
    env.image = environment()
    window = new("ShaderNodeTexCoord").outputs["Window"]
    grad = new("ShaderNodeVectorMath")
    grad.operation = "DOT_PRODUCT"
    grad.inputs[1].default_value = (0.23, 0.81, 0)
    link(window, grad.inputs[0])
    backdrop = ramp(
        t,
        grad.outputs["Value"],
        [
            (0.0, (0.003, 0.006, 0.016)),
            (0.22, (0.019, 0.043, 0.086)),
            (0.39, (0.121, 0.204, 0.304)),
            (0.57, (0.033, 0.073, 0.126)),
            (0.92, (0.001, 0.003, 0.008)),
        ],
    )
    mix = new("ShaderNodeMixRGB")
    link(new("ShaderNodeLightPath").outputs["Is Camera Ray"], mix.inputs[0])
    link(env.outputs[0], mix.inputs[1])
    link(backdrop, mix.inputs[2])
    link(mix.outputs[0], t.nodes.get("Background").inputs[0])
    world.cycles.sampling_method = "MANUAL"
    world.cycles.sample_map_resolution = 1024


def finish(name, color, metal=0, rough=0.32, grain=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    p = t.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if grain:
        noise = t.nodes.new("ShaderNodeTexNoise")
        t.links.new(
            t.nodes.new("ShaderNodeTexCoord").outputs["Object"], noise.inputs[0]
        )
        noise.inputs["Scale"].default_value = grain
        noise.inputs["Detail"].default_value = 2
        bump = t.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.235
        bump.inputs["Distance"].default_value = 0.013
        t.links.new(noise.outputs[0], bump.inputs["Height"])
        t.links.new(bump.outputs[0], p.inputs["Normal"])
    return m


def optic(name, ior, hue, tint):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    new, link = t.nodes.new, t.links.new
    glass = new("ShaderNodeBsdfRefraction")
    glass.inputs["IOR"].default_value = ior
    glass.inputs["Roughness"].default_value = 0
    glass.inputs["Color"].default_value = (*tint, 1)
    reflection = new("ShaderNodeBsdfAnisotropic")
    reflection.inputs["Roughness"].default_value = 0.014
    fresnel = new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = ior
    blue = ramp(
        t, fresnel.outputs[0], [(0.04, hue), (0.52, (0.66, 0.9, 1)), (1, (1, 1, 1))]
    )
    link(blue, reflection.inputs["Color"])
    interface = new("ShaderNodeMixShader")
    ar = new("ShaderNodeMath")
    ar.operation = "POWER"
    ar.inputs[1].default_value = 1.38
    link(fresnel.outputs[0], ar.inputs[0])
    link(ar.outputs[0], interface.inputs[0])
    link(glass.outputs[0], interface.inputs[1])
    link(reflection.outputs[0], interface.inputs[2])
    shadow = new("ShaderNodeMixShader")
    link(new("ShaderNodeLightPath").outputs["Is Shadow Ray"], shadow.inputs[0])
    link(interface.outputs[0], shadow.inputs[1])
    clear = new("ShaderNodeBsdfTransparent")
    clear.inputs[0].default_value = (0.77, 0.82, 0.9, 1)
    link(clear.outputs[0], shadow.inputs[2])
    link(shadow.outputs[0], t.nodes.get("Material Output").inputs[0])
    return m


def silicon():
    m = finish("Back illuminated CMOS", (0.04, 0.05, 0.11), 0.77, 0.19)
    t = m.node_tree
    new, link = t.nodes.new, t.links.new
    p = t.nodes.get("Principled BSDF")
    p.inputs["Coat Weight"].default_value = 0.13
    p.inputs["Coat Roughness"].default_value = 0.115
    grad = new("ShaderNodeVectorMath")
    grad.operation = "DOT_PRODUCT"
    grad.inputs[1].default_value = (0.74, 0.26, 0)
    link(new("ShaderNodeTexCoord").outputs["Generated"], grad.inputs[0])
    color = ramp(
        t,
        grad.outputs["Value"],
        [
            (0, (0.23, 0.035, 0.09)),
            (0.29, (0.074, 0.017, 0.18)),
            (0.47, (0.023, 0.048, 0.25)),
            (0.67, (0.014, 0.21, 0.26)),
            (0.79, (0.034, 0.26, 0.17)),
            (1, (0.29, 0.098, 0.019)),
        ],
    )
    link(color, p.inputs["Base Color"])
    link(color, p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = 0.36
    return m
