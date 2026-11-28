"""Package and check flat Gerber/drill files for PCBWay engineering review."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parent
GER = ROOT / 'exports/gerbers'
layers = {
    'F_Cu.gtl': 'Copper,L1,Top', 'In1_Cu.g1': 'Copper,L2,Inr',
    'In2_Cu.g2': 'Copper,L3,Inr', 'B_Cu.gbl': 'Copper,L4,Bot',
    'F_Mask.gts': 'Soldermask,Top', 'B_Mask.gbs': 'Soldermask,Bot',
    'F_Silkscreen.gto': 'Legend,Top', 'B_Silkscreen.gbo': 'Legend,Bot',
    'F_Paste.gtp': 'Paste,Top', 'B_Paste.gbp': 'Paste,Bot',
    'Edge_Cuts.gm1': 'Profile',
}
files = []
for suffix, function in layers.items():
    path = GER / ('sentinel-mini-' + suffix)
    content = path.read_text()
    assert '%TF.FileFunction,' + function in content, path.name
    assert 'M02*' in content and '%MOMM*%' in content, path.name
    if suffix != 'B_Silkscreen.gbo':
        assert 'D01*' in content or 'D03*' in content, path.name
    files.append(path)
for kind in ['PTH', 'NPTH']:
    path = GER / f'sentinel-mini-{kind}.drl'
    content = path.read_text()
    assert 'M48' in content and 'METRIC' in content and 'M30' in content
    assert 'T1' in content, path.name
    files.append(path)
job = GER / 'sentinel-mini-job.gbrjob'
for entry in json.loads(job.read_text())['FilesAttributes']:
    assert (GER / entry['Path']).is_file(), entry['Path']
files.append(job)
readme = '''SENTINEL MINI A0 - PCBWAY ENGINEERING REVIEW ONLY
NOT APPROVED FOR FABRICATION OR ASSEMBLY

All Gerber and Excellon files are at the ZIP root, exported from the saved KiCad board.
Board outline: sentinel-mini-Edge_Cuts.gm1 (KiCad Edge.Cuts / profile).
Use this profile for routing the 30 x 40 mm board, not silkscreen or courtyard.
There is no separate fabrication keepout Gerber. If an additional keepout drawing
is required, please identify the feature and purpose before CAM modification.

Layer order: F_Cu.gtl / In1_Cu.g1 / In2_Cu.g2 / B_Cu.gbl.
Top/bottom soldermask: F_Mask.gts / B_Mask.gbs.
Top/bottom silkscreen: F_Silkscreen.gto / B_Silkscreen.gbo.
Bottom silkscreen is intentionally blank in the saved design; its file is present.
Top/bottom paste: F_Paste.gtp / B_Paste.gbp.
Plated drills: PTH.drl. Non-plated drills/slots: NPTH.drl.
All names have the sentinel-mini- prefix. Units: mm; common plot/drill origin.
Four layers, nominal thickness 1.0 mm; stack-up and RF impedance not finalized.

This corrects missing Gerber layers in the earlier PROJECT-REVIEW ZIP.
Please recheck file completeness and provide DFM/stack-up feedback only.
Electrical, sourcing, battery, RF and firmware release gates remain open.
'''
target = ROOT / 'exports/sentinel-mini-A0-PCBWAY-GERBERS-REVIEW.zip'
with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
    for path in files:
        archive.write(path, path.name)
    archive.writestr('README-PCBWAY.txt', readme)
    archive.writestr('SHA256.json', json.dumps({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}, indent=2))
with zipfile.ZipFile(target) as archive:
    assert archive.testzip() is None
    assert all('/' not in n for n in archive.namelist())
    assert len(archive.namelist()) == 16
print('PASS: 11 Gerber layers, 2 drill files, job file, README and checksum manifest.')
print(target)
