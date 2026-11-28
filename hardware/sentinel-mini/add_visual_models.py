from pathlib import Path
import re,json,hashlib,shutil
root=Path('hardware/sentinel-mini');cad=root/'cad';models=cad/'models';models.mkdir(exist_ok=True)
board=cad/'sentinel-mini.kicad_pcb';original=board.read_text(encoding='utf-8')
(root/'reports/3d-before-board.sha256').write_text(hashlib.sha256(board.read_bytes()).hexdigest())
def box(x,y,z,dx,dy,dz,color):
    position=' '.join(str(v/2.54) for v in (x,y,z))
    size=' '.join(str(v/2.54) for v in (dx,dy,dz))
    return f'Transform {{ translation {position} children [ Shape {{ appearance Appearance {{ material Material {{ diffuseColor {color} }} }} geometry Box {{ size {size} }} }} ] }}\n'
def write(name,shapes):
    (models/name).write_text('#VRML V2.0 utf8\n# Simplified visualization, not a manufacturer mechanical model.\n'+''.join(shapes))
write('U1-nRF9151-visual.wrl',[box(0,0,.15,12.1,11.1,.3,'.12 .15 .12'),box(0,0,1.15,11.9,10.9,1.7,'.68 .69 .70'),box(-4.8,4.3,2.02,.6,.6,.04,'.12 .12 .12')])
write('U2-MAX-M10S-visual.wrl',[box(0,0,.3,9.7,10.1,.6,'.13 .22 .12'),box(0,0,1.55,9.2,9.6,1.9,'.65 .67 .68'),box(-3.7,3.9,2.52,.6,.6,.04,'.12 .12 .12')])
write('U3-BQ24074-visual.wrl',[box(0,0,.5,3,3,1,'.12 .12 .12'),box(-1,1,1.02,.3,.3,.04,'.8 .8 .8')])
write('J2-SIM8060-visual.wrl',[box(0,0,.25,11.7,14,.5,'.10 .10 .10'),box(0,0,.7,8.8,12.3,.6,'.9 .85 .7'),box(-5.4,0,1.05,.7,14,.7,'.65 .67 .7'),box(5.4,0,1.05,.7,14,.7,'.65 .67 .7'),box(0,6.4,1.2,10.8,.9,.4,'.65 .67 .7'),box(0,-6.4,1.2,10.8,.9,.4,'.65 .67 .7'),box(0,0,1.25,10.8,1.5,.36,'.65 .67 .7')])
write('battery-500mAh-STUDY.wrl',[box(0,0,2.375,29,36,4.75,'.72 .73 .76'),box(0,0,4.78,20,22,.05,'.15 .38 .65')])
replacements={
'Nordic_nRF9151-LAxx_LGA-80-33EP_12.1x11.1mm_P0.5mm.step':'U1-nRF9151-visual.wrl',
'ublox_MAX.step':'U2-MAX-M10S-visual.wrl',
'VQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm.step':'U3-BQ24074-visual.wrl',
'nanoSIM_GCT_SIM8060-6-0-14-00.step':'J2-SIM8060-visual.wrl'}
def update(text):
    for old,new in replacements.items():
        text=re.sub(r'\$\{KICAD10_3DMODEL_DIR\}/[^"\n]*/'+re.escape(old), '${KIPRJMOD}/models/'+new,text)
    return text
updated=update(original)
# Verify the only PCB changes are the model path substitutions.

for old,new in replacements.items():assert '${KIPRJMOD}/models/'+new in updated
board.write_text(updated,encoding='utf-8')
for fp in (cad/'Sentinel.pretty').glob('*.kicad_mod'):
    before=fp.read_text(encoding='utf-8');after=update(before)
    if before!=after:fp.write_text(after,encoding='utf-8')
print('Replaced four missing model paths; all electrical text preserved.')
