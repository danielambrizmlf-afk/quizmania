#!/usr/bin/env python3
"""Trivia larga "¿Cuánto conoces tu cuerpo?" (diseño propio: ilustración a pantalla completa por pregunta)."""
import json, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parents[1]))
from animar import tono, pop, ding, whoosh, leer, clamp, out_back, SR

W, H, FPS, VEL, CUENTA = 1080, 1920, 30, 1.1, 3.0
def anton(t): return ImageFont.truetype(str(D/"Anton-Regular.ttf"), t)
def pop_(t): return ImageFont.truetype(str(D/"Poppins-Bold.ttf"), t)

# pregunta, opciones, correcta, nivel, dato, color
Q = [("¿Cuál es el órgano más grande?", ["El hígado","La piel","Los pulmones"], 1, "FÁCIL", "Cubre casi 2 m²", (255,170,50)),
     ("¿Cuántas cavidades tiene el corazón?", ["Dos","Tres","Cuatro"], 2, "FÁCIL", "2 aurículas y 2 ventrículos", (255,75,95)),
     ("¿Dónde está el hueso más pequeño?", ["En el oído","En la nariz","En el meñique"], 0, "MEDIA", "El estribo: unos 3 mm", (40,220,190)),
     ("¿Qué células transportan el oxígeno?", ["Glóbulos blancos","Plaquetas","Glóbulos rojos"], 2, "MEDIA", "Gracias a la hemoglobina", (80,200,255)),
     ("¿Qué hueso no se articula con ningún otro?", ["La rótula","El hioides","La clavícula"], 1, "DIFÍCIL", "El hioides está en tu cuello", (180,120,255))]

def capa(): return Image.new("RGBA", (W, H))

def partir(s, f, ancho):
    r = [""]
    for p in s.split():
        x = (r[-1]+" "+p).strip()
        if f.getlength(x) > ancho and r[-1]: r.append(p)
        else: r[-1] = x
    return r

def bloque(s, tam, ancho, color, cy, maxl=2):
    f = anton(tam)
    while len(partir(s, f, ancho)) > maxl: tam -= 4; f = anton(tam)
    ls = partir(s, f, ancho); im = capa(); d = ImageDraw.Draw(im); alto = int(tam*1.28)
    for i, l in enumerate(ls):
        d.text((W/2, cy+(i-(len(ls)-1)/2)*alto), l, font=f, fill=color, anchor="mm", stroke_width=7, stroke_fill=(5,8,20))
    return im

def opcion(i, texto, c, modo):
    im = Image.new("RGBA", (800, 116)); d = ImageDraw.Draw(im)
    fondo, borde, tinta = {"normal": ((10,16,34,215), (255,255,255,90), "white"),
                           "luz": ((255,255,255,245), c+(255,), (8,12,30)),
                           "ok": ((35,200,95,255), (255,255,255,255), "white")}[modo]
    d.rounded_rectangle((3,3,796,112), 55, fill=fondo, outline=borde, width=5)
    d.ellipse((16,16,100,100), fill=c+(255,))
    d.text((58,58), "ABC"[i], font=anton(50), fill=(8,12,30), anchor="mm")
    t = 50
    while pop_(t).getlength(texto) > 640: t -= 2
    d.text((128,58), texto, font=pop_(t), fill=tinta, anchor="lm")
    return im

def pildora(s, c, tam=42):
    f = pop_(tam); w = int(f.getlength(s))+60
    im = Image.new("RGBA", (w, int(tam*1.9))); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0,0,w-1,im.height-1), im.height//2, fill=c+(255,))
    d.text((w/2, im.height/2), s, font=f, fill=(8,12,30), anchor="mm")
    return im

def poner(lz, p, cx, cy, esc=1.0, alfa=1.0):
    if esc <= 0.02 or alfa <= 0.02: return
    if abs(esc-1) > 0.004: p = p.resize((int(p.width*esc), int(p.height*esc)), Image.BILINEAR)
    if alfa < 1: p = p.copy(); p.putalpha(p.getchannel("A").point(lambda v: int(v*alfa)))
    lz.paste(p, (int(cx-p.width/2), int(cy-p.height/2)), p)

