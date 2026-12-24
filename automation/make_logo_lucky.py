import glob
from PIL import Image, ImageDraw, ImageFont
S=4; W=1080*S; c=W//2; cx=540
F=sorted(glob.glob("automation/fonts/Inter-*.otf"))[0].rsplit("Inter-",1)[0]
def font(n,s): return ImageFont.truetype(F+f"Inter-{n}.otf", s*S)
im=Image.new("RGB",(W,W),(0,0,0)); d=ImageDraw.Draw(im)
RED=(200,16,46); SIL=(196,200,206); SILD=(140,146,154); SILL=(232,235,238); WH=(255,255,255)
for r,w in ((478,14),(450,3)): d.ellipse([c-r*S,c-r*S,c+r*S,c+r*S],outline=RED,width=w*S)
d.arc([(cx-195)*S,185*S,(cx-85)*S,330*S],90,270,fill=SIL,width=20*S)
d.arc([(cx+85)*S,185*S,(cx+195)*S,330*S],270,90,fill=SIL,width=20*S)
d.pieslice([(cx-150)*S,40*S,(cx+150)*S,400*S],0,180,fill=SIL)
d.rectangle([(cx-150)*S,165*S,(cx+150)*S,222*S],fill=SIL)
d.rounded_rectangle([(cx-162)*S,150*S,(cx+162)*S,178*S],radius=10*S,fill=SILL)
d.arc([(cx-120)*S,120*S,(cx+60)*S,370*S],110,160,fill=SILL,width=12*S)
d.polygon([((cx-22)*S,395*S),((cx+22)*S,395*S),((cx+34)*S,450*S),((cx-34)*S,450*S)],fill=SIL)
d.ellipse([(cx-40)*S,388*S,(cx+40)*S,410*S],fill=SILD)
d.rounded_rectangle([(cx-95)*S,450*S,(cx+95)*S,478*S],radius=6*S,fill=SIL)
d.rounded_rectangle([(cx-120)*S,478*S,(cx+120)*S,520*S],radius=8*S,fill=SILD)
d.rounded_rectangle([200*S,585*S,880*S,680*S],radius=10*S,fill=WH)
def ct(t,y,f,col,sp):
    ws=[d.textlength(ch,font=f)+sp*S for ch in t]; x=c-(sum(ws)-sp*S)/2
    for ch,w in zip(t,ws): d.text((x,y*S),ch,font=f,fill=col,anchor="lm"); x+=w
ct("LUCKY STORY",633,font("ExtraBold",62),(0,0,0),11)
ct("OF THE DAY",752,font("Bold",52),WH,10)
d.rounded_rectangle([330*S,812*S,750*S,822*S],radius=5*S,fill=SIL)
im.resize((1080,1080),Image.LANCZOS).save("logo-new.png")
