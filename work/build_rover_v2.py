import math
import json
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector, noise


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'Kestrel R2 | Surface mobility'
scene.unit_settings.system = 'METRIC'
scene.unit_settings.length_unit = 'METERS'
output = Path(__file__).resolve().parents[1] / 'outputs' / 'Kestrel-R2'
output.mkdir(exist_ok=True)
draft = '--draft' in sys.argv
cad_parts = {}


def collection(name, parent=None):
    layer = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(layer)
    return layer


rover = collection('KESTREL | Cargo rover')
frame = collection('01  Chassis and shielding', rover)
mobility = collection('02  Suspension and wheels', rover)
power = collection('03  Power and thermal', rover)
sensors = collection('04  Navigation and communications', rover)
payload = collection('05  Cargo cassette and docking guides', rover)
terrain = collection('LUNAR STAGE | optional')
studio = collection('CAMERAS AND LIGHTS')


def material(name, color, metallic=0.0, roughness=0.4, emission=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Metallic'].default_value = metallic
    shader.inputs['Roughness'].default_value = roughness
    if emission:
        shader.inputs['Emission Color'].default_value = (*color, 1)
        shader.inputs['Emission Strength'].default_value = emission
    return mat


ceramic = material('Warm white | ceramic-coated shielding', (.81, .83, .77), .21, .31)
graphite = material('Graphite | anodized structure', (.037, .054, .069), .57, .36)
trim = material('Brushed titanium', (.34, .41, .46), .75, .28)
bright_metal = material('Machined silver', (.63, .70, .73), .8, .25)
wheel_shell = material('Dark metallic spring wheel', (.086, .108, .127), .68, .37)
tread = material('Wheel grouser | bead blasted alloy', (.21, .25, .27), .72, .4)
amber = material('Safety amber | cargo cassette', (.94, .29, .028), .24, .33)
amber_dark = material('Amber | reinforced corners', (.54, .126, .017), .32, .39)
dark_blue = material('Photovoltaic backing', (.016, .026, .052), .43, .29)
cells = [material(f'Photovoltaic cell {i+1}', color, .51, .24) for i, color in enumerate(
    [( .039, .088, .182), (.052, .111, .204), (.058, .098, .17)])]
busbar = material('Photovoltaic traces', (.26, .40, .51), .67, .32)
glass = material('Optics | coated sapphire', (.021, .098, .154), .61, .14)
cyan = material('Instrument indicator', (.06, .61, .76), .25, .29, 1.3)
white_light = material('Work light', (.53, .79, .97), .12, .25, 1.1)
ink = material('Stencil | charcoal', (.019, .032, .043), .07, .5)
stencil = material('Stencil | white', (.80, .87, .88), .10, .5)


def add_object(name, data, layer, at=(0, 0, 0), parent=None):
    obj = bpy.data.objects.new(name, data)
    layer.objects.link(obj)
    obj.location = at
    if parent:
        obj.parent = parent
        obj.matrix_parent_inverse = parent.matrix_world.inverted()
    return obj


def empty(name, at, layer, parent=None, size=.12):
    obj = add_object(name, None, layer, at, parent)
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = size
    bpy.context.view_layer.update()
    return obj


root = empty('KESTREL | move whole rover', (0, 0, 0), rover, size=.26)


def mesh(name, vertices, faces, layer, mat, at=(0,0,0), parent=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = add_object(name, data, layer, at, parent)
    obj.data.materials.append(mat)
    return obj


def finish(obj, radius, segments=3):
    if radius:
        bevel = obj.modifiers.new('Rounded machined edges', 'BEVEL')
        bevel.width = radius
        bevel.segments = segments
    normals = obj.modifiers.new('Weighted panel normals', 'WEIGHTED_NORMAL')
    normals.keep_sharp = True
    return obj


def box(name, at, size, mat, layer, radius=.008, parent=root, angles=None):
    x, y, z = (value/2 for value in size)
    vertices = [(-x,-y,-z), (x,-y,-z), (x,y,-z), (-x,y,-z),
                (-x,-y,z), (x,-y,z), (x,y,z), (-x,y,z)]
    faces = [(3,2,1,0), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7), (4,5,6,7)]
    obj = mesh(name, vertices, faces, layer, mat, at, parent)
    cad_parts[obj.name] = dict(kind='box', size=size)
    if angles:
        obj.rotation_euler = angles
    return finish(obj, radius)


def stepped_shell(name, sections, mat, layer, at=(0,0,0), radius=.012, parent=root):
    vertices = []
    for z, xmin, xmax, half_width, corner in sections:
        vertices.extend([(xmin+corner,-half_width,z),(xmax-corner,-half_width,z),
                         (xmax,-half_width+corner,z),(xmax,half_width-corner,z),
                         (xmax-corner,half_width,z),(xmin+corner,half_width,z),
                         (xmin,half_width-corner,z),(xmin,-half_width+corner,z)])
    faces = [tuple(range(7,-1,-1))]
    for row in range(len(sections)-1):
        for i in range(8):
            a, b = row*8+i, row*8+(i+1)%8
            faces.append((a,b,b+8,a+8))
    faces.append(tuple(range(len(vertices)-8, len(vertices))))
    obj = mesh(name, vertices, faces, layer, mat, at, parent)
    cad_parts[obj.name] = dict(kind='shell', sections=sections)
    return finish(obj, radius)


def cylinder(name, at, radius, depth, mat, layer, parent=root, axis=(0,0,1),
             sides=40, bevel=.005):
    vertices = [(radius*math.cos(math.tau*i/sides), radius*math.sin(math.tau*i/sides),
                 z) for z in (-depth/2,depth/2) for i in range(sides)]
    faces = [tuple(range(sides-1,-1,-1)), tuple(range(sides,sides*2))]
    for i in range(sides):
        j = (i+1)%sides
        faces.append((i,j,j+sides,i+sides))
    obj = mesh(name, vertices, faces, layer, mat, at, parent)
    cad_parts[obj.name] = dict(kind='cylinder', radius=radius, depth=depth)
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = Vector(axis).to_track_quat('Z','Y')
    for face in list(obj.data.polygons)[2:]:
        face.use_smooth = True
    return finish(obj, bevel, 2)


def bore(part, world_center, axis, radius, depth):
    """Cut the actual receiver solid; record the same cut for neutral CAD."""
    tool = cylinder('Temporary bore', world_center, radius, depth, graphite, payload,
                    parent=None, axis=axis, sides=48, bevel=0)
    bpy.context.view_layer.update()
    local_center = part.matrix_world.inverted() @ Vector(world_center)
    local_axis = part.matrix_world.to_3x3().inverted() @ Vector(axis)
    cad_parts[part.name].setdefault('bores', []).append(dict(
        center=list(local_center), axis=list(local_axis), radius=radius, depth=depth))
    cut = part.modifiers.new('Bored receiver', 'BOOLEAN')
    cut.operation = 'DIFFERENCE'
    cut.object = tool
    bpy.context.view_layer.update()
    baked = bpy.data.meshes.new_from_object(part.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    part.modifiers.clear()
    part.data = baked
    cad_parts.pop(tool.name)
    bpy.data.objects.remove(tool, do_unlink=True)


def rod(name, a, b, radius, mat, layer, parent=root):
    a, b = Vector(a), Vector(b)
    return cylinder(name, (a+b)/2, radius, (b-a).length, mat, layer,
                    parent, b-a, sides=24, bevel=.002)


def link(name, a, b, width, thickness, mat, layer, parent=root):
    a, b = Vector(a), Vector(b)
    obj = box(name, (a+b)/2, ((b-a).length, width, thickness), mat, layer,
              min(width, thickness)*.16, parent)
    obj.rotation_euler[1] = -math.atan2(b.z-a.z, b.x-a.x)
    return obj


def wire(name, points, radius, mat, layer, parent=root, smooth=True):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = radius
    curve.bevel_resolution = 3
    if smooth:
        spline = curve.splines.new('BEZIER')
        spline.bezier_points.add(len(points)-1)
        for control, point in zip(spline.bezier_points, points):
            control.co = point
            control.handle_left_type = control.handle_right_type = 'AUTO'
    else:
        spline = curve.splines.new('POLY')
        spline.points.add(len(points)-1)
        for control, point in zip(spline.points, points):
            control.co = (*point,1)
    curve.materials.append(mat)
    return add_object(name, curve, layer, parent=parent)


def label(name, content, at, size, mat, layer, angles=(0,0,0), parent=root):
    text = bpy.data.curves.new(name, 'FONT')
    text.body = content
    text.align_x = 'CENTER'
    text.align_y = 'CENTER'
    text.space_character = 1.14
    text.size = size
    text.materials.append(mat)
    obj = add_object(name, text, layer, at, parent)
    obj.rotation_euler = angles
    return obj


# Shielding and routing
stepped_shell('Sealed avionics tub', [( .48,-.98,1.02,.45,.13),
               (.56,-1.08,1.07,.50,.15),(.78,-1.08,1.07,.50,.15)], graphite, frame)
stepped_shell('Chamfered thermal shell', [( .66,-1.09,1.12,.515,.14),
               (.81,-1.12,1.16,.54,.17),(.91,-1.06,1.08,.50,.145)], ceramic, frame)
stepped_shell('Gasket and deck lip', [( .905,-1.06,1.08,.50,.14),
               (.934,-1.055,1.075,.495,.14)], graphite, frame, radius=.006)
box('Belly skid', (.015,0,.465), (1.74,.76,.059), trim, frame, .027)
for side in (-1,1):
    y = .515*side
    side_rotation = (math.pi/2, 0, 0 if side < 0 else math.pi)
    box('Side nomenclature plate', (.00,y,.781), (.53,.051,.126), graphite, frame, .013)
    label('Vehicle identifier', 'KESTREL / R2', (.0,.542*side,.788), .049, stencil,
          frame, side_rotation)
    box('Thermal bay surround', (-.695,.515*side,.771), (.42,.057,.15), graphite,power,.012)
    for i in range(13):
        box('Radiator fin', (-.866+i*.027,.547*side,.77), (.011,.013,.104), trim, power, .003)
    for x in (-.98,-.47,.34,.62,.91):
        cylinder('Captive shell fastener', (x,.527*side,.823), .011,.013,trim,frame,
                 axis=(0,1,0), sides=8, bevel=.001)
    box('Safety stripe', (.69,.527*side,.784), (.21,.013,.034), amber, frame,.004)
    label('Hardware marking','LIFT',(.69,.535*side,.784),.022,ink,frame,side_rotation)
    rod('Forward bumper standoff', (.93,side*.39,.615),(1.136,side*.40,.62),.026,trim,frame)
    rod('Rear bumper standoff', (-.97,side*.39,.602),(-1.14,side*.38,.608),.023,trim,frame)
box('Front bumper', (1.135,0,.619), (.092,.93,.092), graphite, frame,.035)
box('Rear bumper', (-1.143,0,.607), (.09,.87,.078), graphite, frame,.022)
for side in (-1,1):
    box('Front impact shoe', (1.16,side*.432,.621), (.115,.135,.087), amber, frame,.019)
    box('Rear impact shoe', (-1.16,side*.392,.61), (.107,.143,.080), amber, frame,.015)
    box('Work light housing', (1.101,side*.256,.786), (.084,.142,.074), graphite, sensors,.013)
    box('Forward work light', (1.146,side*.256,.786), (.013,.10,.040), white_light, sensors,.006)
    wire('Front recovery eye', [(1.17,side*.12,.58),(1.21,side*.12,.56),
        (1.235,side*.12,.59),(1.218,side*.12,.618),(1.17,side*.12,.625)],
        .011, bright_metal, frame)

# Suspension. Each side has a rocker pivot, a bogie pivot, and three axle pivots.
axle_height = .310
wheel_radius = .310
rocker_pivots = []
wheel_pivots = []


def spring_wheel(name, center, axle, side, layer):
    # Annular cross section with stepped inner barrel and rounded shoulders.
    profile = [(-.089,.231),(-.113,.246),(-.115,.273),(-.096,.294),
               (-.073,.298),(.073,.298),(.096,.294),(.115,.273),
               (.113,.246),(.089,.231),(.074,.249),(-.074,.249)]
    n = 72
    vertices = [(r*math.cos(math.tau*i/n), y, r*math.sin(math.tau*i/n))
                for y,r in profile for i in range(n)]
    faces=[]
    for j in range(len(profile)):
        a,b=j*n,((j+1)%len(profile))*n
        for i in range(n):
            k=(i+1)%n
            faces.append((a+i,b+i,b+k,a+k))
    shell = mesh(name+' / spring wheel barrel', vertices, faces, layer, wheel_shell, center, axle)
    cad_parts[shell.name] = dict(kind='wheel', profile=profile)
    for face in shell.data.polygons:
        face.use_smooth = True
    for i in range(28):
        theta = math.tau*i/28
        # Short mirrored segments follow a swept chevron across the width.
        lug = [(.299, -.105, -.065), (.302, 0, 0), (.299, .105, -.065)]
        pts = tuple((center[0]+r*math.cos(theta+offset),center[1]+y,
                     center[2]+r*math.sin(theta+offset)) for r,y,offset in lug)
        for a,b in zip(pts,pts[1:]):
            a,b = Vector(a),Vector(b)
            grouser = box(name+' / traction grouser', (a+b)/2, ((b-a).length+.002,.025,.016),
                          tread, layer,.004,axle)
            tangent = (b-a).normalized()
            normal = Vector((math.cos(theta),0,math.sin(theta)))
            cross = normal.cross(tangent).normalized()
            grouser.rotation_euler = Matrix((tangent,cross,tangent.cross(cross))).transposed().to_euler()
    x,y,z = center
    cylinder(name+' / motor drum', (x,y,z), .108,.187, graphite,layer,axle, axis=(0,1,0))
    for i in range(10):
        angle = math.tau*i/10
        a = (x+.086*math.cos(angle),y+side*.045,z+.086*math.sin(angle))
        b = (x+.245*math.cos(angle+.26),y+side*.073,z+.245*math.sin(angle+.26))
        rod(name+' / swept spring spoke', a, b, .017, trim, layer, axle)
        a = (x+.098*math.cos(angle),y-side*.033,z+.098*math.sin(angle))
        b = (x+.241*math.cos(angle-.17),y-side*.066,z+.241*math.sin(angle-.17))
        rod(name+' / rear spring spoke', a, b, .012, trim, layer, axle)
    cylinder(name+' / hub face', (x,y+side*.097,z), .104,.021,trim,layer,axle,axis=(0,1,0))
    cylinder(name+' / motor seal cover', (x,y+side*.111,z), .072,.019,amber,layer,axle,axis=(0,1,0))
    cylinder(name+' / axle cap', (x,y+side*.124,z), .036,.016,graphite,layer,axle,axis=(0,1,0))
    for i in range(6):
        a = math.tau*i/6
        cylinder(name+' / hub screw', (x+.088*math.cos(a),y+side*.111,z+.088*math.sin(a)),
                 .009,.01,bright_metal,layer,axle,axis=(0,1,0),sides=6,bevel=.001)


rod('Differential / cross shaft',(.245,-.550,.594),(.245,.550,.594),.041,trim,mobility)
box('Differential / gearbox',(.245,0,.594),(.165,.205,.164),graphite,mobility,.020)
for side, side_name in [(-1,'Starboard'),(1,'Port')]:
    layer = collection(side_name, mobility)
    inside = .590*side
    wheel_y = .751*side
    main = (.245,inside,.594)
    rear_joint = (-.49,inside,.478)
    middle = (-.166,inside,axle_height)
    rear = (-.931,inside,axle_height)
    front = (.935,inside,axle_height)
    knee = (.636,inside,.596)
    rocker = empty(side_name+' / rocker pivot', main, layer, root)
    rocker_pivots.append(rocker)
    bogie = empty(side_name+' / bogie pivot', rear_joint, layer, rocker)
    link('Rocker / to bogie', main,rear_joint,.100,.098,trim,layer,rocker)
    link('Rocker / forward spine',main,knee,.070,.118,trim,layer,rocker)
    link('Rocker / forward fork',knee,front,.070,.099,trim,layer,rocker)
    link('Bogie / middle leg',rear_joint,middle,.098,.084,trim,layer,bogie)
    link('Bogie / rear leg',rear_joint,rear,.098,.084,trim,layer,bogie)
    link('Bogie / outer rib',(-.45,inside+side*.050,.469),
         (-.84,inside+side*.05,.353),.013,.027,graphite,layer,bogie)
    link('Rocker / outer rib',(.300,inside+side*.035,.611),
         (.652,inside+side*.035,.611),.015,.026,graphite,layer,rocker)
    cylinder('Chassis trunnion', (main[0],side*.543,main[2]),.101,.122,graphite,layer,root,axis=(0,1,0))
    cylinder('Rocker pivot cover', (main[0],inside+side*.031,main[2]),.091,.032,amber,layer,
             rocker,axis=(0,1,0))
    cylinder('Bogie pivot cover', (rear_joint[0],inside+side*.061,rear_joint[2]),.066,.03,graphite,
             layer,bogie,axis=(0,1,0))
    wire('Rocker motor harness', [(.23,inside+side*.071,.64),(.42,inside+side*.064,.665),
        (.637,inside+side*.064,.657),(.79,inside+side*.061,.46),(.928,inside,.378)],
        .006,graphite,layer,rocker)
    for end, stem, assembly in [('Front',front,rocker),('Center',middle,bogie),('Rear',rear,bogie)]:
        center = (stem[0],wheel_y,stem[2])
        cylinder(end+' / spindle sleeve', (stem[0],.642*side,stem[2]),.078,.177,
                 graphite,layer,assembly,axis=(0,1,0))
        axle = empty(side_name+' / '+end+' wheel spin',center,layer,assembly,size=.082)
        wheel_pivots.append(axle)
        spring_wheel(side_name+' '+end,center,axle,side,layer)

# Solar cells sit clear of the cassette rails.
for index,(x,width,rows) in enumerate([(.560,.300,5),(-.91,.248,3)]):
    box('Fixed photovoltaic panel / backing', (x,0,.952),(width,.790,.027),trim,power,.014)
    box('Fixed photovoltaic panel / substrate', (x,0,.968),(width-.018,.773,.01),dark_blue,power,.01)
    pitch_x, pitch_y = (width-.031)/rows, .750/10
    for row in range(rows):
        for col in range(10):
            a=x+(row-(rows-1)/2)*pitch_x
            b=(col-4.5)*pitch_y
            box('Solar cell', (a,b,.975),(pitch_x-.004,pitch_y-.004,.007),
                cells[(row+col+index)%3], power,.003)
            for offset in (-.019,.019):
                box('Solar cell trace',(a,b+offset,.979),(pitch_x-.008,.0016,.0014),busbar,power,0)
    for y in (-.384,.384):
        box('Photovoltaic perimeter rail', (x,y,.975),(width-.008,.018,.019),graphite,power,.005)

# Self-aligning cassette interface study
for y in (-.329,.329):
    box('Cassette rail / base',(-.262,y,.952),(1.03,.089,.051),graphite,payload,.009)
    box('Cassette rail / wear face',(-.262,y,.981),(1.03,.060,.009),trim,payload,.004)
    for x in (-.63,.101):
        cylinder('Tapered alignment pin', (x,y,1.002), .026,.044,bright_metal,payload,
                 sides=16,bevel=.010)
        pass
cassette = empty('Cargo cassette | exploded view control',(-.26,0,1.006),payload,root)
base = stepped_shell('Cassette / shock-isolated base', [(-.009,-.492,.492,.354,.06),
               (.026,-.508,.508,.367,.066),(.067,-.500,.500,.36,.064)],graphite,payload,
              at=(-.26,0,1.006),parent=cassette)
bolts = []
for side in (-1,1):
    y=side*.329
    pad = box('Cassette / wear pad',(-.262,y,.99125),(.975,.067,.0115),trim,payload,.002,cassette)
    for x in (-.63,.101):
        for receiver in (base,pad):
            bore(receiver,(x,y,1.002),(0,0,1),.029,.115)
        pivot_x = x+.088
        housing=box('Lock / actuator housing',(pivot_x,side*.437,1.029),(.093,.099,.088),graphite,payload,.009)
        bore(housing,(pivot_x,side*.437,1.029),(0,1,0),.018,.14)
        box('Lock / mounting foot',(pivot_x,side*.435,.960),(.115,.105,.056),trim,payload,.005)
        bore(base,(pivot_x,side*.350,1.029),(0,1,0),.017,.105)
        pin=cylinder('Lock / retracting bolt',(pivot_x,side*.382,1.029),.014,.090,bright_metal,payload,axis=(0,1,0))
        bolts.append((pin,side))
        for key,offset in [(1,0),(22,.063),(112,.063),(163,.063),(180,0)]:
            pin.location.y=side*(.382+offset)
            pin.keyframe_insert(data_path='location',frame=key)
        box('Lock / actuator stripe',(pivot_x,side*.437,1.075),(.058,.064,.006),amber,payload,.002)
stepped_shell('Cassette / enclosure', [(0,-.464,.464,.33,.072),
               (.036,-.50,.50,.367,.08),(.235,-.50,.50,.367,.08),
               (.278,-.46,.46,.332,.078)],amber,payload,at=(-.26,0,1.052),parent=cassette)
stepped_shell('Cassette / lid and perimeter seal', [(0,-.479,.479,.349,.083),
               (.038,-.472,.472,.341,.084)],amber_dark,payload,at=(-.26,0,1.324),
              radius=.014,parent=cassette)
box('Cassette / lid panel',(-.26,0,1.365),(.82,.510,.026),amber,payload,.018,cassette)
for x in (-.63,.101):
    for side in (-1,1):
        y = side*.346
        box('Cassette / corner guard',(x,y,1.187),(.097,.049,.251),amber_dark,payload,.013,cassette)
        box('Cassette / latch pocket',(x,side*.374,1.266),(.061,.018,.073),graphite,payload,.009,cassette)
        box('Cassette / latch handle',(x,side*.389,1.271),(.032,.013,.044),trim,payload,.005,cassette)
    box('Cassette / lid reinforcement',(x,0,1.386),(.086,.58,.033),graphite,payload,.009,cassette)
    for y in (-.166,.166):
        cylinder('Cargo tie-down socket',(x,y,1.407),.032,.013,trim,payload,cassette,
                 sides=18,bevel=.003)
        cylinder('Cargo tie-down socket insert',(x,y,1.415),.017,.005,graphite,payload,cassette,
                 sides=12,bevel=.002)
for side in (-1,1):
    face_rotation = (math.pi/2,0,0 if side < 0 else math.pi)
    label('Cassette side stencil','CARGO / 01',(-.26,side*.368,1.206),.058,ink,payload,
          face_rotation,cassette)
    label('Cassette interface stencil','UNLOCK BEFORE LIFT',(-.26,side*.368,1.155),.022,ink,payload,
          face_rotation,cassette)
for i in range(9):
    x=-.446+i*.045
    box('Lid stiffener',(x,0,1.383),(.016,.310,.016),amber_dark,payload,.004,cassette)

# Stereo camera mast, hazard cameras, and local communications
box('Mast / reinforced foot',(.86,0,.96),(.25,.239,.056),graphite,sensors,.020)
cylinder('Mast / yaw base',(.86,0,1.005),.103,.054,trim,sensors)
rod('Mast column',(.86,0,1.018),(.83,0,1.469),.063,graphite,sensors)
rod('Mast cable conduit',(.800,-.057,1.02),(.777,-.057,1.457),.014,trim,sensors)
for z in (1.07,1.28,1.43):
    cylinder('Mast / clamp ring',(.85-(z-1.07)*.06,0,z),.069,.031,trim,sensors)
box('Mast / stereo camera enclosure',(.856,0,1.489),(.213,.514,.14),ceramic,sensors,.027)
box('Mast / optical fascia',(.958,0,1.489),(.043,.453,.108),graphite,sensors,.020)
for y in (-.156,.156):
    cylinder('Stereo optical bezel',(.984,y,1.49),.046,.035,trim,sensors,axis=(1,0,0))
    cylinder('Stereo lens shroud',(1.007,y,1.49),.036,.018,graphite,sensors,axis=(1,0,0))
    cylinder('Stereo lens',(1.017,y,1.49),.027,.016,glass,sensors,axis=(1,0,0),bevel=.005)
    cylinder('Lens coating highlight',(1.024,y-.009,1.500),.007,.003,cyan,sensors,axis=(1,0,0))
box('Stereo mast status lamp',(.983,0,1.490),(.013,.038,.010),cyan,sensors,.004)
cylinder('Lidar / turntable',(.843,0,1.571),.071,.045,trim,sensors)
cylinder('Lidar / dark optical window',(.843,0,1.607),.066,.041,glass,sensors)
cylinder('Lidar / cap',(.843,0,1.636),.071,.025,ceramic,sensors)
for y in (-.355,.355):
    box('Low hazard camera / enclosure',(1.086,y,.704),(.079,.084,.051),graphite,sensors,.009)
    cylinder('Low hazard camera / lens',(1.130,y,.707),.020,.013,glass,sensors,
             axis=(1,0,0),bevel=.003)
for i,y in enumerate((-.442,.442)):
    x=-.919+i*.147
    cylinder('Local communications / mast base',(x,y,.959),.038,.047,trim,sensors)
    rod('Local communications / whip',(x,y,.976),(x-.06,y*1.12,1.425-i*.15),.0065,graphite,sensors)
    cylinder('Local communications / tip',(x-.06,y*1.12,1.425-i*.15),.010,.034,amber,sensors)

# An exploded pose illustrates the mechanical interfaces without simulating unloading.
for current, lift in [(1,0.0),(22,0.0),(76,.58),(112,.58),(163,0.0),(180,0.0)]:
    cassette.location.z = 1.006+lift
    cassette.keyframe_insert(data_path='location',frame=current,group='Exploded view')
for name,current in [('ASSEMBLED',1),('CASSETTE / EXPLODED VIEW',76),('SEATED / READY TO LOCK',163),('LOCKED',180)]:
    scene.timeline_markers.new(name,frame=current)
scene.frame_end = 180
scene.render.fps = 30
scene.frame_set(1)

# Procedural terrain and render lighting are kept outside the rover collection.
regolith = material('Lunar regolith | procedural',(.14,.126,.111),0,.91)
tree = regolith.node_tree
shader = tree.nodes.get('Principled BSDF')
coords = tree.nodes.new('ShaderNodeTexCoord')
variation = tree.nodes.new('ShaderNodeTexNoise')
variation.inputs['Scale'].default_value = 2.5
variation.inputs['Detail'].default_value = 5.0
tree.links.new(coords.outputs['Object'],variation.inputs['Vector'])
ramp = tree.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position = .19
ramp.color_ramp.elements[0].color = (.042,.036,.032,1)
ramp.color_ramp.elements[1].position = .83
ramp.color_ramp.elements[1].color = (.228,.200,.17,1)
tree.links.new(variation.outputs['Fac'],ramp.inputs[0])
tree.links.new(ramp.outputs[0],shader.inputs['Base Color'])
detail = tree.nodes.new('ShaderNodeTexNoise')
detail.inputs['Scale'].default_value = 116
detail.inputs['Detail'].default_value = 3
tree.links.new(coords.outputs['Object'],detail.inputs['Vector'])
bump = tree.nodes.new('ShaderNodeBump')
bump.inputs['Strength'].default_value = .38
bump.inputs['Distance'].default_value = .012
tree.links.new(detail.outputs['Fac'],bump.inputs['Height'])
tree.links.new(bump.outputs['Normal'],shader.inputs['Normal'])


def elevation(x,y):
    outside = min(1,max(0,(max(abs(x)/1.27,abs(y)/.95)-1)*2))
    relief = .22*noise.fractal(Vector((x*.47,y*.47,.5)),1,2,4)
    r = math.hypot(x+2.65,y-1.84)
    crater = -.16*math.exp(-(r/.74)**4)+.055*math.exp(-((r-.86)/.20)**2)
    return -.003+outside*(relief+crater)


grid = 121
verts = []
for j in range(grid):
    for i in range(grid):
        x,y = (i-(grid-1)/2)*.145,(j-(grid-1)/2)*.145
        verts.append((x,y,elevation(x,y)))
faces = [(a,a+1,a+1+grid,a+grid) for j in range(grid-1) for i in range(grid-1)
         for a in [j*grid+i]]
ground = mesh('Lunar analog terrain',verts,faces,terrain,regolith)
for face in ground.data.polygons:
    face.use_smooth = True
rng = random.Random(44)
for i in range(190):
    x,y = rng.uniform(-4.5,4.5),rng.uniform(-4.5,4.5)
    if abs(x)<1.39 and abs(y)<1.02:
        continue
    scale = rng.uniform(.23,1)**4*.17+.013
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=(x,y,elevation(x,y)))
    rock = bpy.context.object
    rock.name = 'Regolith fragment'
    for layer in list(rock.users_collection):
        layer.objects.unlink(rock)
    terrain.objects.link(rock)
    rock.data.materials.append(regolith)
    rock.scale = (scale*rng.uniform(1,1.55),scale,scale*rng.uniform(.45,.86))
    rock.rotation_euler = (rng.random()*.5,rng.random()*.5,rng.random()*math.tau)
    for vert in rock.data.vertices:
        vert.co *= rng.uniform(.79,1.16)


def target(obj, point):
    obj.rotation_euler = (Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()


def camera(name, at, focus, scale):
    data = bpy.data.cameras.new(name)
    data.type = 'ORTHO'
    data.ortho_scale = scale
    obj = add_object(name,data,studio,at)
    target(obj,focus)
    return obj


hero = camera('Hero / three quarter',(3.05,-6.6,3.12),(.0,0,.75),3.77)
camera('Inspection / overhead',(0,0,6.0),(0,0,0),3.19)
cargo_camera = camera('Cargo interface / three quarter',(-2.65,-5.7,3.35),(-.17,0,1.00),3.90)
scene.camera = hero


def light(name, at, focus, energy, size, color):
    data = bpy.data.lights.new(name,'AREA')
    data.energy = energy
    data.shape = 'DISK'
    data.size = size
    data.color = color
    obj = add_object(name,data,studio,at)
    target(obj,focus)


light('Key / warm sunlight',(1.6,-3.7,3.8),(0,0,.4),530,1.25,(1,.89,.75))
light('Fill / cool bounce',(-1.6,-3.5,1.9),(0,0,.7),110,3.1,(.66,.8,1))
light('Rim / hard sunlight',(-2.7,3.3,3.5),(0,0,.6),380,1.05,(.87,.92,1))
light('Solar cell highlight',(4.3,.6,2.7),(.1,0,.7),180,2.0,(.73,.83,1))
scene.world = bpy.data.worlds.new('Low ambient light')
scene.world.use_nodes = True
scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value = (.23,.28,.42,1)
scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = .22
scene.render.engine = 'CYCLES'
scene.cycles.samples = 16 if draft else 40
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
scene.render.resolution_x = 1800
scene.render.resolution_y = 1275
scene.render.resolution_percentage = 48 if draft else 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.render.filepath = '//Kestrel-R2-assembled.png'

notes = bpy.data.texts.new('START HERE | Kestrel design notes')
notes.write("""KESTREL / 01
Lunar surface mobility concept for uncrewed, short-haul cargo transfer

BLENDER
The KESTREL collection contains the whole rover. Toggle LUNAR STAGE to
isolate it. Subassemblies have separate geometry and editable materials.
X is forward and Z is up. Scene units are metres. The wheel diameter is
approximately 0.62 m. The design envelope is about 2.49 x 1.74 x 1.65 m.

Frame 1 shows the vehicle assembled. Frame 76 raises the cargo cassette
to reveal the guide rails, alignment pins and retainers. This is an
exploded view for inspection. An unloading machine is not modeled.
Named cameras provide a three-quarter view, overhead view, and a view of
the cargo interface. The rocker, bogie and wheel empties provide local
pivots for posing. Steering, suspension travel limits, a differential
and all dynamic behavior require engineering and simulation.

DESIGN QUESTIONS
The working assumption is a surface outpost with a sheltered service
station and a separate mechanism that lowers the cassette onto the
guides. The hub covers indicate areas for dust seals. Solar cells and
radiator fins show proposed placements. Size the power and thermal
systems before deciding how long the rover can operate or survive in
shadow. Establish allowable payload, loaded center of gravity, drawbar
pull, slip on slopes, charge budget, night survival and lost-link behavior.
Model dimensions are illustrative. There are no validated operating
figures, flight-certified parts or fabrication tolerances in this file.

SOURCE AND AI DISCLOSURE
NASA Moon Base Challenge, Surface Mobility
https://moonbasechallenge.org/surface-mobility/
NASA Moon Base Challenge rules, including AI disclosure in §8.6
https://moonbasechallenge.org/rules/
OpenAI Codex generated the initial rover model, render and scene setup
from the student's request and the Surface Mobility brief. Adapt this
disclosure if your team uses or modifies the model in its submission.
""")

notes.write("""
REVISION 2 / Claude reviewed the first design and its renders. Codex implemented
wear pads, bored pin receivers, animated capture bolts, rocker clearances,
internal differential packaging and revised solar envelopes. Fixed spindle
geometry assumes differential-speed skid steering; scrub remains to be tested.
ChatGPT image generation supplied concept sketches. See the R2 packet for tests.
""")
scene.frame_set(1)
records=[]
for name,shape in cad_parts.items():
    ob=bpy.data.objects[name]
    if name.startswith(('Solar cell','Lens coating','Captive shell fastener')): continue
    shape.update(name=name, group=ob.users_collection[0].name, matrix=[list(row) for row in ob.matrix_world], color=list(ob.data.materials[0].diffuse_color)[:3])
    records.append(shape)
(Path(__file__).parent/'geometry.json').write_text(json.dumps(records))
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active = root
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type != 'VIEW_3D':
            continue
        space = area.spaces.active
        space.region_3d.view_rotation = hero.rotation_euler.to_quaternion()
        space.region_3d.view_distance = 4.32
        space.region_3d.view_location = (0,0,.73)
        space.region_3d.view_perspective = 'ORTHO'
        space.overlay.show_overlays = False
        space.shading.type = 'SOLID'
        space.shading.color_type = 'MATERIAL'
        space.shading.show_cavity = True
        space.shading.cavity_type = 'BOTH'
        space.shading.show_shadows = True

assert len(wheel_pivots) == 6 and len(rocker_pivots) == 2
assert abs(cassette.location.z-1.006)<.0001
scene.frame_set(76)
assert abs(cassette.location.z-1.586)<.0001
scene.frame_set(1)
if draft:
    scene.render.filepath = str(Path(__file__).resolve().parent/'R2-draft.png')
else:
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output/'Kestrel-R2.blend'),compress=True)
bpy.ops.render.render(write_still=True)
if not draft:
    scene.frame_set(76)
    scene.camera = cargo_camera
    scene.render.resolution_percentage = 80
    scene.render.filepath = '//Kestrel-R2-interface.png'
    bpy.ops.render.render(write_still=True)
