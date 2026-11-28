"""Export native CAD manufacturing REVIEW files, without releasing fabrication."""
from pathlib import Path
import csv, hashlib, json, subprocess, sys, zipfile
ROOT=Path(__file__).resolve().parent
CLI=Path(sys.executable).with_name('kicad-cli.exe')
OUT=ROOT/'exports'; OUT.mkdir(exist_ok=True)
GER=OUT/'gerbers'; GER.mkdir(exist_ok=True)
BOARD=ROOT/'cad/sentinel-mini.kicad_pcb'
def run(*args):subprocess.run([str(CLI),*map(str,args)],check=True)
run('pcb','export','gerbers','--output',str(GER)+'/', '--layers','F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts','--use-drill-file-origin',BOARD)
run('pcb','export','drill','--output',str(GER)+'/', '--format','excellon','--drill-origin','plot','--excellon-separate-th',BOARD)
run('pcb','export','pos','--output',OUT/'positions-kicad.csv','--format','csv','--units','mm','--use-drill-file-origin','--exclude-dnp',BOARD)
parts=json.loads((ROOT/'design.json').read_text())['parts']
fitted={x['ref']:x for x in parts if not x['dnp'] and not x['ref'].startswith('TP')}
with (OUT/'BOM-review.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['Designator','Comment','Footprint','Quantity','Manufacturer Part Number','Sourcing status'])
    for ref,x in fitted.items():
        w.writerow([ref,x['value'],x['footprint'],1,x['mpn'], x.get('sourcing_status', 'Verify availability and land pattern' if x['mpn'] else 'BLOCKED: exact MPN/tolerance/rating selection required')])
with (OUT/'positions-kicad.csv').open(newline='',encoding='utf-8-sig') as f:positions=list(csv.DictReader(f))
with (OUT/'CPL-review.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
    for row in positions:
        if row['Ref'] in fitted:w.writerow([row['Ref'],row['PosX'],row['PosY'],'Top' if row['Side']=='top' else 'Bottom',row['Rot']])
notice='''SENTINEL MINI A0 — ENGINEERING REVIEW ONLY — DO NOT ORDER

30 x 40 mm, four copper layers, nominal 1.0 mm thickness.
Order: F.Cu / In1.Cu GND / In2.Cu / B.Cu.
Gerber X2 copper/mask/paste/silk/outline plus Excellon PTH/NPTH drill.
Gerbers, drill and CPL share lower-left board origin; coordinates in mm.
CPL uses KiCad rotations and bottom coordinates as viewed from TOP.
Assembler must map rotations against package pin 1 in assembly drawings.
DNP C9,C10,C13,C14 and bare copper test points are excluded from BOM/CPL.

Not a released manufacturing package. See ../VALIDATION.md and reports.
Passive qualification, RF stack-up/impedance, battery current margin and charger
temperature-window correction, package verification, assembly stencil/thermal
vias, electrical/RF review, firmware and physical tests remain required.
See INTEGRATED_PROTOTYPE.md. No production credentials.
'''
(OUT/'READ-ME-DO-NOT-ORDER.txt').write_text(notice,encoding='utf-8')
(GER/'READ-ME-DO-NOT-ORDER.txt').write_text(notice,encoding='utf-8')
for side,layers in [('top','F.Cu,F.Fab,F.SilkS,Edge.Cuts'),('bottom','B.Cu,B.Fab,B.SilkS,Edge.Cuts')]:
    run('pcb','export','svg','--output',ROOT/f'preview/board-{side}.svg','--layers',layers,'--mode-single','--fit-page-to-board','--exclude-drawing-sheet',BOARD)
with zipfile.ZipFile(OUT/'sentinel-mini-A0-GERBERS-DRAFT-DO-NOT-ORDER.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted(GER.iterdir()):z.write(f,f.name)
manifest={str(f.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(f.read_bytes()).hexdigest() for folder in ['cad','reports','exports/gerbers'] for f in (ROOT/folder).rglob('*') if f.is_file() and not f.name.endswith('.kicad_prl')}
(OUT/'SHA256.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('Exported review package:',OUT)
