#!/usr/bin/env python3
"""Marca QuizManía en cualquier video 1080x1920: logo fijo arriba y nombre tenue que cambia de lugar.
Uso: python3 marca/marca.py entrada.mp4 salida.mp4 [y1,y2,y3,y4]
(alturas del nombre tenue; elígelas donde no tape texto)"""
import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
D = Path(__file__).resolve().parent

def piezas(tmp):
    lg = Image.open(D/"logo.png").convert("RGBA")
    m = Image.new("L", lg.size, 0)
    ImageDraw.Draw(m).ellipse((8, 8, lg.width-8, lg.height-8), fill=255)
    lg.putalpha(m); lg = lg.resize((170, 170), Image.LANCZOS); lg.save(tmp/"l.png")
    f = ImageFont.truetype(str(D.parent/"plantilla/fuente.ttf"), 58); f.set_variation_by_name("Black Italic")
    im = Image.new("RGBA", (int(f.getlength("QuizManía"))+30, 90)); d = ImageDraw.Draw(im)
    x = 15
    for s, c in (("Quiz", (255,255,255)), ("Manía", (255,205,30))):
        d.text((x, 45), s, font=f, fill=c+(105,), anchor="lm", stroke_width=3, stroke_fill=(0,0,0,70)); x += f.getlength(s)
    im.save(tmp/"n.png")

def marcar(entrada, salida, ys=(620, 860, 1680, 560)):
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t); piezas(tmp)
        paso = "mod(floor(t/6)\\,4)"
        x = f"if(eq({paso}\\,0)\\,140\\,if(eq({paso}\\,1)\\,940-w\\,if(eq({paso}\\,2)\\,140\\,940-w)))"
        y = f"if(eq({paso}\\,0)\\,{ys[0]}\\,if(eq({paso}\\,1)\\,{ys[1]}\\,if(eq({paso}\\,2)\\,{ys[2]}\\,{ys[3]})))"
        fc = f"[0:v][1:v]overlay=(W-w)/2:38[a];[a][2:v]overlay=x='{x}':y='{y}':eval=frame[v]"
        subprocess.run(["ffmpeg","-y","-v","error","-i",str(entrada),"-i",str(tmp/"l.png"),"-i",str(tmp/"n.png"),
            "-filter_complex",fc,"-map","[v]","-map","0:a","-c:v","libx264","-preset","veryfast","-crf","23","-pix_fmt","yuv420p",
            "-c:a","copy","-movflags","+faststart",str(salida)], check=True)

if __name__ == "__main__": marcar(sys.argv[1], sys.argv[2], *([[int(v) for v in sys.argv[3].split(",")]] if len(sys.argv) > 3 else []))
