#!/usr/bin/env python3
"""BerapaLamaSampai motion-graphic renderer (GitHub Actions).
Usage: python3 render.py configs/<slug>.json
Output: out/<slug>.mp4 + out/<slug>-contact.jpg + out/<slug>-qc.json
Format: animated route map + moving animal + counter synced to subtitle,
karaoke max 3 words, watermark bybitzy.id moving + mirror, BGM ducked
under VO (sidechain), SFX synced, seamless loop (last 1s crossfade to frame 0).
VO mp3s are committed base64 in vo/<slug>-N.mp3.b64 (generated with Gemini
TTS Sadaltager on PC; API key never leaves PC)."""
import base64, json, math, os, subprocess, sys, wave
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = os.path.dirname(os.path.abspath(__file__))
def font(name, size):
    for p in (os.path.join(ROOT, "fonts", name),
              os.path.expanduser(f"~/.fonts/{name}"),
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()
FB = lambda s: font("Poppins-Bold.ttf", s)
FR = lambda s: font("Poppins-Regular.ttf", s)
FE = lambda s: font("Poppins-ExtraBold.ttf", s)

P = [(300, 610), (760, 680), (280, 940), (780, 1200), (430, 1470)]
def route(t):
    pts = [P[0]] + P + [P[-1]]; n = len(P) - 1
    seg = min(int(t * n), n - 1); u = t * n - seg
    p0, p1, p2, p3 = pts[seg], pts[seg+1], pts[seg+2], pts[seg+3]
    return tuple(0.5*((2*p1[i]) + (-p0[i]+p2[i])*u + (2*p0[i]-5*p1[i]+4*p2[i]-p3[i])*u*u
                      + (-p0[i]+3*p1[i]-3*p2[i]+p3[i])*u**3) for i in (0, 1))
def rr(d, box, r, **k): d.rounded_rectangle(box, r, **k)

def monas(d, x, y, s=1):
    d.polygon([(x-28*s,y),(x+28*s,y),(x+10*s,y-190*s),(x-10*s,y-190*s)], fill=(245,240,225), outline=(180,170,150))
    d.rectangle([x-55*s,y-205*s,x+55*s,y-185*s], fill=(230,220,195))
    d.polygon([(x-14*s,y-205*s),(x+14*s,y-205*s),(x,y-265*s)], fill=(240,180,40))
    d.ellipse([x-70*s,y-8*s,x+70*s,y+16*s], fill=(120,180,110))
def gedung_sate(d, x, y, s=1):
    d.rectangle([x-110*s,y-90*s,x+110*s,y], fill=(245,240,225), outline=(180,170,150))
    for i,dx in enumerate(range(-90, 91, 36)):
        d.rectangle([x+dx*s-10*s,y-60*s,x+dx*s+10*s,y], fill=(170,195,210))
    for i in range(6):
        wdt = (120 - i*18)*s
        d.rectangle([x-wdt/2, y-(90+i*26)*s, x+wdt/2, y-(78+i*26)*s], fill=(200,90,60))
    d.line([x,y-250*s,x,y-300*s], fill=(120,120,120), width=int(5*s))
    d.ellipse([x-12*s,y-322*s,x+12*s,y-298*s], fill=(240,180,40))
    d.ellipse([x-130*s,y-8*s,x+130*s,y+16*s], fill=(120,180,110))
def gate(d, x, y, label, s=1):
    d.rectangle([x-130*s,y-140*s,x-100*s,y], fill=(60,140,90))
    d.rectangle([x+100*s,y-140*s,x+130*s,y], fill=(60,140,90))
    rr(d,[x-150*s,y-195*s,x+150*s,y-130*s],14,fill=(45,120,75))
    d.text((x,y-182*s),label,font=FB(int(40*s)),fill=(255,255,255),anchor="ma")
def tree(d, x, y, s=1):
    d.rectangle([x-8*s,y-70*s,x+8*s,y], fill=(120,80,45))
    for dx,dy,r in [(0,-130,62),(-48,-95,45),(48,-95,45)]:
        d.ellipse([x+(dx-r)*s,y+(dy-r)*s,x+(dx+r)*s,y+(dy+r)*s], fill=(70,155,85))
def flower(d, x, y, s=1, col=(240,110,160)):
    d.line([x,y,x,y-70*s], fill=(70,155,85), width=int(7*s))
    for a in range(6):
        cx, cy = x+math.cos(a*math.pi/3)*34*s, y-85*s+math.sin(a*math.pi/3)*34*s
        d.ellipse([cx-26*s,cy-26*s,cx+26*s,cy+26*s], fill=col)
    d.ellipse([x-20*s,y-105*s,x+20*s,y-65*s], fill=(250,200,60))

def bee(d, x, y, s, t):
    flap = math.sin(t*40)*18*s
    for dx,dy in [(-30,-70),(35,-78)]:
        d.ellipse([x+(dx-55)*s, y+(dy-28)*s-flap, x+(dx+55)*s, y+(dy+28)*s-flap],
                  fill=(200,230,250,170), outline=(150,190,220))
    d.ellipse([x-105*s,y-62*s,x+105*s,y+62*s], fill=(250,200,50), outline=(190,140,20), width=int(5*s))
    for dx in (-45, 5, 52):
        d.pieslice([x+(dx-26)*s,y-62*s,x+(dx+26)*s,y+62*s], 90, 270, fill=(60,45,35))
    d.polygon([(x-105*s,y-18*s),(x-150*s,y),(x-105*s,y+18*s)], fill=(60,45,35))
    d.ellipse([x+62*s,y-34*s,x+96*s,y+2*s], fill=(50,40,30))
    d.arc([x+58*s,y+2*s,x+102*s,y+40*s], 10, 120, fill=(120,85,20), width=int(5*s))
    for dx in (-40, 0, 40):
        d.line([x+dx*s,y+55*s,x+(dx-14)*s,y+95*s], fill=(60,45,35), width=int(8*s))
def dragonfly(d, x, y, s, t):
    flap = math.sin(t*46)*14*s
    for dx,dy,ln in [(-10,-55,150),(25,-48,135),(-25,30,140),(15,38,125)]:
        d.ellipse([x+(dx-ln)*s, y+(dy-20)*s-flap, x+(dx+ln)*s, y+(dy+20)*s-flap],
                  fill=(190,230,245,150), outline=(130,190,220))
    d.line([x-150*s,y+28*s,x+95*s,y-18*s], fill=(30,150,180), width=int(26*s))
    for i in range(6):
        bx = x-(120-i*34)*s; by = y+(22-i*7)*s
        d.ellipse([bx-17*s,by-15*s,bx+17*s,by+15*s], fill=(40,175,200))
    d.ellipse([x+78*s,y-52*s,x+138*s,y+8*s], fill=(25,130,165))
    d.ellipse([x+88*s,y-46*s,x+116*s,y-14*s], fill=(20,60,90))
    d.ellipse([x+112*s,y-44*s,x+138*s,y-16*s], fill=(20,60,90))
def butterfly(d, x, y, s, t):
    flap = 0.74 + 0.26*math.sin(t*9)   # wing openness
    for side in (-1, 1):
        wx = x + side*105*s*flap
        d.ellipse([min(x,wx)-10*s, y-120*s, max(x,wx)+10*s, y-5*s], fill=(245,130,40), outline=(60,40,25), width=int(5*s))
        d.ellipse([min(x,wx)-5*s, y-2*s, max(x,wx)+5*s, y+95*s], fill=(250,160,60), outline=(60,40,25), width=int(5*s))
        for fx,fy in [(0.55,-80),(0.8,-45),(0.6,45)]:
            cx, cy = x+side*105*s*flap*fx, y+fy*s
            d.ellipse([cx-13*s,cy-13*s,cx+13*s,cy+13*s], fill=(255,245,230))
    d.ellipse([x-17*s,y-85*s,x+17*s,y+95*s], fill=(60,40,25))
    d.ellipse([x-24*s,y-118*s,x+24*s,y-72*s], fill=(60,40,25))
    for side in (-1,1):
        d.line([x,y-110*s,x+side*42*s,y-160*s], fill=(60,40,25), width=int(5*s))
        d.ellipse([x+side*42*s-9*s,y-169*s,x+side*42*s+9*s,y-151*s], fill=(60,40,25))
ANIMALS = {"bee": bee, "dragonfly": dragonfly, "butterfly": butterfly}

def fmt_hours(h):
    hh = int(h); mm = int(round((h-hh)*60))
    if mm == 60: hh, mm = hh+1, 0
    return f"{hh}:{mm:02d}"

def make_frame(cfg, t):
    dur = cfg["duration"]; dist = cfg["distance_km"]; total_h = cfg["total_hours"]
    accent = tuple(cfg["accent"])
    img = Image.new("RGB", (W,H), (252,246,230)); d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0,0,W,300], fill=(190,225,245))
    for cx,cy in [(150,110),(850,80),(620,170)]:
        for dx,r in [(0,55),(-55,40),(55,42)]:
            d.ellipse([cx+dx-r,cy-r*0.6,cx+dx+r,cy+r*0.6], fill=(255,255,255,220))
    d.ellipse([-250,1580,500,2050], fill=(175,220,165))
    d.ellipse([600,1620,1350,2080], fill=(150,210,150))
    d.text((540,52), cfg["title"], font=FE(70), fill=(35,60,70), anchor="ma")
    d.text((540,140), cfg["subtitle"], font=FR(37), fill=(90,110,115), anchor="ma")
    # progress: move 1s..dur-4, hold payoff, loop fade handled by caller
    p = max(0.0, min(1.0, (t-1)/(dur-5)))
    pe = p*p*(3-2*p)*0.15 + p*0.85
    km = pe*dist; hrs = pe*total_h
    rr(d,[265,212,815,342],28,fill=(35,60,70))
    d.text((540,226), f"JAM {fmt_hours(hrs)}  •  {km:.0f} KM", font=FE(56), fill=(255,225,90), anchor="ma")
    pts = [route(i/200) for i in range(201)]
    for i in range(0,200,4): d.line([pts[i],pts[i+2]], fill=(190,185,170), width=14)
    if pe > 0:
        done = [route(i/200*pe) for i in range(201)]
        d.line(done, fill=accent, width=16)
    monas(d, 300, 610, 0.95); d.text((300,628), "MONAS", font=FB(36), fill=(35,60,70), anchor="ma")
    if cfg.get("dest_icon") == "gedung_sate":
        gedung_sate(d, 430, 1520, 1.0); d.text((430,1540), cfg["dest_label"], font=FE(42), fill=(35,90,60), anchor="ma")
    else:
        gate(d, 430, 1520, cfg.get("gate_label","KEBUN RAYA"), 1.0)
        d.text((430,1540), cfg["dest_label"], font=FE(42), fill=(35,90,60), anchor="ma")
    for frac, lab in cfg.get("waypoints", []):
        mx, my = route(frac)
        d.ellipse([mx-13,my-13,mx+13,my+13], fill=(255,255,255), outline=accent, width=5)
        d.text((mx,my+24), lab, font=FB(30), fill=(120,100,80), anchor="ma")
    tree(d,170,1640,1.1); tree(d,900,1600,1.25); tree(d,975,1680,0.9)
    for fx,fy,fc in cfg.get("flowers", []):
        flower(d, fx, fy, 1.0, tuple(fc))
    # fuel gauge (bee twist)
    if cfg.get("fuel_gauge"):
        fuel = max(0.06, 1-pe*0.94) if t < dur-9 else min(1.0, 0.06+(t-(dur-9))*0.35)
        rr(d,[700,380,1010,450],18,fill=(255,255,255,230),outline=(180,170,150),width=3)
        d.text((720,392), "BENSIN", font=FB(30), fill=(90,80,60), anchor="la")
        rr(d,[720,428,990,442],7,fill=(230,225,210))
        col = (220,70,50) if fuel < 0.25 else (90,190,90)
        rr(d,[720,428,720+270*fuel,442],7,fill=col)
    # animal
    sx, sy = route(pe); bob = math.sin(t*5)*7
    ANIMALS[cfg["animal"]](d, sx, sy-70+bob, 1.15, t)
    # payoff banner
    if t > dur-7.5:
        a = min(1.0, (t-(dur-7.5))/0.6)
        rr(d,[120,1585,960,1735],26,fill=accent+(int(255*a),))
        d.text((540,1602), cfg["payoff"], font=FE(56), fill=(255,255,255,int(255*a)), anchor="ma")
        d.text((540,1672), cfg["payoff_sub"], font=FB(34), fill=(255,255,255,int(235*a)), anchor="ma")
    # karaoke subtitle max 3 words
    for line in cfg["vo"]:
        st, vd = line["start"], line["dur"]
        if st <= t < st+vd:
            words = line["text"].replace("—"," ").split()
            chunks = [" ".join(words[i:i+3]) for i in range(0,len(words),3)]
            weights = [len(c) for c in chunks]; tot = sum(weights)
            acc = st; cur = chunks[-1]
            for c,wgt in zip(chunks,weights):
                span = vd*wgt/tot
                if acc <= t < acc+span: cur = c; break
                acc += span
            f = FE(64)
            tw = d.textlength(cur.upper(), font=f)
            rr(d,[540-tw/2-26,1748,540+tw/2+26,1842],20,fill=(20,30,38,205))
            d.text((540,1762), cur.upper(), font=f, fill=(255,225,90), anchor="ma",
                   stroke_width=2, stroke_fill=(0,0,0))
            break
    # watermark moving + mirror
    wx = 540 + math.sin(t*0.55)*330
    d.text((wx,1872), "bybitzy.id", font=FB(30), fill=(90,90,90,110), anchor="ma")
    d.text((1080-wx,1872), "bybitzy.id", font=FB(30), fill=(90,90,90,70), anchor="ma")
    return img

