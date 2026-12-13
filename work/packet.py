"""Draw the concept review and dimensioned plates on landscape A3."""
import json, textwrap
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A3,landscape
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
w=Path(__file__).resolve().parent
out=w.parent/'outputs/Kestrel-R2'
motion=json.loads((w/'motion.json').read_text())
cad=json.loads((w/'cad-results.json').read_text())
W,H=landscape(A3)
c=Canvas(str(out/'Kestrel-design-and-beta.pdf'),pagesize=(W,H))
c.setTitle('Kestrel R2 | Design review and drawings')
ink='#192f40'; muted='#526a78';accent='#ba4c13';teal='#006a72'
def text(x,y,t,size=12,color=ink,bold=False):
    c.setFillColor(HexColor(color));c.setFont('Helvetica-Bold' if bold else 'Helvetica',size);c.drawString(x,y,t)
def line(x,y,a,b,color=muted):
    c.setStrokeColor(HexColor(color));c.setLineWidth(.85);c.line(x,y,a,b)
def head(num,title,sub):
    text(40,H-42,'KESTREL   /   SURFACE MOBILITY',12,teal,True)
    text(W-135,H-42,'R2    /    '+num,12,teal,True)
    text(40,H-98,title,34,ink,True);text(40,H-125,sub,14,muted)
    line(40,38,W-40,38);text(40,21,'KESTREL     /     CONCEPT ENGINEERING     /     DEC 2026',9,muted)
def para(x,y,heading,body,limit=58):
    text(x,y,heading,17,teal,True)
    for i,t in enumerate(textwrap.wrap(body,limit)):text(x,y-26-i*19,t,13)
def pic(path,x,y,width,height):
    c.drawImage(str(path),x,y,width,height,mask='auto',preserveAspectRatio=True,anchor='c')
def dim(x1,y1,x2,y2,label):
    line(x1,y1,x2,y2,teal)
    if y1==y2:
        for x in (x1,x2):line(x-3,y1-5,x+3,y1+5,teal)
        text((x1+x2)/2-28,y1+6,label,11,teal,True)
    else:
        for y in (y1,y2):line(x1-5,y-3,x1+5,y+3,teal)
        c.saveState();c.translate(x1-7,(y1+y2)/2-24);c.rotate(90);text(0,0,label,11,teal,True);c.restoreState()
head('01','A cassette carrier for short lunar routes','Concept of operations  /  Uncrewed transport between a staging point and a serviced outpost.')
pic(out/'Kestrel-R2-assembled.png',40,120,684,566)
para(755,657,'Load at a stationary dock','A separate handling device lowers the cassette. Four pins locate bored receivers. Wear pads transfer its weight to the deck rails. Four side bolts capture the cassette before travel.',48)
para(755,470,'Travel and stop','Proposed control uses stereo and lidar to check the route and encoders to detect slip. Differential wheel speed steers the rover. On a lost link, stop, retain the cargo and wait for a local route or communications recovery.',48)
para(755,260,'Operate within a power budget','Solar cells and a proposed battery support daylight sorties. Return to a powered shelter before extended darkness. Battery capacity, station availability, heater demand, range and speed need measurement.',48)
c.showPage()
head('02','General arrangement','Third-angle orthographic views  /  Dimensions in millimetres  /  Scale 1:15 when printed on A3 at 100%.')
scale=mm/15
size=3050*scale
for cx,name in [(300,'plan'),(885,'side')]:
    cy=460
    pic(w/(name+'.png'),cx-size/2,cy-size*1000/1350/2,size,size*1000/1350)
    text(cx-65,700,'PLAN VIEW' if name=='plan' else 'STARBOARD VIEW',14,teal,True)
dim(300-.931*1000*scale,230,300+.935*1000*scale,230,'1866 axle span')
dim(73,460-751*scale,73,460+751*scale,'1502 track')
dim(885-.931*1000*scale,250,885-.166*1000*scale,250,'765')
dim(885-.166*1000*scale,250,885+.935*1000*scale,250,'1101')
for x in [-931,-166,935]:
    px=885+x*scale;line(px,253,px,460+(-800+310)*scale)
