"""Package only explicit engineering deliverables, excluding editor/git history."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parent
allowed = {'.md', '.py', '.json', '.csv', '.txt', '.kicad_pro', '.kicad_sch',
           '.kicad_pcb', '.kicad_sym', '.kicad_mod', '.step', '.stp', '.wrl',
           '.svg', '.png', '.gbr', '.gbrjob', '.drl',
           '.gtl', '.gbl', '.g1', '.g2', '.gts', '.gbs', '.gto', '.gbo',
           '.gtp', '.gbp', '.gm1', '.stl'}
files = []
for folder in ['cad', 'reports', 'preview', 'exports/gerbers', 'mechanical']:
    for path in (ROOT / folder).rglob('*'):
        relative = path.relative_to(ROOT)
        if any(p.startswith('.') or p.endswith('-backups') for p in relative.parts):
            continue
        if path.is_file() and (path.suffix.lower() in allowed or path.name in {'fp-lib-table', 'sym-lib-table'}):
            files.append(path)
files.extend(p for p in ROOT.iterdir() if p.is_file() and p.suffix in {'.md', '.py', '.json'})
files.extend(ROOT / 'exports' / name for name in ['BOM-review.csv', 'CPL-review.csv', 'positions-kicad.csv', 'READ-ME-DO-NOT-ORDER.txt'])
files = sorted(set(files))
manifest = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
manifest_path = ROOT / 'exports/SHA256.json'
manifest_path.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
files.append(manifest_path)
target = ROOT / 'exports/sentinel-mini-A0-PROJECT-REVIEW.zip'
with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
    for path in files:
        archive.write(path, 'sentinel-mini/' + path.relative_to(ROOT).as_posix())
with zipfile.ZipFile(target) as archive:
    assert archive.testzip() is None
    assert not any('/.history/' in name or '/.git/' in name for name in archive.namelist())
    for suffix in ['F_Cu.gtl', 'In1_Cu.g1', 'In2_Cu.g2', 'B_Cu.gbl',
                   'F_Mask.gts', 'B_Mask.gbs', 'F_Silkscreen.gto',
                   'B_Silkscreen.gbo', 'F_Paste.gtp', 'B_Paste.gbp',
                   'Edge_Cuts.gm1', 'PTH.drl', 'NPTH.drl']:
        assert 'sentinel-mini/exports/gerbers/sentinel-mini-' + suffix in archive.namelist(), suffix
print(f'Packaged and CRC-verified {len(files)} engineering files: {target}')
