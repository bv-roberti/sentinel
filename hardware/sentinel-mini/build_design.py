"""Build editable Sentinel Mini Rev A engineering CAD with KiCad's Python runtime.

Run using KiCad 10 bin/python.exe. No credentials or network access are used.
CAD is deliberately generated as a review revision until all release gates close.
"""
from pathlib import Path
import json
import math
import shutil
import uuid
import pcbnew as pcb
from resolve_sourcing import RESISTORS, CAPACITORS

ROOT = Path(__file__).resolve().parent
CAD = ROOT / 'cad'
LIBROOT = Path(pcb.__file__).resolve().parents[3] / 'share/kicad/footprints'
if not LIBROOT.exists():
    LIBROOT = Path('C:/Users/tutuw/AppData/Local/Programs/KiCad/10.0/share/kicad/footprints')
CAD.mkdir(exist_ok=True)
(CAD/'Sentinel.pretty').mkdir(exist_ok=True)
NS = uuid.UUID('63d9a9b5-976c-4674-9e9c-791d8959291a')
def uid(s): return str(uuid.uuid5(NS, s))
def q(s): return json.dumps(str(s), ensure_ascii=False)
def v(x,y): return pcb.VECTOR2I(pcb.FromMM(x),pcb.FromMM(y))
parts=[]
def add(ref,value,fp,pins,xy,section,mpn='',angle=0,side='F',dnp=False,types=None,names=None):
    lib,name=fp.split(':')
    source=LIBROOT/(lib+'.pretty')/(name+'.kicad_mod')
    assert source.exists(), source
    # Small board: retain component outlines on assembly layers, not silkscreen.
    (CAD/'Sentinel.pretty'/(name+'.kicad_mod')).write_text(source.read_text(encoding='utf-8').replace('F.SilkS','F.Fab').replace('B.SilkS','B.Fab'),encoding='utf-8')
    f=pcb.FootprintLoad(str(CAD/'Sentinel.pretty'),name)
    numbers=sorted({p.GetNumber() for p in f.Pads() if p.GetNumber()}, key=lambda x:(not x.isdigit(),int(x) if x.isdigit() else x))
    assert set(map(str,pins)) <= set(numbers),(ref,set(pins)-set(numbers))
    p=dict(ref=ref,value=value,footprint='Sentinel:'+name,source_footprint=fp,pins={n:pins.get(n) for n in numbers},xy=xy,section=section,mpn=mpn,angle=angle,side=side,dnp=dnp,types=types or {},names=names or {},uuid=uid(ref))
    parts.append(p)
    return p
RFP='Resistor_SMD:R_0402_1005Metric'
CFP='Capacitor_SMD:C_0402_1005Metric'
def r(ref,val,a,b,xy,section,side='F',angle=0,dnp=False):
    return add(ref,val,RFP,{'1':a,'2':b},xy,section,mpn=RESISTORS.get(val,''),side=side,angle=angle,dnp=dnp)
def c(ref,val,a,xy,section,size='0402',side='F',angle=0,dnp=False):
    fp={'0402':CFP,'0603':'Capacitor_SMD:C_0603_1608Metric','0805':'Capacitor_SMD:C_0805_2012Metric'}[size]
    return add(ref,val,fp,{'1':a,'2':'GND'},xy,section,mpn=CAPACITORS.get((val,size),''),side=side,angle=angle,dnp=dnp)
def tp(ref,net,xy,section='service',side='B'):
    return add(ref,net,'TestPoint:TestPoint_Pad_D1.0mm',{'1':net},xy,section,side=side)

