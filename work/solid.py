import sys,json,math
from pathlib import Path
w=Path(__file__).parent.resolve()
sys.path.insert(0,str(w/'cad-libs'))
from OCP.gp import gp_Pnt,gp_Vec,gp_Dir,gp_Ax1,gp_Ax2,gp_Trsf
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder,BRepPrimAPI_MakeRevol
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace,BRepBuilderAPI_Transform
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut,BRepAlgoAPI_Common
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.STEPControl import STEPControl_Writer,STEPControl_AsIs,STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Compound
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
out=w.parent/'outputs/Kestrel-R2'
def point(v):return gp_Pnt(*(i*1000 for i in v))
def polygon(points):
    builder=BRepBuilderAPI_MakePolygon()
    for p in points: builder.Add(point(p))
    builder.Close()
    return builder.Wire()
def cyl(center,axis,r,h):
    start=[center[i]-axis[i]*h/2 for i in range(3)]
    return BRepPrimAPI_MakeCylinder(gp_Ax2(point(start),gp_Dir(*axis)),r*1000,h*1000).Shape()
def make(p):
    k=p['kind']
    if k=='box':
        sizes=p['size']
        s=BRepPrimAPI_MakeBox(point([-v/2 for v in sizes]),*(v*1000 for v in sizes)).Shape()
    elif k=='cylinder':s=cyl([0,0,0],[0,0,1],p['radius'],p['depth'])
    elif k=='wheel':
        wire=polygon([(r,y,0) for y,r in p['profile']])
        s=BRepPrimAPI_MakeRevol(BRepBuilderAPI_MakeFace(wire).Face(),gp_Ax1(gp_Pnt(),gp_Dir(0,1,0))).Shape()
    else:
        loft=BRepOffsetAPI_ThruSections(True,True)
        for z,a,b,y,c in p['sections']:
            loft.AddWire(polygon([(x,t,z) for x,t in [(a+c,-y),(b-c,-y),(b,-y+c),(b,y-c),(b-c,y),(a+c,y),(a,y-c),(a,-y+c)]]))
        loft.Build()
        s=loft.Shape()
    for hole in p.get('bores',[]):
        s=BRepAlgoAPI_Cut(s,cyl(hole['center'],hole['axis'],hole['radius'],hole['depth'])).Shape()
    mat=p['matrix']
    transform=gp_Trsf()
    transform.SetValues(*[v*(1000 if j==3 else 1) for row in mat[:3] for j,v in enumerate(row)])
    return BRepBuilderAPI_Transform(s,transform,True).Shape()
rows=json.loads((w/'geometry.json').read_text())
parts={}
groups={}
builder=BRep_Builder()
for row in rows:
    shape=make(row)
    assert BRepCheck_Analyzer(shape).IsValid(),row['name']
    parts[row['name']]=shape
    group=row['group']
    if group not in groups:
        groups[group]=TopoDS_Compound()
        builder.MakeCompound(groups[group])
    builder.Add(groups[group],shape)
writer=STEPControl_Writer()
for group in groups.values():writer.Transfer(group,STEPControl_AsIs)
filename=str(out/'Kestrel-R2.step')
assert writer.Write(filename)==IFSelect_RetDone
reader=STEPControl_Reader()
assert reader.ReadFile(filename)==IFSelect_RetDone
reader.TransferRoots()
exp=TopExp_Explorer(reader.OneShape(),TopAbs_SOLID)
count=0
while exp.More():count+=1;exp.Next()
assert count==len(parts),(count,len(parts))
base=parts['Cassette / shock-isolated base']
def volume(s):
    props=GProp_GProps()
    BRepGProp.VolumeProperties_s(s,props)
    return abs(props.Mass())
def byname(name):return [s for n,s in parts.items() if n.startswith(name)]
mating=[volume(BRepAlgoAPI_Common(base,s).Shape()) for s in byname('Tapered alignment pin')+byname('Lock / retracting bolt')]
assert len(mating)==8 and max(mating)<.01,mating
gaps=[min(BRepExtrema_DistShapeShape(p,r).Value() for r in byname('Cassette rail / wear face')) for p in byname('Cassette / wear pad')]
assert max(gaps)<.01,gaps
(w/'cad-results.json').write_text(json.dumps(dict(solids=count,groups=len(groups),max_overlap_mm3=max(mating),pad_gap_mm=max(gaps))))
