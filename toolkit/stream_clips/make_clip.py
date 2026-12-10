# usage: python3 make_clip.py spec.json  -> builds a vertical stream-clip Short (facecam under gameplay)
# spec keys: out_dir, name, src, series, credit, segments [[start,end] source seconds],
#   hook {big1:[..], big2:[..]}, captions [[[lines], out_start, out_end]], optional bleeps [[out_start,out_end]],
#   optional game_crop "w:h:x:y" (default 1440:860:160:0 = gameplay without the bottom subtitles),
#   optional cam_crop "w:h:x:y" (default 316:300:1602:4 = Ducky Bhai facecam, top right)
import json, sys, subprocess, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
S = json.load(open(sys.argv[1])); OUT = S["out_dir"]; os.makedirs(OUT, exist_ok=True)
SRC = S["src"]; W, H = 1080, 1920
ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
ARCH = "/usr/share/fonts/truetype/google-fonts/ofl/archivoblack/ArchivoBlack-Regular.ttf"
PINK=(255,46,147); TEAL=(0,229,255); DARK=(12,8,24); WHITE=(255,255,255)
def text_img(lines, font, size, fill=WHITE, glow=PINK, stroke=7, maxw=1000):
    f = ImageFont.truetype(font, size)
    while max(f.getbbox(l)[2] for l in lines) > maxw and size > 30:
        size -= 4; f = ImageFont.truetype(font, size)
    lh = int(size*1.08); h = lh*len(lines)+40
    im = Image.new("RGBA", (W, h), (0,0,0,0)); d = ImageDraw.Draw(im)
    for i,l in enumerate(lines):
        w = f.getbbox(l)[2]; x=(W-w)//2; y=10+i*lh
        d.text((x+6,y+7), l, font=f, fill=glow+(255,), stroke_width=stroke, stroke_fill=glow+(255,))
        d.text((x,y), l, font=f, fill=fill+(255,), stroke_width=stroke, stroke_fill=(0,0,0,255))
    return im
def pill(text, size, fg, bg, border):
    f = ImageFont.truetype(ARCH, size); b=f.getbbox(text); w=b[2]+size*1.2; h=size*1.7
    im = Image.new("RGBA",(int(w)+8,int(h)+8),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([4,4,w+4,h+4], radius=h/2, fill=bg+(255,), outline=border+(255,), width=4)
    d.text((4+size*0.6, 4+(h-b[3])/2-b[1]/2), text, font=f, fill=fg+(255,)); return im
def canvas(): return Image.new("RGBA",(W,H),(0,0,0,0))
def paste_c(c, im, y): c.alpha_composite(im, ((W-im.width)//2, y))
# segment list -> concat
segs = S["segments"]; total = sum(b-a for a,b in segs)
# overlays
ovs = []  # (png, start, end)
# persistent: brand+series pills top, credit bottom
c = canvas(); p1 = pill("WASTED MOMENTS", 30, WHITE, DARK, PINK); p2 = pill(S["series"], 30, DARK, TEAL, TEAL)
x = (W-p1.width-p2.width-16)//2; c.alpha_composite(p1,(x,40)); c.alpha_composite(p2,(x+p1.width+16,40))
cr = pill(S["credit"], 28, WHITE, DARK, TEAL); paste_c(c, cr, H-cr.height-40)
c.save(f"{OUT}/ov_base.png"); ovs.append(("ov_base.png",0,total))
# hook (0-2.4s) big text in top zone
h = S["hook"]; c = canvas()
b1 = text_img(h["big1"], ANTON, 136, maxw=1020); b2 = text_img(h["big2"], ANTON, 88, glow=TEAL, maxw=1020)
paste_c(c,b1,100); paste_c(c,b2,100+b1.height-30)
c.save(f"{OUT}/ov_hook.png"); ovs.append(("ov_hook.png",0,2.4))
# captions: [text lines, start, end] in output seconds -> top zone after hook
for i,(lines,a,bb) in enumerate(S["captions"]):
    c = canvas(); t = text_img(lines, ANTON, 104, maxw=1020); paste_c(c,t,120)
    c.save(f"{OUT}/ov_c{i}.png"); ovs.append((f"ov_c{i}.png",a,bb))
# ffmpeg graph
with open(f"{OUT}/segs.txt","w") as L:
    for i,(a,b) in enumerate(segs):
        subprocess.run(["ffmpeg","-y","-loglevel","error","-ss",str(a),"-i",SRC,"-t",str(b-a),"-vf","fps=30","-c:v","libx264","-preset","ultrafast","-crf","16","-c:a","aac","-b:a","256k","-ar","48000",f"{OUT}/seg{i}.mp4"],check=True)
        L.write(f"file 'seg{i}.mp4'\n")
subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",f"{OUT}/segs.txt","-c","copy",f"{OUT}/joined.mp4"],check=True)
SRC = f"{OUT}/joined.mp4"
bl = S.get("bleeps", [])
if bl:
    e = "+".join(f"between(t,{a},{b})" for a,b in bl)
    fc = [f"[0:v]null[cv];[0:a]volume=0:enable='{e}',loudnorm=I=-14:TP=-1.5[a1];sine=frequency=1000:sample_rate=48000:duration={total},volume=0.2,volume=0:enable='not({e})'[bp];[a1][bp]amix=inputs=2:duration=first:normalize=0[ca]"]
else:
    fc = ["[0:v]null[cv];[0:a]loudnorm=I=-14:TP=-1.5[ca]"]
fc.append("[cv]split=3[g1][g2][g3]")
GC = S.get("game_crop","1440:860:160:0"); CC = S.get("cam_crop","316:300:1602:4")
fc.append(f"[g1]crop={GC},scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:3,eq=brightness=-0.25[bg]")
GY = 400; fc.append(f"[g2]crop={GC},scale=1080:-2[game]")
fc.append(f"[g3]crop={CC},scale=760:-2[cam]")
fc.append(f"[bg][game]overlay=0:{GY}[t1];[t1][cam]overlay=(W-w)/2:{GY+int(1080*int(GC.split(":")[1])/int(GC.split(":")[0]))+30}[t2]")
last = "t2"
for j,(png,a,b) in enumerate(ovs):
    fc.append(f"[{last}][{j+1}:v]overlay=0:0:enable='between(t,{a},{b})'[o{j}]"); last=f"o{j}"
cmd = ["ffmpeg","-y","-loglevel","error","-i",SRC] + sum([["-loop","1","-t",str(total),"-i",f"{OUT}/{p}"] for p,_,_ in ovs],[]) + \
 ["-filter_complex",";".join(fc),"-map",f"[{last}]","-map","[ca]","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",
  "-c:a","aac","-b:a","192k","-movflags","+faststart","-t",str(total),f"{OUT}/{S['name']}"]
subprocess.run(cmd, check=True)
subprocess.run(["ffmpeg","-y","-loglevel","error","-ss","0","-i",f"{OUT}/{S['name']}","-frames:v","1","-q:v","2",f"{OUT}/thumbnail.jpg"],check=True)
print("done", total)
