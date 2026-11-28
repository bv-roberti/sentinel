"""Generate editable enclosure and fit-study solids; not released tooling.

Uses Open Cascade installed in an isolated task cache. Component envelopes are not
vendor STEP models. No RF performance or battery qualification is implied.
"""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path.home() / '.cache/sentinel-mechanical-python'))
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Compound
from OCP.gp import gp_Pnt, gp_Ax2, gp_Dir
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone
from OCP.StlAPI import StlAPI_Writer

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'mechanical'
OUT.mkdir(exist_ok=True)
W, L, H, WALL = 48.0, 70.0, 28.5, 1.5


class Solid:
    def __init__(self, shape): self.shape = shape
    def cut(self, other): return Solid(BRepAlgoAPI_Cut(self.shape,other.shape).Shape())
    def union(self, other): return Solid(BRepAlgoAPI_Fuse(self.shape,other.shape).Shape())

def box(x, y, z, dx, dy, dz):
    return Solid(BRepPrimAPI_MakeBox(gp_Pnt(x,y,z),dx,dy,dz).Shape())

def cylinder(x,y,z,r,h):
    return Solid(BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x,y,z),gp_Dir(0,0,1)),r,h).Shape())

def export_step(shape,path):
    writer=STEPControl_Writer()
    assert writer.Transfer(shape,STEPControl_AsIs)==IFSelect_RetDone
    assert writer.Write(str(path))==IFSelect_RetDone


outer = box(0, 0, 0, W, L, H - WALL)
inner = box(WALL, WALL, WALL, W-2*WALL, L-2*WALL, H)
base = outer.cut(inner)
# USB-C opening. Exact connector model and cable overmold must be fit checked.
base = base.cut(box(10.5, -1, 4.5, 11, WALL+2, 5))
# Board edge ledges support the board perimeter; clamp/clearance review pending.
for x in (8.0, 38.8):
    base = base.union(box(x, 4, WALL, 1.2, 36, 3.5))
# Removable cradle rests on side shelves rather than loading PCB components.
for x in (4.0, 42.5):
    base = base.union(box(x, 4, WALL, 1.5, 40, 8.1))
lid = box(0, 0, H-WALL, W, L, WALL)
lip = box(1.8, 1.8, H-3.5, W-3.6, L-3.6, 2).cut(
    box(2.8, 2.8, H-3.6, W-5.6, L-5.6, 2.2))
lid = lid.union(lip)
# Four nylon M2 screws; pilot diameters need print/process verification.
# Nonmetal hardware avoids placing metal immediately beside GNSS/LTE elements.
for x in (2.5, W-2.5):
    for y in (2.5, L-2.5):
        boss = cylinder(x,y,0,2,H-WALL)
        pilot = cylinder(x,y,H-10,.8,9)
        base = base.union(boss).cut(pilot)
        hole = cylinder(x,y,H-4,1.15,5)
        lid = lid.cut(hole)
cradle = box(4, 4, 9.6, 40, 40, .6)
# Only the end barriers touch the pack allowance; no preload is designed in.
for y in (3.2, 44.0):
    cradle = cradle.union(box(7.5, y, 9.6, 33, .8, 3))

parts = {
    'pcb_envelope': (box(9, 3, 5, 30, 40, 1), (0.1, .4, .2)),
    'top_component_allowance': (box(9, 4, 6, 30, 38, 3.5), (.4, .4, .4)),
    'bottom_component_allowance': (box(9, 4, 2.5, 30, 38, 2.5), (.4, .4, .4)),
    'battery_allowance_NOT_APPROVED_SKU': (box(8, 4, 10.2, 32, 40, 6), (.65, .68, .7)),
    'GNSS_FXP611_envelope': (box(5, 4, 26.5, 38, 37, .15), (.1, .2, .3)),
    'LTE_FXP40_envelope': (box(2.7, 51, 26.5, 42.6, 12.1, .15), (.1, .2, .3)),
}
builder=BRep_Builder()
assembly=TopoDS_Compound()
builder.MakeCompound(assembly)
for solid in [base,lid,cradle]+[v[0] for v in parts.values()]:
    builder.Add(assembly,solid.shape)
for name, solid in [('base',base),('lid',lid),('battery-cradle',cradle)]:
    assert BRepCheck_Analyzer(solid.shape).IsValid(), name
    export_step(solid.shape,OUT / f'{name}-FIT-STUDY.step')
    BRepMesh_IncrementalMesh(solid.shape,.05)
    assert StlAPI_Writer().Write(solid.shape,str(OUT / f'{name}-FIT-STUDY.stl'))
export_step(assembly,OUT / 'integrated-assembly-FIT-STUDY.step')

# Report geometric envelopes only; intentionally no assertion of full fit.
report = {
    'status': 'FIT STUDY ONLY - NOT A QUALIFIED ENCLOSURE',
    'outer_mm': [W,L,H], 'pcb_mm': [30,40,1],
    'battery_reserved_mm': [32,40,6],
    'battery_sku_approved': False,
    'gnss_to_battery_envelope_clearance_mm': 26.5-(10.2+6),
    'gnss_to_lte_edge_gap_mm': 51-(4+37),
    'solid_validity': True,
    'outstanding': ['Battery swelling allowance from actual supplier',
        'Real component and U.FL/cable interference',
        'Cradle removal, harness strain relief and pack retention',
        'Lid retention, USB plug/port seal and weatherproof mounting',
        'RF detuning and GNSS/LTE coexistence in complete assembly'],
}
assert report['gnss_to_battery_envelope_clearance_mm'] >= 10
(OUT / 'fit-report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