# nRF9151 pin assignments: Nordic PS, 113-pad LGA. Reserved pads stay isolated.
ground=[1,7,13,15,20,25,30,34,36,38,39,40,41,43,46,51,55,60,66,71,76]+list(range(105,114))
npins={str(n):'GND' for n in ground}
npins.update({'3':'SWDCLK','4':'SWDIO','9':'NRF_RESET_N','10':'SYSTEM_ENABLE','14':'MODEM_VDD','16':'SIM_RST','17':'SIM_IO','18':'SIM_CLK','19':'SIM_1V8','24':'DEC0','35':'LTE_RF','56':'GPS_TX','57':'GPS_RX','58':'GPS_PPS','59':'FLASH_CS','61':'FLASH_CLK','62':'FLASH_MOSI','63':'FLASH_MISO','64':'GPS_ENABLE','65':'+3V0_DIG','67':'UART_TX','68':'UART_RX','69':'CHARGE_N','70':'USB_GOOD_N','73':'BAT_SENSE'})
nnames={str(n):'GND' for n in ground}
nnames.update({'2':'P0.20/AIN7','3':'SWDCLK','4':'SWDIO','5':'P0.21','6':'P0.22','8':'P0.23','9':'nRESET','10':'ENABLE','11':'P0.24','12':'P0.25','14':'VDD','16':'SIM_RST','17':'SIM_IO','18':'SIM_CLK','19':'SIM_1V8','21':'MAGPIO0','22':'MAGPIO1','23':'MAGPIO2','24':'DEC0','26':'SIM_DET_NC','27':'SDATA','28':'SCLK','29':'VIO','31':'RESERVED','32':'RESERVED','33':'RESERVED','35':'ANT','37':'AUX','42':'GPS','44':'P0.26','45':'P0.27','47':'P0.28','48':'P0.29','49':'P0.30','50':'P0.31','52':'COEX0','53':'COEX1','54':'COEX2','65':'VDD_GPIO'})
for n,g in [(56,0),(57,1),(58,2),(59,3),(61,4),(62,5),(63,6),(64,7),(67,8),(68,9),(69,10),(70,11),(72,12),(73,13),(74,14),(75,15),(77,16),(78,17),(79,18),(80,19)]: nnames[str(n)]=f'P0.{g:02}'
for n in range(81,105): nnames[str(n)]='RESERVED_NC'
ntypes={str(n):'power_in' for n in ground+[14,65]}
ntypes.update({'19':'power_out','24':'power_out','29':'power_out','3':'input','10':'input'})
for n in [56,57,58,59,61,62,63,64,67,68,69,70,73]: ntypes[str(n)]='bidirectional'
add('U1','nRF9151-LACA','Package_LGA:Nordic_nRF9151-LAxx_LGA-80-33EP_12.1x11.1mm_P0.5mm',npins,[10,12],'cellular','nRF9151-LACAA1A',types=ntypes,names=nnames)
add('FB1','22R@100MHz 6A','Inductor_SMD:L_0603_1608Metric',{'1':'SYS','2':'MODEM_VDD'},[3,16],'cellular','BLM18SD220SN1D',angle=90)
c('C1','47uF 10V X5R','MODEM_VDD',[2,12.5],'cellular','0805',angle=90)
c('C2','10uF 10V X5R','MODEM_VDD',[2,9],'cellular','0603',angle=90)
c('C3','1uF 10V X5R','SYS',[2,19],'cellular')
c('C4','4.7uF 6.3V X5R','DEC0',[6.5,19],'cellular')
c('C5','4.7uF 6.3V X5R','+3V0_DIG',[13,4],'cellular')
c('C6','100nF 16V X7R','+3V0_DIG',[16,4],'cellular')
c('C7','100nF 16V X7R','SYSTEM_ENABLE',[2,6],'cellular')
c('C8','100nF 16V X7R','SIM_1V8',[4,20.5],'cellular')
r('R1','10k','MODEM_VDD','SYSTEM_ENABLE',[2,4],'cellular')
# Feed matching footprint: shunts DNP, series 0 ohms for initial antenna evaluation.
r('R2','0R','LTE_RF','LTE_ANT',[13.5,19],'cellular')
c('C9','DNP tuning','LTE_RF',[11,19],'cellular',dnp=True)
c('C10','DNP tuning','LTE_ANT',[16,19],'cellular',dnp=True)
add('J4','LTE antenna','Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical',{'1':'LTE_ANT','2':'GND'},[18.5,20.5],'cellular','U.FL-R-SMT-1(10)')

