"""Assemble a 1080p30 H.264 edit from the browser's genuine screencast frames."""
import argparse
import json
import subprocess
import wave
from pathlib import Path
from PIL import Image
from boards import ROOT, DEMO, EVIDENCE, read

def ffmpeg(*args):
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-nostdin","-y",*map(str,args)],check=True)

def manifest(path, files):
    path.write_text("ffconcat version 1.0\n"+"".join(f"file '{p.as_posix()}'\n" for p in files),encoding="utf-8")

def main(work, final=False, refresh=None):
    clips=[]
    sounds=[]
    time=0
    chapters=[";FFMETADATA1"]
    cues=read(DEMO/("final-cues.json" if final else "cues.json"))
    for index,(chapter,heading,key,duration,_) in enumerate(cues):
        folder=work/"frames"/key
        output=work/(key+".mp4")
        sound=work/(key+"-edit.wav")
        reuse=refresh is not None and key not in refresh and output.is_file() and sound.is_file()
        frames=read(folder/"frames.json") if not reuse else []
        data=["ffconcat version 1.0"]
        for i,(at,name) in enumerate(frames):
            stop=frames[i+1][0] if i+1<len(frames) else duration
            with Image.open(folder/name) as frame:
                normalized=frame.convert("RGB").resize((1920,1080),Image.Resampling.LANCZOS)
                normalized.save(folder/("edit-"+name),quality=94,subsampling=0)
            data.extend([f"file 'edit-{name}'","option framerate 30",f"duration {max(0,stop-at):.5f}"])
        if not reuse:
            data.extend([f"file 'edit-{frames[-1][1]}'","option framerate 30"])
            (folder/"edit.ffconcat").write_text("\n".join(data)+"\n",encoding="utf-8")
            ffmpeg("-f","concat","-safe","0","-i",folder/"edit.ffconcat","-vf",
               "fps=30,scale=1920:1080:flags=lanczos,setsar=1,format=yuv420p","-frames:v",duration*30,
               "-c:v","libx264","-threads","4","-preset","veryfast","-crf","17","-an",output)
        clips.append(output)
        if not reuse:
            wav=work/"audio"/(key+".wav")
            with wave.open(str(wav)) as f:
                length=f.getnframes()/f.getframerate()
            pace=max(.92,length/(duration-1))
            ffmpeg("-i",wav,"-af",f"atempo={pace:.5f},adelay=350,apad,atrim=duration={duration}",
               "-ar","48000","-ac","1",sound)
        sounds.append(sound)
        if index==0 or cues[index-1][0]!=chapter:
            end=time+sum(c[3] for c in cues if c[0]==chapter)
            chapters += ["[CHAPTER]","TIMEBASE=1/1000",f"START={time*1000}",f"END={end*1000}",f"title={heading}"]
        time+=duration
        print("Edited",key,flush=True)
    manifest(work/"video.ffconcat",clips)
    manifest(work/"audio.ffconcat",sounds)
    (work/"chapters.txt").write_text("\n".join(chapters)+"\n",encoding="utf-8")
    output=ROOT/("NeuroRoute_SNH_Final_Demo_2026.mp4" if final else "NeuroRoute_SNH_Demo_2026.mp4")
    ffmpeg("-f","concat","-safe","0","-i",work/"video.ffconcat","-f","concat","-safe","0","-i",work/"audio.ffconcat",
           "-f","ffmetadata","-i",work/"chapters.txt","-map","0:v","-map","1:a","-map_chapters","2","-c:v","copy",
           "-af","loudnorm=I=-16:TP=-1.5:LRA=9","-ar","48000","-c:a","aac","-b:a","128k","-movflags","+faststart",output)
    report=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-show_chapters","-of","json",str(output)]))
    video=next(s for s in report["streams"] if s["codec_type"]=="video")
    audio=next(s for s in report["streams"] if s["codec_type"]=="audio")
    assert float(report["format"]["duration"])<300 and abs(float(report["format"]["duration"])-time)<.15
    assert (video["width"],video["height"],video["r_frame_rate"],int(video["nb_frames"]))==(1920,1080,"30/1",time*30)
    assert audio["codec_name"]=="aac" and len(report["chapters"])==len({c[0] for c in cues})
    report["format"]["filename"]=output.name
    (EVIDENCE/("final/video-verification.json" if final else "video-verification.json")).write_text(json.dumps(report,indent=2),encoding="utf-8")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("work",type=Path)
    parser.add_argument("--final",action="store_true")
    parser.add_argument("--refresh",nargs="+")
    args=parser.parse_args()
    main(args.work,args.final,args.refresh)
