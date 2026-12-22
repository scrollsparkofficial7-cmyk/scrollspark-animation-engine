import json, os, subprocess, math, textwrap, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from kokoro import KPipeline

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"output"; OUT.mkdir(exist_ok=True)
W,H,FPS=540,960,18
story=json.loads((ROOT/"stories/current.json").read_text())
font_path="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
font=ImageFont.truetype(font_path,27)
small=ImageFont.truetype(font_path,18)

# Kokoro neural TTS, fully local on the GitHub runner. Each character keeps one voice.
voices={"Narrator":"am_michael","Arjun":"am_fenrir","Diya":"af_bella"}
pipeline=KPipeline(lang_code="a")
audio_parts=[]
for i,line in enumerate(story["lines"]):
    speaker=line["speaker"]; voice=voices[speaker]
    chunks=[]
    for _,_,audio in pipeline(line["text"], voice=voice, speed=1.0, split_pattern=r"\n+"):
        chunks.append(np.asarray(audio,dtype=np.float32))
    if not chunks: continue
    audio=np.concatenate(chunks)
    wav=OUT/f"line_{i:02d}.wav"
    import soundfile as sf
    sf.write(str(wav),audio,24000)
    audio_parts.append((wav, i, speaker, line["text"]))

# Build one continuous voice track with deliberate pauses between lines.
concat=[]
for wav,_,_,_ in audio_parts:
    concat.append(f"file '{wav.resolve()}'")
    concat.append("file 'silence.wav'")
silence=np.zeros(int(24000*0.32),dtype=np.float32)
import soundfile as sf
sf.write(str(OUT/"silence.wav"),silence,24000)
(OUT/"audio_list.txt").write_text("\n".join(concat))
subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(OUT/"audio_list.txt"),"-c:a","pcm_s16le",str(OUT/"voice.wav")],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