# Independent GNSS, UART at 3.0 V. No external backup source. Passive antenna baseline.
gp={'1':'GND','2':'GPS_TX','3':'GPS_RX','4':'GPS_PPS','7':'+3V0_GNSS','8':'+3V0_GNSS','10':'GND','11':'GNSS_RF','12':'GND'}
gn=dict(zip(map(str,range(1,19)),['GND','TXD','RXD','TIMEPULSE','EXTINT','V_BCKP','V_IO','VCC','RESET_N','GND','RF_IN','GND','LNA_EN','VCC_RF','VIO_SEL','SDA','SCL','SAFEBOOT_N']))
gt={'1':'power_in','7':'power_in','8':'power_in','10':'power_in','12':'power_in','2':'output','3':'input','4':'output','14':'power_out'}
add('U2','MAX-M10S','RF_GPS:ublox_MAX',gp,[23,31],'gnss','MAX-M10S-00B-01',names=gn,types=gt)
c('C11','1uF 10V X5R','+3V0_GNSS',[16,29],'gnss')
c('C12','100nF 16V X7R','+3V0_GNSS',[16,30.5],'gnss')
add('J5','GNSS passive antenna','Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical',{'1':'GNSS_ANT','2':'GND'},[27,23],'gnss','U.FL-R-SMT-1(10)')
r('R3','0R','GNSS_ANT','GNSS_RF',[27,26],'gnss',angle=90)
c('C13','DNP tuning','GNSS_ANT',[24.5,25],'gnss',dnp=True)
c('C14','DNP tuning','GNSS_RF',[27,28],'gnss',dnp=True)

# USB100 mode: requires the battery to buffer LTE bursts. No USB data interface.
usb={p:'VBUS' for p in ['A4','A9','B4','B9']}
usb.update({p:'GND' for p in ['A1','A12','B1','B12','SH']})
usb.update({'A5':'CC1','B5':'CC2'})
add('J1','USB-C charging','Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal',usb,[7,38],'power','USB4105-GF-A')
r('R4','5.1k','CC1','GND',[3,32],'power')
r('R5','5.1k','CC2','GND',[5,32],'power')
bp={'1':'BAT_NTC','2':'BAT','3':'BAT','4':'GND','5':'GND','6':'GND','7':'USB_GOOD_N','8':'GND','9':'CHARGE_N','10':'SYS','11':'SYS','12':'CHG_ILIM','13':'VBUS','16':'CHG_ISET','17':'GND'}
bn=dict(zip(map(str,range(1,18)),['TS','BAT','BAT','CE_N','EN2','EN1','PGOOD_N','VSS','CHG_N','OUT','OUT','ILIM','IN','TMR','ITERM','ISET','EP']))
add('U3','BQ24074','Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm',bp,[7,27.5],'power','BQ24074RGTR',types={'13':'power_in','10':'power_out','11':'power_out','8':'power_in','17':'power_in','7':'open_collector','9':'open_collector'},names=bn)
r('R6','8.87k','CHG_ISET','GND',[4,29],'power')
r('R7','3.09k','CHG_ILIM','GND',[10,29],'power')
r('R8','100k','CHARGE_N','+3V0_DIG',[11,27],'power')
r('R9','100k','USB_GOOD_N','+3V0_DIG',[11,25.5],'power')
c('C15','1uF 10V X5R','VBUS',[8,32],'power','0603')
c('C16','10uF 10V X5R','SYS',[7,23.5],'power','0603')
c('C17','10uF 10V X5R','BAT',[3,26],'power','0603',angle=90)
# Soldered three-wire protected battery avoids a connector's volume.
for ref,net,xy in [('TP1','BAT',[2,35]),('TP2','BAT_NTC',[2,37]),('TP3','GND',[2,39])]: tp(ref,net,xy,'power','F')

