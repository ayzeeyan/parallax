"""A short-travel studio fader. Dimensions in design units, XY is the face plate."""
from math import cos, sin, pi, radians
import bpy
from mathutils import Vector


def finish(name, color, metal=0, rough=.32, glow=0, grain=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    bs = tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = rough
    if glow:
        bs.inputs["Emission Color"].default_value = (*color, 1)
        bs.inputs["Emission Strength"].default_value = glow
    if grain:
        coord = tree.nodes.new("ShaderNodeTexCoord")
        scale = tree.nodes.new("ShaderNodeVectorMath")
        scale.operation = 'MULTIPLY'
        scale.inputs[1].default_value = (9, 175, 85)
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 2.5
        noise.inputs["Detail"].default_value = 2
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .28
        bump.inputs["Distance"].default_value = .005
        for src, dst in [(coord.outputs["Object"], scale.inputs[0]),
                         (scale.outputs[0], noise.inputs[0]),
                         (noise.outputs["Fac"], bump.inputs["Height"]),
                         (bump.outputs[0], bs.inputs["Normal"])]:
            tree.links.new(src, dst)
        for i, node in enumerate((bump, noise, scale, coord), 1):
            node.location = (-300-220*i, -100)
    return mat


def part(name, pos, mat, bevel=0, parent=None):
    obj = bpy.context.object
    obj.name = name
    obj.parent = parent
    obj.location = pos
    obj.data.materials.append(mat)
    if bevel:
        edge = obj.modifiers.new("Machined radius", 'BEVEL')
        edge.width, edge.segments, edge.harden_normals = bevel, 5, True
        for face in obj.data.polygons:
            face.use_smooth = True
        obj.modifiers.new("Face normals", 'WEIGHTED_NORMAL')
    return obj


def slab(name, pos, size, mat, bevel=0, parent=None, radius=0):
    # Rounded outline independent of the smaller fillet along the top edge.
    w, h, z = (d/2 for d in size)
    if radius:
        path = []
        for i, (x, y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for j in range(13):
                a = (i+j/12)*pi/2
                path.append(((w-radius)*x+radius*cos(a), (h-radius)*y+radius*sin(a)))
        n = len(path)
        vertices = [(x,y,t) for t in (-z,z) for x,y in path]
        faces = [tuple(reversed(range(n))), tuple(range(n,2*n))]
        faces.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(vertices, [], faces)
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        bpy.context.view_layer.objects.active = obj
    else:
        bpy.ops.mesh.primitive_cube_add(size=1)
        obj = bpy.context.object
        for v in obj.data.vertices:
            v.co.x *= 2*w
            v.co.y *= 2*h
            v.co.z *= 2*z
    return part(name, pos, mat, bevel, parent)


def coin(name, pos, r, depth, mat, bevel=.007, sides=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=r, depth=depth)
    return part(name, pos, mat, bevel)


def label(text, x, y, size, mat, z=.005, spacing=1.1):
    bpy.ops.object.text_add()
    obj = part(text, (x,y,z), mat)
    data = obj.data
    data.body, data.size, data.space_character = text, size, spacing
    data.align_x = data.align_y = 'CENTER'
    data.extrude = .001


def aim(obj, target):
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()


def softbox(pos, size, watts, color):
    bpy.ops.object.light_add(type='AREA', location=pos)
    obj = bpy.context.object
    obj.data.shape = 'RECTANGLE'
    obj.data.size, obj.data.size_y = size
    obj.data.energy, obj.data.color = watts, color
    aim(obj, (0,0,0))


def build(scene, job):
    dark = finish("Rubber • seal", (.006,.009,.013), .1, .45)
    felt = finish("Charcoal • plinth", (.018,.027,.039), .05, .56)
    alloy = finish("Blue graphite • anodized", (.029,.062,.078), .74, .33, grain=True)
    edge = finish("Bright cut • nickel", (.55,.64,.68), .95, .225, grain=True)
    steel = finish("Smoked titanium", (.14,.18,.21), .88, .27)
    red = finish("Vermilion enamel", (.88,.067,.009), .34, .255, grain=True)
    ink = finish("Porcelain inlay", (.86,.86,.74), .08, .33)
    quiet = finish("Etched", (.35,.46,.49), .35, .36)
    white = finish("Opal diffuser", (1,.84,.52), .05, .25, 1.4)
    slab("Plinth", (0,0,-.95), (200,200,.4), felt)
    for z,w,h,d,r,b,mat in [(-.48,3.9,8.5,.54,.48,.1,steel),
                             (-.225,3.81,8.41,.12,.43,.03,dark),
                             (-.153,3.89,8.49,.07,.47,.021,edge),
                             (-.078,3.86,8.46,.156,.46,.045,alloy)]:
        plate = slab("Chassis", (0,0,z), (w,h,d), mat,b,radius=r)
    cutter = slab("Slot cutter",(0,0,0),(.42,6.17,.6),dark,radius=.203)
    cut = plate.modifiers.new("Milled channel", 'BOOLEAN')
    cut.object, cut.operation = cutter, 'DIFFERENCE'
    plate.modifiers.move(2,0)
    cutter.hide_render = True
    cutter.hide_set(True)
    slab("Dust seal",(0,0,-.105),(.48,6.22,.04),dark,.01)
    for x in (-.162,.162):
        slab("Slide rail",(x,0,-.055),(.068,5.92,.07),steel,.019)
    for x in (-1.55,1.55):
        for y in (-3.82,3.82):
            coin("Countersink",(x,y,.002),.127,.012,dark,.004)
            coin("Captive screw",(x,y,.012),.103,.026,edge)
            coin("Hex socket",(x,y,.026),.051,.004,dark,.001,6).rotation_euler.z = x*y
    # Printed face and scale
    label("LEVEL",0,3.63,.24,ink,spacing=1.45)
    for j,h in enumerate([.072,.125,.21,.15,.084]):
        slab("Wave",((j-2)*.069,3.99,.003),(.036,h,.006),red)
    label("F   /   01",0,-3.77,.19,quiet)
    for i in range(51):
        y = (i-25)*.11
        major = i%5 == 0
        length = .27 if major else .125
        slab("Graduation",(1.05+length/2,y,.004),(length,.023 if major else .011,.008),
             ink if major else quiet)
        if major:
            label(str(i//5),1.55,y,.194,ink)
    for x,w,h,z,d,mat in [(-1.34,.275,5.86,.012,.024,steel),(-1.34,.227,5.8,.025,.016,dark)]:
        slab("Guide",(x,0,z),(w,h,d),mat,d*.32,radius=w*.48)
    for i in range(41):
        mat = finish("Meter %02d"%i,(.027,.019,.014), .08, .29)
        slab("Light pipe",(-1.34,(i-20)*.1375,.04),(.136,.081,.021),mat,.008)
        node = mat.node_tree.nodes.get("Principled BSDF")
        node.inputs["Emission Color"].default_value = (1,.16,.013,1)
        socket = node.inputs["Emission Strength"]
        for f in range(1, job["count"]+1):
            level = travel((f-1)/(job["count"]-1))
            socket.default_value = 3.4*min(1,max(0,level*40-i+1))
            socket.keyframe_insert("default_value",frame=f)
    bpy.ops.object.empty_add()
    sled = bpy.context.object
    sled.name = "Linear carriage"
    for z,w,h,d,r,b,mat in [(.09,.39,.9,.15,.12,.04,dark),
                             (.189,1.92,1.05,.21,.18,.064,dark),
                             (.307,1.98,1.09,.24,.19,.054,edge),
                             (.417,1.81,1.055,.14,.15,.05,steel),
                             (.53,1.71,1.01,.285,.135,.099,red)]:
        slab("Thumb grip",(0,0,z),(w,h,d),mat,b,sled,r)
    for sign in (-1,1):
        for i in range(5):
            slab("Traction rib",(0,sign*(.137+i*.065),.676),(1.43,.037,.032),red,.014,sled)
        slab("Index wing",(sign*.917,0,.428),(.12,.071,.012),dark,.005,sled)
    slab("Index recess",(0,0,.671),(1.62,.139,.016),dark,.007,sled,.065)
    slab("Index light",(0,0,.683),(1.52,.052,.014),white,.006,sled,.024)
    bpy.ops.object.camera_add()
    cam = scene.camera = bpy.context.object
    cam.data.lens = 56
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = 1.8
    cam.data.dof.aperture_blades = 8
    for f in range(1,job["count"]+1):
        t = (f-1)/(job["count"]-1)
        y = (travel(t)-.5)*5.5
        sled.location.y = y
        sled.keyframe_insert("location",frame=f)
        u = smooth(t)
        target = (.08,.12*y-.47,.15)
        cam.location = (6.8-3*u,-8.2+2*u,14.7+.7*u)
        if job["variant"] == "macro":
            cam.location, target = (-3.6,y-4.5,6.3),(0,y,.44)
        if job["variant"] == "low":
            cam.location, target = (7,y-8,6.4),(0,y,.34)
        aim(cam,target)
        cam.rotation_euler.rotate_axis("Z",radians(-29+6*u))
        cam.data.dof.focus_distance = (cam.location-Vector((0,y,.63))).length
        cam.data.dof.keyframe_insert("focus_distance",frame=f)
        cam.keyframe_insert("location",frame=f)
        cam.keyframe_insert("rotation_euler",frame=f)
    scene.world.color = (.12,.15,.18)
    softbox((-5,1,5),(1.7,7),470,(.82,.92,1))
    softbox((4.5,3,3),(1.5,6),490,(.47,.76,1))
    softbox((1,-5,3.4),(4,1),260,(1,.61,.38))
    softbox((-1,7,1.6),(3,.55),165,(1,.94,.84))


def smooth(t):
    t = max(0,min(t,1))
    return t*t*(3-2*t)


def travel(t):
    return .18 + .65*smooth((t-.06)/.62) - .13*smooth((t-.71)/.26)