def main(salida):
    V = json.load(open(D/"voces.json"))
    audios, palabras, durs = [], [], []
    for v in V:
        raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(D/Path(v["f"]).name),"-af",f"atempo={VEL}","-f","f32le","-ac","1","-ar",str(SR),"-"])
        a = np.frombuffer(raw, np.float32).astype(float); audios.append(a); durs.append(len(a)/SR)
        palabras.append(v["words"])
    degradado = Image.new("L", (1, H))
    for y in range(H): degradado.putpixel((0, y), int(225*clamp((y-780)/330)) + int(120*clamp((430-y)/430)))
    degradado = degradado.resize((W, H))
    escenas, t0 = [], 0.0
    for n, (preg, ops, ok, nivel, dato, c) in enumerate(Q):
        w = palabras[n]
        marcas = [x["start"]/VEL for x in w if x["text"].startswith("Opción")]
        assert len(marcas) == 3
        ini_preg = next(x["start"] for x in w if x["text"].startswith("Uno"))/VEL if n == 0 else 0.0
        C = durs[n] + 0.1; R = C + CUENTA; fin = R + 0.15 + durs[n+5] + 0.25
        img = Image.open(D/f"img{n+1}.png").convert("RGB").resize((1188, 2128), Image.LANCZOS)
        escenas.append(dict(t0=t0, dur=fin, ini=ini_preg, m=[t0+0+x for x in marcas]+[t0+durs[n]], C=t0+C, R=t0+R, img=img,
            preg=bloque(preg, 88, 830, "white", 1045), nivel=pildora(f"{n+1} DE 5  ·  {nivel}", c),
            ops=[{k: opcion(i, o, c, k) for k in ("normal","luz","ok")} for i, o in enumerate(ops)], ok=ok,
            dato=pildora(dato, (255,255,255), 40), c=c))
        t0 += fin
    total = t0 + 0.4
    gancho = [bloque("¿CUÁNTO CONOCES", 130, 840, "white", 900, 1), bloque("TU CUERPO?", 176, 840, Q[0][5], 1080, 1),
              pildora("LA 5.ª CASI NADIE LA SABE", (255,255,255), 44)]
    cta = [bloque("¿CUÁNTAS ACERTASTE?", 92, 840, "white", 980, 1), bloque("COMENTA TU PUNTAJE", 92, 840, Q[4][5], 1110, 1),
           pildora("SÍGUEME PARA MÁS", (255,222,30), 50)]
    negro = Image.new("RGB", (W, H), (4,8,22))

    def cuadro(t):
        n = max(i for i, e in enumerate(escenas) if e["t0"] <= t); e = escenas[n]; v = t - e["t0"]
        z = 1 + 0.07*clamp(v/e["dur"])                       # acercamiento lento
        cw, ch = 1080/z, 1920/z; cx, cy = 594, 1060
        lz = e["img"].transform((W, H), Image.EXTENT, (cx-cw/2, cy-ch/2, cx+cw/2, cy+ch/2), Image.BILINEAR)
        lz.paste(negro, (0, 0), degradado)
        d = ImageDraw.Draw(lz)
        for i in range(5):
            x = 150 + i*158
            d.rounded_rectangle((x, 222, x+146, 240), 9, fill=e["c"] if i <= n else (70,75,95))
        poner(lz, e["nivel"], W/2, 312, out_back(v/0.35) if n else 1)
        if v < e["ini"]:                                     # gancho de entrada
            lz.paste(gancho[0], (0,0), gancho[0]); lz.paste(gancho[1], (0,0), gancho[1])
            poner(lz, gancho[2], W/2, 1270, 1+0.03*np.sin(t*7))
            return lz
        u = v - e["ini"]
        fin_cta = n == 4 and t >= e["R"] + 2.3
        if fin_cta:
            lz.paste(cta[0], (0,0), cta[0]); lz.paste(cta[1], (0,0), cta[1])
            poner(lz, cta[2], W/2, 1300, out_back((t-e["R"]-2.3)/0.4)*(1+0.03*np.sin(t*7)))
            return lz
        lz.paste(e["preg"], (0, int(40*(1-clamp(u/0.2)))), e["preg"])
        for i in range(3):
            habla = e["m"][i] <= t < e["m"][i+1]
            modo = "luz" if habla else "normal"; esc, alfa = (1.035 if habla else 1.0), 1.0
            if t >= e["R"]:
                if i == e["ok"]: modo, esc = "ok", 1.03 + 0.05*np.exp(-(t-e["R"])*5)
                else: modo, alfa = "normal", 1 - 0.65*clamp((t-e["R"])/0.25)
            poner(lz, e["ops"][i][modo], W/2, 1225 + i*136, esc*out_back((u-i*0.07)/0.3), alfa)
        if e["C"] <= t < e["R"]:
            k = t - e["C"]; num = int(CUENTA) - int(k)
            d = ImageDraw.Draw(lz)
            d.rounded_rectangle((250, 1628, 830, 1660), 16, fill=(60,65,85))
            d.rounded_rectangle((250, 1628, 250+max(34, 580*(1-k/CUENTA)), 1660), 16, fill=e["c"])
            d.text((185, 1642), str(num), font=anton(int(78+26*np.exp(-(k%1)*8))), fill="white", anchor="mm", stroke_width=4, stroke_fill=e["c"])
        if t >= e["R"]:
            poner(lz, e["dato"], W/2, 1645, out_back((t-e["R"]-0.15)/0.3))
        f = t - e["R"]
        if 0 <= f < 0.2: lz = Image.blend(lz, Image.new("RGB", lz.size, "white"), 0.4*(1-f/0.2))
        return lz

    mezcla = np.zeros(int(SR*total)+SR)
    def mete(x, t, vol=1.0):
        i = int(SR*max(0, t)); x = x[:len(mezcla)-i]; mezcla[i:i+len(x)] += x*vol
    for n, e in enumerate(escenas):
        mete(audios[n], e["t0"]); mete(audios[n+5], e["R"]+0.15)
        if n: mete(whoosh(0.4, 0.35), e["t0"]-0.15)
        for m in e["m"][:3]: mete(pop(), m-0.02, 0.5)
        for k in range(int(CUENTA)): mete(tono(1000+k*250, 1000+k*250, 0.18, 28, 0.4), e["C"]+k)
        mete(ding(), e["R"])
    mus = leer(D.parents[1]/"audio/musica.mp3")
    mezcla += np.tile(mus, len(mezcla)//len(mus)+1)[:len(mezcla)]*0.13
    mezcla = np.clip(mezcla, -1, 1)
    with tempfile.TemporaryDirectory() as tmp:
        wav = f"{tmp}/a.wav"
        with wave.open(wav, "w") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mezcla*32000).astype("<i2").tobytes())
        ff = subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",wav,
            "-c:v","libx264","-preset","veryfast","-crf","25","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart","-t",f"{total:.2f}",str(salida)], stdin=subprocess.PIPE)
        for k in range(int(total*FPS)): ff.stdin.write(cuadro(k/FPS).tobytes())
        ff.stdin.close()
        if ff.wait(): sys.exit("ffmpeg falló")
    print("total", round(total, 2), "cuadros clave:", [round(x,1) for e in escenas for x in (e["t0"]+e["ini"]+1, e["C"]+0.5, e["R"]+1)])
    marcas = [0.2]+[x for e in escenas for x in (e["C"]+0.5, e["R"]+1.2)]+[total-0.5]
    print(" ".join(f"{x:.1f}" for x in marcas))

main(D.parents[1]/"videos/trivia_0101.mp4")