# Two low-noise LDOs: digital always on while system enabled; GNSS software switched.
for ref,out,en,xy,sec in [('U4','+3V0_DIG','SYSTEM_ENABLE',[14,25],'power'),('U5','+3V0_GNSS','GPS_ENABLE',[15,33],'gnss')]:
    add(ref,'TPS7A2030','Package_TO_SOT_SMD:SOT-23-5',{'1':'SYS','2':'GND','3':en,'5':out},xy,sec,'TPS7A2030PDBVR',types={'1':'power_in','2':'power_in','3':'input','5':'power_out'},names={'1':'IN','2':'GND','3':'EN','4':'NC','5':'OUT'})
c('C18','1uF 10V X5R','SYS',[13,22.5],'power')
c('C19','4.7uF 6.3V X5R','+3V0_DIG',[16.5,25],'power')
c('C20','1uF 10V X5R','SYS',[13,31],'gnss')
c('C21','4.7uF 6.3V X5R','+3V0_GNSS',[16,36],'gnss')
r('R10','100k','GPS_ENABLE','GND',[13,35],'gnss')

# 3.30075 V nominal cutoff on filtered modem supply; >=1 s restart interval target.
add('U6','TPS3808G01','Package_TO_SOT_SMD:SOT-23-6',{'1':'SYSTEM_ENABLE','2':'GND','3':'MODEM_VDD','4':'SUP_CT','5':'SUP_SENSE','6':'MODEM_VDD'},[23,19],'supervisor','TPS3808G01DBVR',side='B',types={'1':'open_collector','2':'power_in','3':'input','5':'input','6':'power_in'},names={'1':'RESET_N','2':'GND','3':'MR_N','4':'CT','5':'SENSE','6':'VDD'})
r('R11','715k','MODEM_VDD','SUP_SENSE',[21,22],'supervisor',side='B')
r('R12','100k','SUP_SENSE','GND',[24,22],'supervisor',side='B')
c('C22','470nF 16V X7R','SUP_CT',[27,20],'supervisor','0603',side='B')
c('C23','100nF 16V X7R','MODEM_VDD',[27,18],'supervisor',side='B')
r('R13','1M','BAT','BAT_SENSE',[18,5],'supervisor',side='B')
r('R14','330k','BAT_SENSE','GND',[21,5],'supervisor',side='B')
c('C24','100nF 16V X7R','BAT_SENSE',[24,5],'supervisor',side='B')

# SPI NOR for durable offline queue; hardware does not imply encryption.
add('U7','W25Q64JVSSIQ','Package_SO:SOIC-8_5.3x5.3mm_P1.27mm',{'1':'FLASH_CS','2':'FLASH_MISO','3':'+3V0_DIG','4':'GND','5':'FLASH_MOSI','6':'FLASH_CLK','7':'+3V0_DIG','8':'+3V0_DIG'},[23,10],'storage','W25Q64JVSSIQ',side='B',types={'1':'input','2':'output','3':'input','4':'power_in','5':'input','6':'input','7':'input','8':'power_in'},names={'1':'CS_N','2':'DO','3':'WP_N','4':'GND','5':'DI','6':'CLK','7':'HOLD_N','8':'VCC'})
c('C25','100nF 16V X7R','+3V0_DIG',[23,14],'storage',side='B')
r('R15','100k','FLASH_CS','+3V0_DIG',[26,14],'storage',side='B')
add('J2','Nano-SIM 1.8V','Connector_Card:nanoSIM_GCT_SIM8060-6-0-14-00',{'1':'SIM_1V8','2':'SIM_RST','3':'SIM_CLK','5':'GND','7':'SIM_IO','SH':'GND'},[9,12],'sim','SIM8060-6-0-14-00',side='B')
# Discrete SIM/USB protection; RF shunt protection awaits antenna-specific selection.
for i,(net,xy,side,sec) in enumerate([('SIM_1V8',[4,22],'B','sim'),('SIM_RST',[6,22],'B','sim'),('SIM_CLK',[8,22],'B','sim'),('SIM_IO',[10,22],'B','sim'),('CC1',[3,33.5],'F','power'),('CC2',[5,33.5],'F','power'),('VBUS',[11,32],'F','power')],1):
    add(f'D{i}','PESD5V0U1UL','Diode_SMD:D_SOD-882',{'1':net,'2':'GND'},xy,sec,'PESD5V0U1UL,315',side=side,names={'1':'K','2':'A'})
