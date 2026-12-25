"""Generate silent vertical video from user text and timed lyric lines."""
import math, os, re, shutil, subprocess, tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

def timeline(kind,text):
    rows=[x.strip() for x in text.splitlines() if x.strip()]
    if not 1<=len(rows)<=40:
        raise ValueError("Use 1–40 lines")
    frames=[]
    for i,row in enumerate(rows):
        if kind=="lyrics":
            m=re.fullmatch(r"\[(\d{1,2}):([0-5]\d(?:\.\d{1,3})?)\](.+)",row)
            if not m:
                raise ValueError("Use [00:00.00] text")
            at=int(m[1])*60+float(m[2])
            row=m[3].strip()
        else:
            at=i*4
        if not row or at>180 or (frames and at-frames[-1][0]<.25):
            raise ValueError("Check text and timing")
        frames.append((at,row))
    if frames[0][0]>.05:
        frames.insert(0,(0,""))
    return frames

def font(size):
    for file in [os.environ.get("AKA_FONT"),"C:/Windows/Fonts/msyh.ttc",
                 "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc","C:/Windows/Fonts/arial.ttf","DejaVuSans.ttf"]:
        if file:
            try:return ImageFont.truetype(file,size)
            except OSError:pass
    raise ValueError("Set AKA_FONT to a local font path")

def card(kind,title,line,i,total):
    ink,bg={"tech":("#6bfedf","#081924"),"lyrics":("#d1b9ff","#191227"),"info":("#4231b9","#f1f0ff")}[kind]
    main="#191831" if kind=="info" else "#ffffff"
    im=Image.new("RGB",(720,1280),bg)
    d=ImageDraw.Draw(im)
    if kind=="tech":
        for x in range(0,720,36):
            for y in range(0,1280,36):d.point((x,y),fill="#54888a")
        for j in range(36):
            pts=[(x,305+35*math.sin(x/80+j/8+i)+j*2) for x in range(0,720,4)]
            d.line(pts,fill=(32,92+j*4,120+j*2))
    elif kind=="lyrics":
        for j in range(40):
            r=70+j*4
            d.ellipse((540-r,210-r,540+r,210+r),outline=(52+j,33+j,84+j))
    else:
        for j in range(4):d.rounded_rectangle((58+j*66,278-j*24,106+j*66,344),12,fill=ink)
    d.text((54,114),f"{kind.upper()}    /    {i+1:02} — {total:02}",font=font(22),fill=ink)
    for size in range(32,13,-2):
        f=font(size)
        if d.textlength(title,font=f)<600:break
    if d.textlength(title,font=f)>610:raise ValueError("Shorten title")
    d.text((54,175),title,font=f,fill=main)
    for size in range(58,25,-4):
        f=font(size)
        lines=[]
        for part in line.split("|"):
            buf=""
            for word in re.findall(r"[\u3400-\u9fff]|[^\s\u3400-\u9fff]+\s*|\s",part.strip()):
                if d.textlength(buf+word,font=f)>595:
                    lines.append(buf.strip());buf=""
                buf+=word
            lines.append(buf.strip())
        if len(lines)*size*1.55<510 and all(d.textlength(s,font=f)<606 for s in lines):break
    else:raise ValueError("Shorten a slide")
    y=685-len(lines)*size*.76
    for j,s in enumerate(lines):
        d.text((56,y),s,font=f,fill=ink if j==0 else main)
        y+=size*1.55
    d.line((56,1060,645,1060),fill="#827a9b",width=3)
    d.line((56,1060,56+589*(i+1)/total,1060),fill=ink,width=6)
    return im

def render(kind,title,text):
    slides=timeline(kind,text)
    binary=shutil.which("ffmpeg")
    if not binary:
        import imageio_ffmpeg
        binary=imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        source=[]
        for i,(at,line) in enumerate(slides):
            card(kind,title,line,i,len(slides)).save(p/f"{i}.png")
            duration=slides[i+1][0]-at if i+1<len(slides) else 4
            source.extend([f"file '{i}.png'",f"duration {duration:.4f}"])
        source.append(f"file '{i}.png'")
        (p/"slides.txt").write_text("\n".join(source)+"\n")
        subprocess.run([binary,"-nostdin","-loglevel","error","-f","concat","-safe","1","-i","slides.txt",
                        "-t",str(slides[-1][0]+4),"-vf","fps=24,format=yuv420p","-c:v","libx264","-threads","2","-preset","veryfast","-movflags","+faststart","out.mp4"],
                       cwd=p,check=True,timeout=180)
        return (p/"out.mp4").read_bytes()
