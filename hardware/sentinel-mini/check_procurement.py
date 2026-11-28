"""Check procurement completeness and source/BOM/CPL consistency.

Exit 2 means a valid review package is still blocked for procurement.
This is not an electrical design or manufacturing approval tool.
"""
from pathlib import Path
import csv
import json
import sys

ROOT = Path(__file__).resolve().parent
data = json.loads((ROOT / 'design.json').read_text(encoding='utf-8'))
fitted = {p['ref']: p for p in data['parts'] if not p['dnp'] and not p['ref'].startswith('TP')}


def rows(name):
    with (ROOT / 'exports' / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


bom_rows = rows('BOM-review.csv')
cpl_rows = rows('CPL-review.csv')
bom = {r['Designator']: r for r in bom_rows}
cpl = {r['Designator']: r for r in cpl_rows}
errors = []
if len(bom) != len(bom_rows) or len(cpl) != len(cpl_rows):
    errors.append('Duplicate BOM or CPL designator')
if set(fitted) != set(bom) or set(fitted) != set(cpl):
    errors.append('Fitted source, BOM and CPL reference sets differ')
for ref in fitted.keys() & bom.keys():
    if fitted[ref]['mpn'] != bom[ref]['Manufacturer Part Number']:
        errors.append(f'{ref}: source and BOM MPN differ')
missing = [ref for ref, p in fitted.items() if not p['mpn'].strip()]
report = {
    'status': 'HOLD',
    'manufacturer_target': 'PCBWay',
    'fitted_count': len(fitted),
    'missing_mpn': missing,
    'consistency_errors': errors,
    'remaining_gates': [
        'Capacitor specifications, DC-bias margins and supplier stock approval',
        'PCBWay stack-up and 50-ohm geometry agreement',
        'Battery SKU, NTC curve, charging/timer and power integrity review',
        'Electrical and footprint review plus assembly DFM',
        'Antenna SKUs and enclosure integration',
        'Nordic firmware implementation and first-article test procedure',
    ],
    'note': 'A filled MPN does not imply stock, electrical qualification or order approval.'
}
(ROOT / 'reports/procurement-status.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
print(json.dumps(report, indent=2))
sys.exit(1 if errors else 2)