for i,(net,xy) in enumerate([('GND',[3,26]),('+3V0_DIG',[5,26]),('SWDIO',[7,26]),('SWDCLK',[9,26]),('NRF_RESET_N',[11,26]),('UART_TX',[3,28]),('UART_RX',[5,28]),('SYSTEM_ENABLE',[7,28]),('MODEM_VDD',[9,28])],4): tp(f'TP{i}',net,xy)

# Placement refinements from the first clearance/courtyard pass.
placements={'J1':[7,37.2],'U2':[23,29],'J5':[27,37.7],'R3':[23,36.5],
 'C13':[21,35],'C14':[24,35],'C10':[15,21],'FB1':[2.5,16.5],
 'C19':[13,28],'R6':[4,30],'R7':[10,30],'R10':[14,35.5],
 'R4':[4,31.5],'R5':[6,31.5],'C15':[9,21.5],'D7':[8,32],
 'D5':[1.5,29],'D6':[1.5,31],'TP1':[14,38],'TP2':[16,38],'TP3':[18,38]}
for p in parts:
    if p['ref'] in placements:p['xy']=placements[p['ref']]
    if p['ref']=='U3':p['types']['11']='passive' # same physical OUT as pin 10
    if p['ref']=='D7':p['side']='B'

# Native PCB with embedded footprints and schematic linkage.
board=pcb.BOARD()
board.SetCopperLayerCount(4)
board.GetDesignSettings().SetBoardThickness(pcb.FromMM(1.0))
board.GetDesignSettings().m_MinClearance=pcb.FromMM(.15)
board.GetDesignSettings().m_HoleClearance=pcb.FromMM(.15)
board.GetDesignSettings().m_CopperEdgeClearance=pcb.FromMM(.3)
board.GetDesignSettings().m_MinSilkTextHeight=pcb.FromMM(.8)
board.GetAllNetClasses()['Default'].SetClearance(pcb.FromMM(.15))
board.GetDesignSettings().SetAuxOrigin(v(100,140))
nets={}
for name in sorted({n for p in parts for n in p['pins'].values() if n}):
    net=pcb.NETINFO_ITEM(board,name);board.Add(net);nets[name]=net
for p in parts:
    for n,net in p['pins'].items():
        if net is None:
            pinname=p['names'].get(n,'').replace('/','{slash}')
            name=f'unconnected-({p["ref"]}-'+(pinname+'-' if pinname else '')+f'Pad{n})'
            item=pcb.NETINFO_ITEM(board,name);board.Add(item);nets[name]=item
for p in parts:
    fp=pcb.FootprintLoad(str(CAD/'Sentinel.pretty'),p['footprint'].split(':')[1])
    fp.SetReference(p['ref']);fp.SetValue(p['value']);fp.SetFPID(pcb.LIB_ID('Sentinel',p['footprint'].split(':')[1]))
    board.Add(fp)
    fp.SetPosition(v(100+p['xy'][0],100+p['xy'][1]));fp.SetOrientationDegrees(p['angle'])
    if p['side']=='B': fp.Flip(fp.GetPosition(), False)
    fp.SetDNP(p['dnp'])
    fp.SetField('MPN',p['mpn']);fp.GetField('MPN').SetVisible(False)
    # Test pads are not purchased or placed parts.
    if p['ref'].startswith('TP'):
        fp.SetExcludedFromBOM(True);fp.SetExcludedFromPosFiles(True)
    fp.SetUuid(pcb.KIID(p['uuid']))
    for pad in fp.Pads():
        net=p['pins'].get(pad.GetNumber())
        if not net and pad.GetNumber():
            pinname=p['names'].get(pad.GetNumber(),'').replace('/','{slash}')
            net=f'unconnected-({p["ref"]}-'+(pinname+'-' if pinname else '')+f'Pad{pad.GetNumber()})'
        if net:pad.SetNet(nets[net])
    fp.Reference().SetLayer(pcb.F_Fab if p['side']=='F' else pcb.B_Fab)
    fp.Reference().SetTextSize(v(.8,.8));fp.Reference().SetTextThickness(pcb.FromMM(.12))
    for item in fp.GraphicalItems():
        if item.GetLayer()==pcb.F_SilkS:item.SetLayer(pcb.F_Fab)
        elif item.GetLayer()==pcb.B_SilkS:item.SetLayer(pcb.B_Fab)
    fp.Value().SetVisible(False)