text(64,155,'AXES',12,teal,True);text(64,130,'+X points toward the camera mast. +Z points up. Track is measured between wheel center planes.',14)
text(64,93,'Approximate assembled envelope   2.49 m long  /  1.75 m wide  /  1.65 m tall.',15,ink,True)
c.showPage()
head('03','Cassette mounting pattern','Interface control drawing  /  Nominal dimensions in mm  /  Dimensioned rail plan and exploded assembly view.')
x0,y0=293,454
sc=.40
def rect(x,y,a,b,col=ink):
    c.setStrokeColor(HexColor(col));c.rect(x,y,a,b)
def xy(x,y):return x0+(x+262)*sc,y0+y*sc
for y in (-329,329):
    rx,ry=xy(-777,y-44.5);rect(rx,ry,1030*sc,89*sc)
    for x in (-630,101):
        px,py=xy(x,y);c.circle(px,py,29*sc);c.circle(px,py,26*sc)
        lx,ly=xy(x+88,437*(1 if y>0 else -1))
        rect(lx-46.5*sc,ly-49.5*sc,93*sc,99*sc,teal)
for x in (-630,101):
    px,_=xy(x,0);line(px,y0+329*sc,px,682)
dim(xy(-630,0)[0],677,xy(101,0)[0],677,'731 pitch')
dim(53,xy(0,-329)[1],53,xy(0,329)[1],'658 pitch')
text(74,198,'PLAN   /   0.40 pt per mm',12,teal,True)
text(74,165,'Four guide pins, diameter 52. Four receiver bores, diameter 58.',13)
text(74,140,'Each side-lock axis sits 88 mm forward of its guide pin.',13)
text(74,115,'Rail length 1030. Wear-face width 60. Lock travel 63.',13)
pic(out/'Kestrel-R2-interface.png',565,246,582,410)
para(594,230,'Transverse fit through a side lock','A 28 mm bolt enters a 34 mm side bore at 1029 mm above the ground datum. Its inward tip moves from |Y| = 337 mm when locked to 400 mm when released. The maximum cassette base half-width is 367 mm.',67)
text(74,65,'Concept layout. Manufacturing tolerances, lead-ins, materials, dust seals and actuator sizing require bench testing.',12,muted)
c.showPage()
head('04','Digital beta results','Tests on the R2 Blender scene and neutral CAD solids. Counts describe the cases actually run.')
items=[
('01   STEP round trip',f'{cad["solids"]} individual solids passed Open CASCADE shape validation before export. Reading the finished STEP returned the same solid count across {cad["groups"]} exported groups. Fine render details, text and wiring are omitted from the CAD exchange model.'),
('02   Docking fit',f'At the seated pose, the four guide pins and four side bolts had zero common solid volume with the bored cassette base. Both wear pads met a wear face at nominal zero gap. This checks ideal geometry before tolerance and dust allowances.'),
('03   Release sequence',f'{motion["frames"]} integer animation frames sampled. Whenever the cassette was lifted, all four bolt tips had cleared the base. Frames 1, 22, 76, 163 and 180 show locked, released, lifted, reseated and relocked states.'),
('04   Suspension sweep',f'{motion["pose_count"]} rocker/bogie angle combinations, with rocker angles spanning -20 to +20 degrees and bogie angles spanning -25 to +25. The {motion["collision_objects"]} tested links and wheel barrels had zero surface intersections with the thermal shell and avionics tub. Covers, harnesses, full self-collision and loaded deflection remain open.')]
for i,(a,b) in enumerate(items):para(55,659-i*135,a,b,146)
text(55,90,'Next physical beta: cycle a dusty pin-and-bolt mock-up, then drive a weighted scale chassis on a tilt bed and measure slip, current and tip margin.',13,muted)
c.showPage()
head('05','Concept sketches and provenance','Early visual studies of the carrier, lift-off cassette and rocker-bogie arrangement.')
pic(out/'Kestrel-sketches.png',40,190,800,505)
para(858,641,'Design review','Claude reviewed the first model and renders. It identified a floating cassette, missing receiver bores, limited rocker clearance and a mast / solar-panel overlap.',37)
para(858,409,'Implementation','Codex built and revised the Blender model, generated the CAD exchange model and drawings, and ran the digital checks. ChatGPT image generation produced the concept sketch sheet.',37)
text(55,135,'Project basis: NASA Moon Base Challenge / Surface Mobility',15,ink,True)
for y,url in [(107,'https://moonbasechallenge.org/surface-mobility/'),(83,'https://moonbasechallenge.org/rules/')]:
    text(55,y,url,12,teal);c.linkURL(url,(55,y-2,400,y+13))
c.showPage();c.save()