# ---------- audio synth (stdlib only) ----------
SR = 44100
def synth_bgm(dur):
    chords = [[261.63,329.63,392.0],[220.0,261.63,329.63],[174.61,220.0,261.63],[196.0,246.94,293.66]]
    out = []
    for i in range(int(SR*dur)):
        t = i/SR; bar = int(t//2) % 4; bt = t % 2
        v = 0.0
        for f in chords[bar]:
            v += 0.10*math.sin(2*math.pi*f*t) + 0.035*math.sin(2*math.pi*f*2*t)
        arp = chords[bar][int(bt*4) % 3]*2
        ph = (bt*4) % 1
        v += 0.16*math.sin(2*math.pi*arp*t)*math.exp(-ph*6)
        v += 0.05*math.sin(2*math.pi*chords[bar][0]/2*t)
        fade = min(1.0, t/0.8, max(0.0,(dur-t))/1.2)
        out.append(v*fade)
    return out
def synth_sfx(cfg):
    dur = cfg["duration"]; out = [0.0]*int(SR*dur)
    kind = cfg["animal"]
    for i in range(len(out)):
        t = i/SR
        if 1 < t < dur-4:  # wing buzz/flutter while travelling
            if kind == "bee":
                f = 185 + 25*math.sin(t*2.1)
                out[i] += 0.05*(1 if math.sin(2*math.pi*f*t) > 0 else -1)*(0.6+0.4*math.sin(t*13))
            elif kind == "dragonfly":
                out[i] += 0.028*math.sin(2*math.pi*320*t)*(0.5+0.5*math.sin(t*47))
            else:
                out[i] += 0.02*math.sin(2*math.pi*140*t)*(0.5+0.5*math.sin(t*9))
    ding_t = dur-7.5
    for i in range(int(SR*1.4)):
        t = i/SR; idx = int(ding_t*SR)+i
        if idx < len(out):
            out[idx] += 0.30*math.sin(2*math.pi*1318*t)*math.exp(-t*4) \
                      + 0.18*math.sin(2*math.pi*1975*t)*math.exp(-t*5)
    return out
def write_wav(path, samples):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b"".join(int(max(-1,min(1,s))*32767).to_bytes(2,"little",signed=True) for s in samples))

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-2500:]); sys.exit(f"FAILED: {' '.join(cmd[:3])}...")
    return r