for a,b in [((100,100),(130,100)),((130,100),(130,140)),((130,140),(100,140)),((100,140),(100,100))]:
    line=pcb.PCB_SHAPE();line.SetShape(pcb.SHAPE_T_SEGMENT);line.SetStart(v(*a));line.SetEnd(v(*b));line.SetLayer(pcb.Edge_Cuts);line.SetWidth(pcb.FromMM(.05));board.Add(line)
for txt,xy in [('SENTINEL MINI A0',(115,102))]:
    t=pcb.PCB_TEXT(board);t.SetText(txt);t.SetPosition(v(*xy));t.SetTextSize(v(.8,.8));t.SetTextThickness(pcb.FromMM(.12));t.SetLayer(pcb.F_SilkS);board.Add(t)
pcb.SaveBoard(str(CAD/'sentinel-mini.kicad_pcb'),board)
(CAD/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "Sentinel") (type "KiCad") (uri "${KIPRJMOD}/Sentinel.pretty") (options "") (descr "Pinned KiCad 10 footprints")))\n',encoding='utf-8')
(CAD/'sentinel-mini.kicad_pro').write_text(json.dumps({'meta':{'filename':'sentinel-mini.kicad_pro','version':1},'board':{'design_settings':{'rules':{'min_clearance':.15,'min_track_width':.15,'min_via_diameter':.6,'min_through_hole_diameter':.3}}},'net_settings':{'classes':[{'name':'Default','clearance':.15,'track_width':.2,'via_diameter':.6,'via_drill':.3}],'meta':{'version':3}}},indent=2),encoding='utf-8')

# Schematic: self-contained pin-explicit symbols and four readable functional sheets.
ROOT_ID=uid('root')
groups=[('cellular','Cellular processor and RF',['cellular']),('power','USB charger and battery',['power']),('gnss','Independent GNSS receiver',['gnss']),('digital','SIM storage supervisor and debug',['sim','storage','supervisor','service'])]
def effect(size=1.0,justify=''):
    return f'(effects (font (size {size} {size})) {justify})'
def prop(name,value,x,y,hide=False):
    return f'(property {q(name)} {q(value)} (at {x} {y} 0) {effect(1.0)}'+(' (hide yes)' if hide else '')+')'
