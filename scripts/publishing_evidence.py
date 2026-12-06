"""Create and probe actual stills, frames, contact sheet and MP4."""
import json
import sys
import time
from pathlib import Path
from aethernumerics import solve
from aethernumerics.gallery import template
from aethernumerics.render import render,animate,video
from PIL import Image,ImageOps,ImageDraw

out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
r=solve(template("R01"));r.export(out/"root-result")
render(r,{"width":1920,"height":1080},out/"root.png")
render(r,{"width":1080,"height":1920},out/"root-portrait.png")
render(r,{},out/"root.svg")
start=time.perf_counter()
frames=animate(r,out/"frames",frames=450,fps=30,width=1920,height=1080)
render_seconds=time.perf_counter()-start
start=time.perf_counter()
info=video(frames,out/"root.mp4")
assert info["frames"]==450 and info["duration"]==15 and info["width"]==1920 and info["height"]==1080
info.update(render_seconds=render_seconds,encode_seconds=time.perf_counter()-start)
sheet=Image.new("RGB",(960,210),"white");draw=ImageDraw.Draw(sheet)
for j,i in enumerate((0,225,449)):
    with Image.open(frames/f"frame-{i:06}.png") as im:
        im.verify()
    with Image.open(frames/f"frame-{i:06}.png") as im:
        sheet.paste(ImageOps.contain(im.convert("RGB"),(320,180)),(j*320,0))
    draw.text((j*320+10,185),f"Frame {i} / recorded bracket",fill="black")
sheet.save(out/"contact-sheet.png")
(out/"video-probe.json").write_text(json.dumps(info,indent=2),encoding="utf-8")
print(info)
