"""Draw a dimensioned, explicitly preliminary packaging study."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'mechanical'
OUT.mkdir(exist_ok=True)
im = Image.new('RGB', (1500, 1000), '#f3f5f7')
d = ImageDraw.Draw(im)
font = 'C:/Windows/Fonts/arial.ttf'
f = lambda n: ImageFont.truetype(font, n)
d.text((55,35), 'SENTINEL | Integrated enclosure study', font=f(35), fill='#172b40')
d.text((55,85), '48 x 70 x 28.5 mm  |  30 x 40 mm PCB  |  Internal battery + two antennas', font=f(23), fill='#354b61')
d.text((55,125), 'FIT STUDY ONLY — battery and charging circuit are not approved', font=f(22), fill='#a34613')
s=8
def rect(x,y,w,h,c,origin=(80,220),outline='#172b40'):
    a,b=origin
    d.rectangle((a+x*s,b+y*s,a+(x+w)*s,b+(y+h)*s), fill=c, outline=outline, width=2)
def text(x,y,t,size=19,c='#172b40'):
    d.text((x,y), t,font=f(size),fill=c)
text(80,180,'TOP VIEW — lid removed',23)
rect(0,0,48,70,'#e2e8ed')
rect(9,3,30,40,'#acd9bc')
rect(8,4,32,40,'#b8c1ca')
rect(5,4,38,37,'#7cafd5')
rect(2.7,51,42.6,12.1,'#e7bd78')
text(140,300,'GNSS antenna')
text(136,330,'38 x 37 mm')
text(112,647,'LTE antenna 42.6 x 12.1',17)
text(101,790,'48 mm wide / 70 mm long',21)
text(560,180,'SIDE SECTION — simplified envelopes',23)
ox,oy=560,250
def side(y,z,l,h,color):
    d.rectangle((ox+y*s,oy+(28.5-z-h)*s,ox+(y+l)*s,oy+(28.5-z)*s), fill=color,outline='#172b40',width=2)
side(0,0,70,28.5,'#e2e8ed')
side(1.5,1.5,67,25.5,'#f8f9fa')
side(3,5,40,1,'#acd9bc')
side(4,2.5,38,2.5,'#6b747b')
side(4,6,38,3.5,'#6b747b')
side(4,9.6,40,.6,'#d2d7dc')
side(4,10.2,40,6,'#b8c1ca')
side(4,26.5,37,.15,'#287eb7')
side(51,26.5,12.1,.15,'#d3993c')
d.line((ox+45*s,oy+(28.5-26.5)*s,ox+45*s,oy+(28.5-16.2)*s),fill='#287eb7',width=3)
text(ox+46*s,oy+40,'10.3 mm',18)
text(ox+46*s,oy+64,'clearance',18)
text(560,510,'Battery reserve: 32 x 40 x 6 mm',24)
text(560,548,'Protected 500 mAh, 1 A capability, matched NTC required',20)
text(560,600,'• Plastic enclosure and isolated battery cradle',21)
text(560,638,'• SIM remains on the underside of the PCB',21)
text(560,676,'• USB-C opening at the front; nylon lid screws',21)
text(560,714,'• No external antenna or loose customer-facing battery',21)
text(560,775,'Not shown: harness, coax bends, retention and port seal.',19)
text(560,808,'Actual component fit, RF performance and swelling',19)
text(560,837,'allowance require validation before enclosure release.',19)
text(55,925,'Engineering geometry, not a photograph or a claim of a tested product.',22)
im.save(OUT/'integrated-fit-study.png')
print(OUT/'integrated-fit-study.png')
