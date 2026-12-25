"""Procedural materials. Colors are scene-linear."""

import bpy


class Graph:
    """Small wrapper that keeps node construction readable."""

    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.tree = self.mat.node_tree
        self.bsdf = self.tree.nodes.get("Principled BSDF")
        self.out = self.tree.nodes.get("Material Output")

    def node(self, kind, **props):
        n = self.tree.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def link(self, a, b):
        self.tree.links.new(a, b)

    def put(self, socket, value):
        if hasattr(value, "is_linked"):
            self.link(value, socket)
        else:
            socket.default_value = value

    def math(self, op, *values, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for s, v in zip(n.inputs, values):
            self.put(s, v)
        return n.outputs[0]

    def vec(self, op, *values):
        n = self.node("ShaderNodeVectorMath", operation=op)
        for s, v in zip(n.inputs, values):
            self.put(s, v)
        return n.outputs[1] if op in ("LENGTH", "DOT_PRODUCT") else n.outputs[0]

    def coord(self, kind="Object"):
        return self.node("ShaderNodeTexCoord").outputs[kind]

    def noise(self, vector, scale, detail=2):
        n = self.node("ShaderNodeTexNoise")
        self.link(vector, n.inputs["Vector"])
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        return n.outputs[0]

    def bump(self, height, distance, strength=1):
        n = self.node("ShaderNodeBump")
        n.inputs["Strength"].default_value, n.inputs["Distance"].default_value = strength, distance
        self.link(height, n.inputs["Height"])
        self.link(n.outputs[0], self.bsdf.inputs["Normal"])

    def set(self, **values):
        for k, v in values.items():
            self.put(self.bsdf.inputs[k.replace("_", " ")], v)
        return self


def surface(name, color, metal=0, rough=0.4, grain=0, scale=30, turned=0, coat=0, vary=0):
    g = Graph(name)
    g.set(Base_Color=(*color, 1), Metallic=metal, Roughness=rough)
    if coat:
        g.set(Coat_Weight=coat, Coat_Roughness=0.06)
    p = g.coord()
    if turned:
        # Fine lathe marks: height follows radius, with slight wander around the turn.
        flat = g.vec("MULTIPLY", p, (1, 1, 0))
        radius = g.vec("LENGTH", flat)
        line = g.node("ShaderNodeCombineXYZ")
        g.link(g.math("MULTIPLY", radius, turned), line.inputs[0])
        marks = g.noise(line.outputs[0], 1, 3)
        g.bump(marks, grain or 0.004)
        g.set(Anisotropic=0.55)
        t = g.node("ShaderNodeTangent", direction_type="RADIAL", axis="Z")
        g.link(t.outputs[0], g.bsdf.inputs["Tangent"])
    elif grain:
        g.bump(g.noise(p, scale, 3), grain)
    if vary:
        n = g.noise(p, 0.35, 4)
        g.set(Roughness=g.math("ADD", rough - vary / 2, g.math("MULTIPLY", n, vary)))
    return g.mat


def glass(name, ior, film=0, film_ior=1.38, rough=0, tint=(1, 1, 1)):
    """Physical refraction, with shadow rays passed straight through."""
    g = Graph(name)
    g.set(Base_Color=(*tint, 1), Roughness=rough, IOR=ior, Transmission_Weight=1.0)
    if film:
        g.set(Thin_Film_Thickness=film, Thin_Film_IOR=film_ior)
    path = g.node("ShaderNodeLightPath")
    clear = g.node("ShaderNodeBsdfTransparent")
    clear.inputs[0].default_value = (*[0.93 * c for c in tint], 1)
    mix = g.node("ShaderNodeMixShader")
    g.link(path.outputs["Is Shadow Ray"], mix.inputs[0])
    g.link(g.bsdf.outputs[0], mix.inputs[1])
    g.link(clear.outputs[0], mix.inputs[2])
    g.link(mix.outputs[0], g.out.inputs[0])
    return g.mat


def filament():
    """Additive light path. Returns the material and its head-position and gain sockets."""
    g = Graph("Traced light")
    s = g.node("ShaderNodeAttribute", attribute_name="travel").outputs["Fac"]
    color = g.node("ShaderNodeAttribute", attribute_name="tone").outputs["Color"]
    head, gain = g.node("ShaderNodeValue"), g.node("ShaderNodeValue")
    behind = g.math("SUBTRACT", head.outputs[0], s)
    shown = g.math("MULTIPLY", behind, 60, clamp=True)
    tip = g.math("POWER", g.math("SUBTRACT", 1, g.math("MULTIPLY", g.math("ABSOLUTE", behind), 9), clamp=True), 3)
    level = g.math("MULTIPLY", shown, g.math("ADD", 1, g.math("MULTIPLY", tip, 5)))
    facing = g.node("ShaderNodeLayerWeight")
    facing.inputs[0].default_value = 0.5
    core = g.math("POWER", g.math("SUBTRACT", 1, facing.outputs["Facing"]), 1.4)
    em = g.node("ShaderNodeEmission")
    g.link(color, em.inputs[0])
    g.link(g.math("MULTIPLY", g.math("MULTIPLY", level, core), gain.outputs[0]), em.inputs[1])
    add = g.node("ShaderNodeAddShader")
    g.link(em.outputs[0], add.inputs[0])
    g.link(g.node("ShaderNodeBsdfTransparent").outputs[0], add.inputs[1])
    g.link(add.outputs[0], g.out.inputs[0])
    g.mat.cycles.emission_sampling = "NONE"
    return g.mat, head.outputs[0], gain.outputs[0]


def imager(images, mosaic):
    """Sensor surface with the projected picture. Returns focus and gain sockets."""
    g = Graph("Image sensor")
    focus, gain = g.node("ShaderNodeValue"), g.node("ShaderNodeValue")
    uv = g.coord("UV")
    total = None
    for i, im in enumerate(images):
        tex = g.node("ShaderNodeTexImage", image=im, extension="EXTEND")
        g.link(uv, tex.inputs[0])
        w = g.math("SUBTRACT", 1, g.math("ABSOLUTE", g.math("SUBTRACT", focus.outputs[0], i)), clamp=True)
        part = g.vec("SCALE", tex.outputs[0])
        g.link(w, part.node.inputs["Scale"])
        total = part if total is None else g.vec("ADD", total, part)
    p = g.coord()
    if mosaic:
        # Exaggerated 0.05 mm photosites with one microlens each and an RGGB mosaic.
        cell = g.vec("SCALE", p)
        cell.node.inputs["Scale"].default_value = 1 / mosaic
        whole = g.vec("FLOOR", cell)
        local = g.vec("SUBTRACT", g.vec("FRACTION", cell), (0.5, 0.5, 0))
        rr = g.vec("LENGTH", g.vec("MULTIPLY", local, (1, 1, 0)))
        dome = g.math("SQRT", g.math("SUBTRACT", 0.30, g.math("MULTIPLY", rr, rr), clamp=True))
        g.bump(dome, mosaic * 0.8)
        sep = g.node("ShaderNodeSeparateXYZ")
        g.link(whole, sep.inputs[0])
        x, y = (g.math("FLOORED_MODULO", sep.outputs[i], 2) for i in (0, 1))
        col = g.node("ShaderNodeCombineColor")
        red, blue = g.math("MULTIPLY", x, y), g.math("MULTIPLY", g.math("SUBTRACT", 1, x), g.math("SUBTRACT", 1, y))
        green = g.math("SUBTRACT", 1, g.math("ADD", red, blue))
        for s, v in zip(col.inputs, (red, green, blue)):
            g.link(g.math("ADD", g.math("MULTIPLY", v, 1.35), 0.42), s)
        dot = g.math("MULTIPLY", g.math("SUBTRACT", 0.53, rr, clamp=True), 14, clamp=True)
        tint = g.vec("SCALE", col.outputs[0])
        g.link(dot, tint.node.inputs["Scale"])
        total = g.vec("MULTIPLY", total, tint)
        g.set(Base_Color=g.vec("MULTIPLY", tint, (0.05, 0.05, 0.05)), Coat_Weight=0.4, Roughness=0.2)
    else:
        g.set(Base_Color=(0.012, 0.016, 0.02, 1), Roughness=0.16)
    g.set(Metallic=0.35, Thin_Film_Thickness=430.0, Thin_Film_IOR=1.7)
    g.link(total, g.bsdf.inputs["Emission Color"])
    g.link(gain.outputs[0], g.bsdf.inputs["Emission Strength"])
    g.mat.cycles.emission_sampling = "NONE"
    return g.mat, focus.outputs[0], gain.outputs[0]


def feather(light):
    """Fade an area light toward its borders so reflections have gradients, not edges."""
    light.use_nodes = True
    tree = light.node_tree
    em = next(n for n in tree.nodes if n.type == "EMISSION")
    uv = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(tree.nodes.new("ShaderNodeNewGeometry").outputs["Parametric"], uv.inputs[0])
    total = None
    for axis in (0, 1):
        value = uv.outputs[axis]
        for op, a, b in (
            ("SUBTRACT", value, 0.5),
            ("MULTIPLY", None, 2),
            ("MULTIPLY", None, None),
            ("SUBTRACT", 1, None),
            ("MULTIPLY", None, 1.7),
        ):
            n = tree.nodes.new("ShaderNodeMath")
            n.operation = op
            for s, v in zip(n.inputs, (a, b)):
                if v is None or hasattr(v, "is_linked"):
                    tree.links.new(v or value, s)
                else:
                    s.default_value = v
            value = n.outputs[0]
        if total:
            n = tree.nodes.new("ShaderNodeMath")
            n.operation = "MULTIPLY"
            tree.links.new(total, n.inputs[0])
            tree.links.new(value, n.inputs[1])
            value = n.outputs[0]
        total = value
    tree.links.new(total, em.inputs["Strength"])


def backdrop(world, glow):
    """Near-black surround with one soft pool of green-grey light behind the subject."""
    world.use_nodes = True
    tree = world.node_tree
    bg = tree.nodes.get("Background")
    geo = tree.nodes.new("ShaderNodeTexCoord")
    dot = tree.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = glow
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.80, (0.0028, 0.0050, 0.0052, 1)
    e[1].position, e[1].color = 1, (0.030, 0.062, 0.058, 1)
    mid = e.new(0.93)
    mid.color = (0.0075, 0.017, 0.0165, 1)
    tree.links.new(geo.outputs["Generated"], dot.inputs[0])
    tree.links.new(dot.outputs["Value"], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], bg.inputs[0])