def main():
    cfg = json.load(open(sys.argv[1]))
    slug, dur = cfg["slug"], cfg["duration"]
    os.makedirs(os.path.join(ROOT,"out"), exist_ok=True)
    tmp = os.path.join(ROOT,"out",f".tmp-{slug}"); os.makedirs(tmp, exist_ok=True)
    # decode VO
    vo_files = []
    for i, line in enumerate(cfg["vo"], 1):
        b64 = os.path.join(ROOT,"vo",f"{slug}-{i}.mp3.b64")
        mp3 = os.path.join(tmp,f"vo{i}.mp3")
        open(mp3,"wb").write(base64.b64decode(open(b64).read()))
        vo_files.append(mp3)
    write_wav(os.path.join(tmp,"bgm.wav"), synth_bgm(dur))
    write_wav(os.path.join(tmp,"sfx.wav"), synth_sfx(cfg))
    # silent video, loop crossfade last 1s -> frame 0
    silent = os.path.join(tmp,"silent.mp4")
    ff = subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24",
        "-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264","-pix_fmt","yuv420p",
        "-crf","18","-preset","veryfast",silent], stdin=subprocess.PIPE)
    first = make_frame(cfg, 0.0)
    for i in range(FPS*dur):
        t = i/FPS; fr = make_frame(cfg, t)
        if t > dur-1.0:
            fr = Image.blend(fr, first, (t-(dur-1.0))/1.0)
        ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode != 0: sys.exit("FAILED silent render")
    # contact sheet
    ims = [make_frame(cfg, tt) for tt in (0.5, 9, 18, 27, 35, dur-3)]
    c = Image.new("RGB",(1080,1280),(255,255,255))
    for i,im in enumerate(ims): c.paste(im.resize((360,640)), ((i%3)*360,(i//3)*640))
    c.save(os.path.join(ROOT,"out",f"{slug}-contact.jpg"), quality=88)
    # audio mix: VO forward, BGM sidechain-ducked, SFX under
    inputs = ["-i", silent, "-i", os.path.join(tmp,"bgm.wav"), "-i", os.path.join(tmp,"sfx.wav")]
    for f in vo_files: inputs += ["-i", f]
    delays = ";".join(f"[{3+i}:a]adelay={int(cfg['vo'][i]['start']*1000)}:all=1,volume=1.25[v{i}]"
                      for i in range(len(vo_files)))
    vmix = "".join(f"[v{i}]" for i in range(len(vo_files))) + \
           f"amix=inputs={len(vo_files)}:normalize=0,apad=whole_dur={dur}[vo]"
    fc = (f"{delays};{vmix};[vo]asplit=2[vomain][vokey];"
          f"[1:a]volume=0.55[bgm];[bgm][vokey]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=350[bgmd];"
          f"[2:a]volume=0.8[sfx];[vomain][bgmd][sfx]amix=inputs=3:normalize=0,"
          f"loudnorm=I=-14:TP=-1.0[aout]")
    out = os.path.join(ROOT,"out",f"{slug}.mp4")
    run(["ffmpeg","-y","-v","error"]+inputs+["-filter_complex",fc,"-map","0:v","-map","[aout]",
         "-c:v","copy","-c:a","aac","-b:a","160k","-t",str(dur),out])
    # QC probe
    pr = run(["ffprobe","-v","error","-show_entries","format=duration,size",
              "-show_entries","stream=codec_type,width,height","-of","json",out])
    qc = {"slug":slug,"probe":json.loads(pr.stdout),
          "math":f"{cfg['distance_km']} km / {cfg['speed_kmh']} km/jam = {cfg['total_hours']} jam",
          "vo_lines":len(cfg["vo"])}
    json.dump(qc, open(os.path.join(ROOT,"out",f"{slug}-qc.json"),"w"), indent=1)
    print("rendered", out, qc["probe"]["format"])

if __name__ == "__main__":
    main()
