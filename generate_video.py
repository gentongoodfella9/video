from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,math,wave,struct,subprocess,shutil

ROOT=Path(__file__).parent
ASSET=ROOT/"assets/advertisement_art.png"
SCENES=json.loads((ROOT/"src/scenes.json").read_text())
OUT=ROOT/"output"; FR=OUT/"frames"
FR.mkdir(parents=True,exist_ok=True)
W,H=1280,720; FPS=24; DURATION=max(x["end"] for x in SCENES)
FB="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FRG="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

def ft(n,b=True): return ImageFont.truetype(FB if b else FRG,n)
def cover(im,z=1.0,c=(.5,.5)):
    s=max(W/im.width,H/im.height)*z
    nw,nh=int(im.width*s),int(im.height*s)
    r=im.resize((nw,nh),Image.Resampling.LANCZOS)
    x=max(0,min(nw-W,int((nw-W)*c[0]))); y=max(0,min(nh-H,int((nh-H)*c[1])))
    return r.crop((x,y,x+W,y+H))
def bubble(d,box,text):
    x1,y1,x2,y2=box
    d.rounded_rectangle(box,24,fill=(255,255,255,245),outline=(255,132,0,255),width=4)
    d.polygon([(x2-95,y2),(x2-62,y2),(x2-72,y2+35)],fill=(255,255,255,245))
    words=text.split(); lines=[]; line=""; mw=x2-x1-40
    for w in words:
        q=(line+" "+w).strip()
        if d.textbbox((0,0),q,font=ft(24))[2]<=mw: line=q
        else: lines.append(line); line=w
    if line: lines.append(line)
    yy=y1+22
    for ln in lines[:4]:
        d.text(((x1+x2)//2,yy),ln,font=ft(24),anchor="ma",fill=(20,20,20)); yy+=34

base=Image.open(ASSET).convert("RGB")
for i in range(int(DURATION*FPS)):
    t=i/FPS
    s=next(s for s in SCENES if s["start"]<=t<s["end"]); idx=SCENES.index(s)
    local=t-s["start"]; span=s["end"]-s["start"]; p=local/span
    c=(.18,.45) if idx==0 else (.52,.43) if idx==1 else (.78,.46) if idx==2 else (.50,.48)
    im=cover(base,1.10+.055*p,c).convert("RGBA")
    im=Image.alpha_composite(im,Image.new("RGBA",(W,H),(0,0,0,35)))
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((30,24,460,77),18,fill=(0,0,0,165))
    d.text((52,50),"KENYA iPHONE SHOP",font=ft(24),anchor="lm",fill=(255,132,0))
    d.rounded_rectangle((W-280,24,W-30,77),18,fill=(255,132,0,235))
    d.text((W-155,50),s["speaker"],font=ft(19),anchor="mm",fill=(0,0,0))
    slide=int((max(0,.18-p)/.18)*70) if p<.18 else 0
    bubble(d,(55,105-slide,740,255-slide),s["dialogue"])
    if p>.35: d.text((W/2,H-72),s["reaction"],font=ft(38),anchor="mm",fill="white",stroke_width=2,stroke_fill="black")
    if idx==3 and p>.45:
        q=min(1,(p-.45)/.18); a=int(220*q); e=int(255*q)
        d.rounded_rectangle((205,395,1075,685),32,fill=(0,0,0,a),outline=(255,132,0,e),width=4)
        d.text((W/2,445),"KENYA iPHONE SHOP",font=ft(48),anchor="ma",fill=(255,132,0,e))
        d.text((W/2,510),"iPhones • Kenya-wide delivery",font=ft(27),anchor="ma",fill=(255,255,255,e))
        d.rounded_rectangle((400,550,880,620),22,fill=(255,132,0,e))
        d.text((W/2,585),"WHATSAPP 0725 358 095",font=ft(28),anchor="mm",fill=(0,0,0,e))
    if idx>0 and local<.16:
        d.rectangle((0,0,W,H),fill=(255,255,255,int(120*(1-local/.16))))
    im.convert("RGB").save(FR/f"frame_{i:04d}.jpg",quality=90)

sr=44100; samples=int(DURATION*sr); buf=bytearray(b"\x00\x00"*samples)
def tone(t0,dur,freq,amp):
    a=int(t0*sr); b=min(samples,int((t0+dur)*sr))
    for j in range(a,b):
        tt=(j-a)/sr; v=int(32767*amp*math.exp(-4*tt/dur)*math.sin(2*math.pi*freq*tt))
        o=j*2; old=struct.unpack("<h",buf[o:o+2])[0]
        buf[o:o+2]=struct.pack("<h",max(-32768,min(32767,old+v)))
for k in range(int(DURATION*2)): tone(k*.5,.32,[196,247,294,330][k%4],.075)
for x in [7,14,22,29.2]:
    tone(x,.15,880,.20); tone(x+.10,.15,1175,.16)
audio=OUT/"audio.wav"
with wave.open(str(audio),"wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(buf))
video=OUT/"kenya-iphone-shop-ad.mp4"
subprocess.run(["ffmpeg","-y","-framerate",str(FPS),"-i",str(FR/"frame_%04d.jpg"),"-i",str(audio),"-c:v","libx264","-preset","medium","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-shortest","-movflags","+faststart",str(video)],check=True)
print(video)