def symbol_definition(p):
    nums=list(p['pins']); half=math.ceil(len(nums)/2); height=max(5.08,(half+1)*2.54)
    p['sch_height']=height;p['sch_pins']=[]
    passive=len(nums)==2 and p['ref'].startswith(('R','C','FB'))
    s=f'(symbol "Sentinel:{p["ref"]}" (pin_names (offset 0.508)'+(' (hide yes)' if passive else '')+')'+(' (pin_numbers (hide yes))' if passive else '')+' (in_bom yes) (on_board yes)'
    s+=prop('Reference',p['ref'],0,height/2+2.54)+prop('Value',p['value'],0,-height/2-2.54)
    s+=f'(symbol "{p["ref"]}_0_1"'
    if passive and p['ref'].startswith('C'):
        for px in [-.508,.508]:s+=f'(polyline (pts (xy {px} -1.778) (xy {px} 1.778)) (stroke (width .254) (type default)) (fill (type none)))'
    else:
        width=2.54 if passive else 12.7;hh=1.016 if passive else height/2
        s+=f'(rectangle (start {-width} {hh}) (end {width} {-hh}) (stroke (width .254) (type default)) (fill (type background)))'
    s+=')'
    s+=f'(symbol "{p["ref"]}_1_1"'
    for i,n in enumerate(nums):
        left=i<half;row=i if left else i-half;x=-17.78 if left else 17.78;y=round(height/2-2.54*(row+1),4);ang=0 if left else 180
        typ=p['types'].get(n,'passive');name=p['names'].get(n,n)
        p['sch_pins'].append((n,x,y,left))
        length=(17.272 if p['ref'].startswith('C') else 15.24) if passive else 5.08
        s+=f'(pin {typ} line (at {x} {y} {ang}) (length {length}) (name {q(name)} {effect(.9)}) (number {q(n)} {effect(.9)}))'
    return s+'))'
