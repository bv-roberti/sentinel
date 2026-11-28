"""Connect residual ground islands to In1.Cu without altering signal routing."""
from pathlib import Path
import json
import pcbnew as p
R=Path(__file__).resolve().parent
b=p.LoadBoard(str(R/'cad/sentinel-mini.kicad_pcb'));mm=p.FromMM
layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu]
g=b.FindNet('GND').GetNetCode()
items=[x for f in b.GetFootprints() for x in f.Pads()]+list(b.GetTracks())
obs=[x.GetEffectiveShape(l) for x in items if x.GetNetCode()!=g for l in layers if x.IsOnLayer(l)]
zones=list(b.Zones())+[z for f in b.GetFootprints() for z in f.Zones()]
keep=[z.GetBoundingBox() for z in zones if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
tracks={t.m_Uuid.AsString():t for t in b.GetTracks()}
report=json.loads((R/'reports/drc.json').read_text())
added=[]
for error in report['unconnected_items']:
    assert all('[GND]' in i['description'] for i in error['items'])
    for item in error['items']:
        t=tracks[item['uuid']];a=t.GetStart();z=t.GetEnd()
        for fraction in [0,1,.5,.25,.75]:
            point=p.VECTOR2I(round(a.x+(z.x-a.x)*fraction),round(a.y+(z.y-a.y)*fraction))
            shape=p.SHAPE_CIRCLE(point,mm(.3))
            if any(s.Collide(shape,mm(.151)) for s in obs):continue
            box=p.BOX2I(p.VECTOR2I(point.x-mm(.3),point.y-mm(.3)),p.VECTOR2I(mm(.6),mm(.6)))
            if any(k.Intersects(box) for k in keep):continue
            via=p.PCB_VIA(b);via.SetPosition(point);via.SetWidth(mm(.6));via.SetDrill(mm(.3));via.SetViaType(p.VIATYPE_THROUGH);via.SetLayerPair(p.F_Cu,p.B_Cu);via.SetNetCode(g);b.Add(via)
            added.append((p.ToMM(point.x),p.ToMM(point.y)));break
        else:print('No safe via candidate on',item)
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'cad/sentinel-mini.kicad_pcb'),b)
print('Ground vias:',added)