# Roblox-inspired block-character animation: custom geometry, lighting, depth and camera motion.
def draw_scene(idx, line, t, total):
    img=Image.new("RGB",(W,H)); px=img.load()
    palettes=[((22,34,58),(80,111,143)),((25,37,59),(111,131,151)),((26,43,65),(95,128,150)),((30,42,60),(125,139,150))]
    top,bot=palettes[min(idx//3,3)]
    for y in range(H):
        q=y/H
        c=tuple(int(top[k]*(1-q)+bot[k]*q) for k in range(3))
        for x in range(W): px[x,y]=c
    d=ImageDraw.Draw(img,"RGBA")
    # school windows and soft practical lights
    for x in range(-20,W,145):
        d.rounded_rectangle((x,110,x+105,330),radius=8,fill=(183,213,228,30),outline=(220,235,245,45),width=3)
        d.rectangle((x+8,120,x+97,320),fill=(255,224,170,13))
    # floor perspective
    d.polygon([(0,610),(W,610),(W,H),(0,H)],fill=(24,31,43,255))
    for y in range(630,H,58):
        d.line((0,y,W,y+20),fill=(130,155,180,25),width=2)
    # benches / lunch table
    d.rounded_rectangle((65,625,475,680),radius=10,fill=(104,68,47,255))
    d.rectangle((95,680,115,790),fill=(62,43,35,255)); d.rectangle((425,680,445,790),fill=(62,43,35,255))
    # blocky characters with layered shadows
    def person(cx,cy,shirt,skin,hair,pose=0):
        d.ellipse((cx-85,cy+210,cx+85,cy+245),fill=(0,0,0,65))
        # legs
        d.polygon([(cx-48,cy+130),(cx-5,cy+130),(cx-8,cy+220),(cx-52,cy+220)],fill=(35,48,70,255))
        d.polygon([(cx+5,cy+130),(cx+48,cy+130),(cx+52,cy+220),(cx+8,cy+220)],fill=(42,56,78,255))
        # torso and arms
        d.rounded_rectangle((cx-62,cy+15,cx+62,cy+145),radius=18,fill=shirt)
        d.polygon([(cx-57,cy+32),(cx-91,cy+125),(cx-69,cy+140),(cx-32,cy+65)],fill=shirt)
        d.polygon([(cx+57,cy+32),(cx+91,cy+125),(cx+69,cy+140),(cx+32,cy+65)],fill=shirt)
        # square neck/head
        d.rectangle((cx-20,cy-2,cx+20,cy+28),fill=skin)
        d.rounded_rectangle((cx-54,cy-112,cx+54,cy+4),radius=18,fill=skin)
        d.rounded_rectangle((cx-57,cy-120,cx+57,cy-65),radius=15,fill=hair)
        d.rectangle((cx-54,cy-79,cx-42,cy-25),fill=hair)
        d.rectangle((cx+42,cy-79,cx+54,cy-25),fill=hair)
        d.ellipse((cx-25,cy-55,cx-15,cy-45),fill=(25,30,38,255)); d.ellipse((cx+15,cy-55,cx+25,cy-45),fill=(25,30,38,255))
        d.arc((cx-16,cy-42,cx+16,cy-18),0,180,fill=(90,40,40,255),width=3)
    # Camera framing changes per beat; characters enter gradually.
    if idx<3:
        person(185,420,(54,112,176,255),(193,143,108,255),(35,28,25,255))
        person(385,430,(118,91,157,255),(218,169,135,255),(48,31,25,255))
    elif idx<6:
        person(185,420,(54,112,176,255),(193,143,108,255),(35,28,25,255))
        person(385,420,(118,91,157,255),(218,169,135,255),(48,31,25,255))
    else:
        person(185,420,(54,112,176,255),(193,143,108,255),(35,28,25,255))
        person(385,420,(118,91,157,255),(218,169,135,255),(48,31,25,255))
    # cinematic vignette
    overlay=Image.new("RGBA",(W,H),(0,0,0,0)); od=ImageDraw.Draw(overlay)
    for n in range(12):
        a=8+n*2
        od.rectangle((n*9,n*9,W-n*9,H-n*9),outline=(0,0,0,a),width=12)
    img=Image.alpha_composite(img.convert("RGBA"),overlay).convert("RGB")
    # captions
    d=ImageDraw.Draw(img)
    words=textwrap.wrap(line["text"],width=31)
    box_h=40+len(words)*39
    y=H-180-box_h
    d.rounded_rectangle((25,y,W-25,y+box_h),radius=18,fill=(5,10,18,205),outline=(255,255,255,50),width=2)
    label=f'{line["speaker"].upper()}'
    d.text((45,y+12),label,font=small,fill=(246,205,130))
    for j,word in enumerate(words):
        d.text((45,y+40+j*38),word,font=font,fill="white",stroke_width=1,stroke_fill=(0,0,0))
    return img

# Each line gets its own shot, with subtle push-in and movement.
clips=[]
for n,(_,idx,speaker,spoken) in enumerate(audio_parts):
    line=story["lines"][idx]
    # estimate duration from the actual generated speech file
    data,sr=sf.read(str(OUT/f"line_{idx:02d}.wav"))
    dur=max(2.8,len(data)/sr+0.55)
    frames=max(1,int(dur*FPS))
    clip=OUT/f"shot_{n:02d}.mp4"
    proc=subprocess.Popen(["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","ultrafast","-crf","20","-pix_fmt","yuv420p",str(clip)],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    base=draw_scene(idx,line,0,dur)
    for f in range(frames):
        # gentle camera push via crop/scale
        zoom=1.0+0.025*f/max(1,frames-1)
        cw,ch=int(W/zoom),int(H/zoom)
        left=(W-cw)//2; top=(H-ch)//2
        frame=base.crop((left,top,left+cw,top+ch)).resize((W,H),Image.Resampling.LANCZOS)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close(); proc.wait()
    clips.append(clip)
(OUT/"shots.txt").write_text("\n".join([f"file '{p.resolve()}'" for p in clips]))
subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(OUT/"shots.txt"),"-i",str(OUT/"voice.wav"),"-map","0:v","-map","1:a","-shortest","-c:v","libx264","-preset","medium","-crf","19","-c:a","aac","-b:a","160k","-movflags","+faststart",str(OUT/"ScrollSpark_The_Girl_Who_Sat_Alone.mp4")],check=True)
print("Created",OUT/"ScrollSpark_The_Girl_Who_Sat_Alone.mp4")
