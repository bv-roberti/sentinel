"""Apply prototype passive selections without rebuilding or rerouting the PCB.

Run with KiCad's Python. Capacitor candidates are deliberately not approved here.
"""
from pathlib import Path
import csv
import json
import re

ROOT = Path(__file__).resolve().parent
RESISTORS = {
    '10k': 'RC0402FR-0710KL', '0R': 'RC0402JR-070RL',
    '5.1k': 'RC0402FR-075K1L', '8.87k': 'RC0402FR-078K87L',
    '3.09k': 'RC0402FR-073K09L', '100k': 'RC0402FR-07100KL',
    '715k': 'RC0402FR-07715KL', '1M': 'RC0402FR-071ML',
    '330k': 'RC0402FR-07330KL',
}
CAPACITORS = {
    ('47uF 10V X5R', '0805'): 'GRM21BR61A476ME15L',
    ('10uF 10V X5R', '0603'): 'GRM188R61A106ME69D',
    ('1uF 10V X5R', '0402'): 'GRM155R61A105KE01D',
    ('1uF 10V X5R', '0603'): 'GRM188R61A105KA61D',
    ('4.7uF 6.3V X5R', '0402'): 'GRM155R60J475ME47D',
    ('100nF 16V X7R', '0402'): 'GRM155R71C104KA88D',
    ('470nF 16V X7R', '0603'): 'GRM188R71C474KA88D',
}


def apply():
    path = ROOT / 'design.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    selected = {}
    for part in data['parts']:
        if not part['ref'].startswith(('R', 'C')) or part['dnp']:
            continue
        if part['ref'].startswith('R'):
            assert part['footprint'] == 'Sentinel:R_0402_1005Metric'
            part['mpn'] = RESISTORS[part['value']]
            part['manufacturer'] = 'YAGEO'
            part['sourcing_status'] = 'Manufacturer specification verified; PCBWay stock/placement confirmation pending'
            part['datasheet'] = 'https://yageogroup.com/component-documentation/download/specsheet/' + part['mpn']
        else:
            size = part['footprint'].split('_')[1]
            part['mpn'] = CAPACITORS[(part['value'], size)]
            part['manufacturer'] = 'Murata'
            part['sourcing_status'] = 'Prototype selection; DC-bias qualification, packaging/lifecycle and PCBWay sourcing confirmation REQUIRED'
            part['datasheet'] = 'https://www.murata.com/en-global/products/productdetail?partno=' + part['mpn']
        selected[part['ref']] = part

    # Instance blocks start with lib_id; library symbols have no MPN property.
    for path_sch in (ROOT / 'cad').glob('*.kicad_sch'):
        original = path_sch.read_text(encoding='utf-8')
        chunks = re.split(r'(?=\(symbol\s+\(lib_id)', original)
        for i, chunk in enumerate(chunks):
            if not chunk.startswith('(symbol'):
                continue
            match = re.search(r'\(property "Reference" "([^"]+)"', chunk)
            if match and match[1] in selected:
                mpn = selected[match[1]]['mpn']
                chunks[i], count = re.subn(r'(\(property "MPN" ")[^"]*(")', lambda m: m[1] + mpn + m[2], chunk, count=1)
                assert count == 1, match[1]
        updated = ''.join(chunks)
        if original != updated:
            path_sch.write_text(updated, encoding='utf-8')
    path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')

    # Update the review BOM without regenerating electrical fabrication data.
    bom = ROOT / 'exports/BOM-review.csv'
    with bom.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        fields, rows = reader.fieldnames, list(reader)
    for row in rows:
        if row['Designator'] in selected:
            part = selected[row['Designator']]
            row['Manufacturer Part Number'] = part['mpn']
            row['Sourcing status'] = part['sourcing_status']
    with bom.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    # Keep embedded PCB fields consistent without serializing/reformatting copper.
    board_path = ROOT / 'cad/sentinel-mini.kicad_pcb'
    original = board_path.read_text(encoding='utf-8')
    chunks = re.split(r'(?=\n\s*\(footprint ")', original)
    for i, chunk in enumerate(chunks):
        ref = re.search(r'\(property "Reference" "([^"]+)"', chunk)
        if ref and ref[1] in selected:
            chunks[i], count = re.subn(r'(\(property "MPN" ")[^"]*(")', lambda m: m[1] + selected[ref[1]]['mpn'] + m[2], chunk, count=1)
            assert count == 1, ref[1]
    board_path.write_text(''.join(chunks), encoding='utf-8')
    print(f'Updated {len(selected)} passive selections; copper and routing unchanged.')


if __name__ == '__main__':
    apply()
