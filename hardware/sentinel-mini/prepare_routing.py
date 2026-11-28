"""Pre-route antenna feeds; establish ground reference; export local router input."""
from pathlib import Path
import pcbnew as p
ROOT=Path(__file__).resolve().parent
FILE=ROOT/'cad/sentinel-mini.kicad_pcb'
b=p.LoadBoard(str(FILE))
b.GetDesignSettings().m_TrackMinWidth=p.FromMM(.15)
fps={f.GetReference():f for f in b.GetFootprints()}
def xy(x,y):return p.VECTOR2I(p.FromMM(100+x),p.FromMM(100+y))
def pad(ref,num):return next(x for x in fps[ref].Pads() if x.GetNumber()==num)
def coords(ref,num):
    pt=pad(ref,num).GetPosition();return (p.ToMM(pt.x)-100,p.ToMM(pt.y)-100)
def track(net,points,width=.18,layer=p.F_Cu):
    code=b.FindNet(net).GetNetCode()
    for a,z in zip(points,points[1:]):
        if a==z:continue
        t=p.PCB_TRACK(b);t.SetStart(xy(*a));t.SetEnd(xy(*z));t.SetWidth(p.FromMM(width));t.SetLayer(layer);t.SetNetCode(code);t.SetLocked(True);b.Add(t)
# LTE matching network and connector; no autorouter edits permitted on these paths.
track('LTE_RF',[coords('U1','35'),(12.25,18.26),coords('R2','1')])
track('LTE_RF',[coords('R2','1'),(12.4,18.41),(11.11,18.41),coords('C9','1')])
track('LTE_ANT',[coords('R2','2'),(15.475,19),coords('J4','1')])
track('LTE_ANT',[coords('R2','2'),(14.52,19.51),coords('C10','1')])
# GNSS RF is DC-blocked inside MAX-M10S. This revision uses a passive antenna.
track('GNSS_RF',[coords('U2','11'),(28.8,32.3),(29,32.5),(29,33.9),(28.5,34.4),(24.12,34.4),coords('C14','1'),(23.52,35.47),coords('R3','2')])
track('GNSS_ANT',[coords('R3','1'),(24.785,37.01),coords('J5','1')])
track('GNSS_ANT',[coords('R3','1'),(22.5,37.01),(20.52,35.03),coords('C13','1')])
# Wide low-impedance modem supply spine with short neck-down at the LGA pin.
track('MODEM_VDD',[coords('FB1','2'),(2.5,14.4),(3.15,13.75),(3.7,13.75)],.5)
track('MODEM_VDD',[(3.7,13.75),coords('U1','14')],.25)
# Inner layer 1 is reserved as the continuous reference plane.
g=b.FindNet('GND')
zone=p.ZONE(b);zone.SetLayer(p.In1_Cu);zone.SetNetCode(g.GetNetCode());zone.SetLocalClearance(p.FromMM(.2));zone.SetThermalReliefGap(p.FromMM(.2));zone.SetThermalReliefSpokeWidth(p.FromMM(.25));zone.SetPadConnection(p.ZONE_CONNECTION_FULL)
poly=zone.Outline();poly.NewOutline()
for x,y in [(100.3,100.3),(129.7,100.3),(129.7,139.7),(100.3,139.7)]:poly.Append(p.FromMM(x),p.FromMM(y))
b.Add(zone)
p.ZONE_FILLER(b).Fill(b.Zones())
p.SaveBoard(str(FILE),b)
(ROOT/'routing').mkdir(exist_ok=True)
ok=p.ExportSpecctraDSN(b,str(ROOT/'routing/sentinel-mini.dsn'))
assert ok,'DSN export failed'
dsn=ROOT/'routing/sentinel-mini.dsn'
s=dsn.read_text()
s=s.replace('(layer In1.Cu\n      (type signal)','(layer In1.Cu\n      (type power)')
# Ground plane reserved. Power class traces use 0.3 mm, digital 0.15 mm.
s=s.replace('(width 200)','(width 150)')
start=s.index('(class kicad_default');end=s.index('(wiring',start)
chunk=s[start:end]
for name in ['SYS','BAT','VBUS','MODEM_VDD']:
    import re
    chunk=re.sub(r'(?<![\w+_-])'+name+r'(?![\w_-])','',chunk)
s=s[:start]+chunk+s[end:]
boundary=s.index('\n  (wiring')
power='\n    (class Power SYS BAT VBUS MODEM_VDD (circuit (use_via "Via[0-3]_600:300_um")) (rule (width 300) (clearance 150)))\n'
# Insert before the closing network parenthesis immediately preceding wiring.
close=s.rfind('\n  )',0,boundary)
s=s[:close]+power+s[close:]
# Do not let the router assume SMT ground pads connect directly to an inner plane.
a=s.index('(plane GND');depth=0
for i in range(a,len(s)):
    if s[i]=='(':depth+=1
    elif s[i]==')':depth-=1
    if depth==0:
        s=s[:a]+s[i+1:];break
dsn.write_text(s)
print('Pre-routed RF, modem supply spine, ground reference and DSN generated.')