definitions={p['ref']:symbol_definition(p) for p in parts}
def header(id,title):return f'(kicad_sch (version 20250114) (generator "eeschema") (uuid "{id}") (paper "A3") (title_block (title {q(title)}) (date "2026-10-25") (rev "A0 DRAFT") (company "Sentinel") (comment 1 "NOT RELEASED FOR MANUFACTURE"))'
def text(s,x,y):return f'(text {q(s)} (at {x} {y} 0) {effect(1.27,"(justify left)")} (uuid "{uid(s+str(x)+str(y))}"))'
flag='(symbol "Sentinel:PWR_FLAG" (power) (pin_names (offset 0)) (in_bom no) (on_board no) (property "Reference" "#FLG" (at 0 0 0) (effects (font (size 1 1)) (hide yes))) (property "Value" "PWR_FLAG" (at 0 2.54 0) (effects (font (size 1 1)))) (symbol "PWR_FLAG_0_1" (polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.27 1.27) (xy 0 2.54) (xy 1.27 1.27) (xy 0 1.27)) (stroke (width .254) (type default)) (fill (type none)))) (symbol "PWR_FLAG_1_1" (pin power_out line (at 0 0 90) (length 0) (name "pwr" (effects (font (size 1 1)))) (number "1" (effects (font (size 1 1)))))))'
root=header(ROOT_ID,'Sentinel Mini / 30 x 40 mm / USB rechargeable LTE-M + GNSS')+'(lib_symbols'+flag+')'
library='(kicad_symbol_lib (version 20250114) (generator "kicad_symbol_editor")'
for d in definitions.values(): library+=d.replace('Sentinel:','',1)
library+=flag.replace('Sentinel:','',1)+')'
(CAD/'Sentinel.kicad_sym').write_text(library,encoding='utf-8')
(CAD/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Sentinel") (type "KiCad") (uri "${KIPRJMOD}/Sentinel.kicad_sym") (options "") (descr "Explicit design pin symbols")))\n',encoding='utf-8')
for ix,(key,title,sections) in enumerate(groups):
    ps=[p for p in parts if p['section'] in sections];sheet_id=uid('sheet-'+key)
    root+=f'(sheet (at {25.4+ix%2*170} {55.88+ix//2*81.28}) (size 139.7 50.8) (stroke (width .254) (type default)) (fill (color 0 0 0 0)) (uuid "{sheet_id}")'+prop('Sheetname',title,25.4+ix%2*170,53.34+ix//2*81.28)+prop('Sheetfile',key+'.kicad_sch',25.4+ix%2*170,109.22+ix//2*81.28)+f'(instances (project "sentinel-mini" (path "/{ROOT_ID}" (page "{ix+2}")))))'
    out=header(sheet_id,title)+'(lib_symbols'+''.join(definitions[p['ref']] for p in ps)+')'
    out+=text('A0: Pin-explicit engineering schematic. Named global nets connect between pages.',15.24,15.24)
    col=0;y=30.48
    for p in ps:
        h=p['sch_height'];block=h+17.78
        if y+block>264.16:col+=1;y=30.48
        assert col<4,(key,'sheet overflow')
        x=60.96+col*96.52;cy=round(y+h/2+5.08,4)
        p['sheet']=key
        out+=f'(symbol (lib_id "Sentinel:{p["ref"]}") (at {x} {cy} 0) (unit 1) (in_bom {"no" if p["ref"].startswith("TP") else "yes"}) (on_board yes) (dnp {"yes" if p["dnp"] else "no"}) (uuid "{p["uuid"]}")'
        out+=prop('Reference',p['ref'],x,cy-h/2-3.81)+prop('Value',p['value'],x,cy+h/2+3.81)
        out+=prop('Footprint',p['footprint'],x,cy,True)+prop('MPN',p['mpn'],x,cy,True)
        out+=f'(instances (project "sentinel-mini" (path "/{ROOT_ID}/{sheet_id}" (reference "{p["ref"]}") (unit 1)))))'
        for n,px,py,left in p['sch_pins']:
            ax=round(x+px,4);ay=round(cy-py,4);net=p['pins'][n]
            if net:
                bx=round(ax+(-5.08 if left else 5.08),4)
                out+=f'(wire (pts (xy {ax} {ay}) (xy {bx} {ay})) (stroke (width 0) (type default)) (uuid "{uid(p["ref"]+n+"wire")}"))'
                angle=180 if left else 0
                out+=f'(global_label {q(net)} (shape input) (at {bx} {ay} {angle}) {effect(.85)} (uuid "{uid(p["ref"]+n+"label")}")'+prop('Intersheetrefs','${INTERSHEET_REFS}',bx,ay,True)+')'
            else:out+=f'(no_connect (at {ax} {ay}) (uuid "{uid(p["ref"]+n+"nc")}"))'
        y+=block
    out+=')'
    (CAD/(key+'.kicad_sch')).write_text(out,encoding='utf-8')
root+=text('USB-C charging only / protected 1S battery with 10k NTC / passive GNSS antenna',25.4,33.02)
root+=text('No firmware is included. Review release blockers and ERC/DRC reports before ordering.',25.4,231.14)
for i,net in enumerate(['GND','VBUS','MODEM_VDD']):
    x=50.8+i*60.96;y=254;ref=f'#FLG0{i+1}'
    root+=f'(symbol (lib_id "Sentinel:PWR_FLAG") (at {x} {y} 0) (unit 1) (in_bom no) (on_board no) (dnp no) (uuid "{uid(ref)}")'+prop('Reference',ref,x,y,True)+prop('Value','PWR_FLAG',x,y-3.81)+f'(instances (project "sentinel-mini" (path "/{ROOT_ID}" (reference "{ref}") (unit 1)))))'
    root+=f'(global_label {q(net)} (shape input) (at {x} {y} 0) {effect(.85)} (uuid "{uid(ref+"label")}")'+prop('Intersheetrefs','${INTERSHEET_REFS}',x,y,True)+')'
root+=')'
(CAD/'sentinel-mini.kicad_sch').write_text(root,encoding='utf-8')
# Back-annotate schematic paths into PCB footprints for parity checks.
for fp in board.GetFootprints():
    p=next(p for p in parts if p['ref']==fp.GetReference())
    path=pcb.KIID_PATH();path.push_back(pcb.KIID(ROOT_ID));path.push_back(pcb.KIID(uid('sheet-'+p['sheet'])));path.push_back(pcb.KIID(p['uuid']));fp.SetPath(path)
pcb.SaveBoard(str(CAD/'sentinel-mini.kicad_pcb'),board)
(ROOT/'design.json').write_text(json.dumps({'revision':'A0','status':'engineering-draft','board_mm':[30,40],'parts':parts},indent=2),encoding='utf-8')
print(f'Built {len(parts)} footprints, {len(nets)} nets, 5 schematic pages in {CAD}')
