#!/usr/bin/env python3
"""Trivia larga "Examen sorpresa" (diseño propio: pizarrón y gis)."""
import json, random, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D = Path(__file__).resolve().parent; RAIZ = D.parents[1]
sys.path.insert(0, str(RAIZ))
from animar import tono, pop, ding, whoosh, leer, clamp, out_back, SR
W, H, FPS, VEL, CUENTA = 1080, 1920, 30, 1.08, 3.0
GIS, AMAR, ROSA, AZUL, VERDE = (240,242,235), (255,222,90), (255,150,165), (150,215,255), (140,240,160)
def mano(t): return ImageFont.truetype(str(RAIZ/"plantilla/PatrickHand-Regular.ttf"), t)
Q = [("¿Cuál es la capital de Japón?", ["Kioto","Tokio","Osaka"], 1, AMAR),
     ("¿Cuál es el desierto cálido más grande?", ["Gobi","Atacama","Sahara"], 2, ROSA),
     ("¿En qué país está la Torre de Pisa?", ["Italia","España","Francia"], 0, AZUL),
     ("¿Cuál es el país más pequeño del mundo?", ["Mónaco","Ciudad del Vaticano","San Marino"], 1, AMAR),
     ("¿Cuál es el lago más profundo del mundo?", ["Superior","Baikal","Titicaca"], 1, ROSA)]

def pizarron():
    rnd = np.random.default_rng(4)
    base = np.zeros((H, W, 3)) + (30, 72, 58)
    nube = Image.fromarray((rnd.random((48, 27))*255).astype(np.uint8)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(40))
    base += ((np.asarray(nube, float)-128)*0.13)[..., None] + rnd.normal(0, 4, (H, W))[..., None]
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle((0, 1790, W, 1920), fill=(120,78,42)); d.rectangle((0, 1790, W, 1808), fill=(160,108,60))
    for x, c in ((160, GIS), (300, AMAR), (760, ROSA)):
        d.rounded_rectangle((x, 1766, x+110, 1792), 12, fill=c)
    return im

def partir(s, f, ancho):
    r = [""]
    for p in s.split():
        x = (r[-1]+" "+p).strip()
        if f.getlength(x) > ancho and r[-1]: r.append(p)
        else: r[-1] = x
    return r

def gis(s, tam, color, ancho=830, maxl=3):
    """Texto escrito con gis; devuelve imagen recortada con textura."""
    while len(partir(s, mano(tam), ancho)) > maxl: tam -= 4
    f = mano(tam); ls = partir(s, f, ancho); alto = int(tam*1.15)
    im = Image.new("RGBA", (ancho+40, alto*len(ls)+30)); d = ImageDraw.Draw(im)
    for i, l in enumerate(ls):
        d.text((im.width/2, 15+alto*i+alto/2), l, font=f, fill=color+(255,), anchor="mm", stroke_width=1, stroke_fill=color+(255,))
    grano = np.random.default_rng(len(s)).random((im.height, im.width))
    a = np.asarray(im.getchannel("A"), float)*np.where(grano < 0.16, 0.45, 1.0)
    im.putalpha(Image.fromarray(a.astype(np.uint8)))
    return im

def pegar(lz, p, cx, cy, revela=1.0, alfa=1.0, esc=1.0):
    if revela <= 0.01 or alfa <= 0.02 or esc <= 0.02: return
    if abs(esc-1) > 0.004: p = p.resize((int(p.width*esc), int(p.height*esc)), Image.BILINEAR)
    x, y = int(cx-p.width/2), int(cy-p.height/2)
    if alfa < 1: p = p.copy(); p.putalpha(p.getchannel("A").point(lambda v: int(v*alfa)))
    if revela < 1: p = p.crop((0, 0, max(1, int(p.width*revela)), p.height))
    lz.paste(p, (x, y), p)

def trazo(d, puntos, color, ancho, avance, semilla):
    rnd = random.Random(semilla); n = max(2, int(len(puntos)*clamp(avance)))
    if avance <= 0: return
    pts = [(x+rnd.uniform(-3,3), y+rnd.uniform(-3,3)) for x, y in puntos[:n]]
    d.line(pts, fill=color, width=ancho, joint="curve")

def elipse(cx, cy, rx, ry):
    return [(cx+rx*np.cos(a)*(1+0.02*a/7), cy+ry*np.sin(a)) for a in np.linspace(-2.6, 4.1, 70)]

def main(salida):
    V = json.load(open(D/"voces.json")); audios = []
    for v in V:
        raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(D/v["f"]),"-af",f"atempo={VEL}","-f","f32le","-ac","1","-ar",str(SR),"-"])
        audios.append(np.frombuffer(raw, np.float32).astype(float))
    fondo = pizarron(); escenas, t0 = [], 0.0
    for n, (preg, ops, ok, color) in enumerate(Q):
        w = V[n]["words"]
        m = [x["start"]/VEL for x in w if x["text"].startswith("Opción")]; assert len(m) == 3
        ini = next(x["start"] for x in w if x["text"].startswith("Uno"))/VEL if n == 0 else 0.0
        dq, dr = len(audios[n])/SR, len(audios[n+5])/SR
        C = dq+0.1; R = C+CUENTA; fin = R+0.1+dr+(0.5 if n < 4 else 0.6)
        escenas.append(dict(t0=t0, ini=ini, m=[t0+x for x in m]+[t0+dq], C=t0+C, R=t0+R, dur=fin, ok=ok, color=color,
            preg=gis(preg, 112, GIS), ops=[gis(f"{'ABC'[i]})  {o}", 88, GIS, maxl=1) for i, o in enumerate(ops)],
            okimg=gis(f"{'ABC'[ok]})  {ops[ok]}", 88, VERDE, maxl=1)))
        t0 += fin
    total = t0+0.3
    titulo = [gis("EXAMEN", 250, GIS, maxl=1), gis("SORPRESA", 210, AMAR, maxl=1), gis("de geografía · 5 preguntas", 76, AZUL, maxl=1)]
    final = [gis("¿Cuánto sacaste?", 120, GIS), gis("__ / 5", 230, AMAR, maxl=1), gis("Comenta tu calificación", 84, AZUL),
             gis("Sigue a QuizManía", 96, ROSA)]
    cab = [gis(f"Pregunta {n+1} de 5", 70, Q[n][3], maxl=1) for n in range(5)]
    nombre = gis("Examen sorpresa · QuizManía", 52, (200,215,205), maxl=1)

    def cuadro(t):
        n = max(i for i, e in enumerate(escenas) if e["t0"] <= t); e = escenas[n]; v = t-e["t0"]
        lz = fondo.copy(); d = ImageDraw.Draw(lz)
        if v < e["ini"]:
            pegar(lz, titulo[0], W/2, 700); pegar(lz, titulo[1], W/2, 930)
            trazo(d, [(x, 1060+10*np.sin(x/90)) for x in range(220, 870, 12)], AMAR, 10, v/0.6, 3)
            pegar(lz, titulo[2], W/2, 1160, clamp(v/0.9))
            return lz
        u = v-e["ini"]
        if n == 4 and t >= e["R"]+2.0:
            k = t-e["R"]-2.0
            for i, (img, y) in enumerate(zip(final, (620, 880, 1120, 1380))):
                pegar(lz, img, W/2, y, clamp((k-i*0.25)/0.4))
            return lz
        pegar(lz, nombre, W/2, 245)
        pegar(lz, cab[n], W/2, 355, clamp(u/0.25))
        # marcador de avance: cinco palomitas
        for i in range(5):
            x = 340+i*100
            d.rectangle((x-28, 420, x+28, 476), outline=GIS, width=5)
            if i < n or (i == n and t >= e["R"]): trazo(d, [(x-20,448),(x-6,464),(x+30,412)], VERDE, 10, 1, i)
        pegar(lz, e["preg"], W/2, 700, clamp(u/0.5))
        for i in range(3):
            y = 1030+i*175
            habla = e["m"][i] <= t < e["m"][i+1]
            img, alfa, esc = e["ops"][i], 1.0, (1.08 if habla else 1.0)
            if t >= e["R"]:
                if i == e["ok"]: img, esc = e["okimg"], 1.08
                else: alfa = 1-0.6*clamp((t-e["R"])/0.25)
            pegar(lz, img, W/2, y, clamp((u-0.25-i*0.12)/0.3), alfa, esc)
            if habla and t < e["C"]:
                trazo(d, [(x, y+58+4*np.sin(x/50)) for x in range(300, 790, 14)], e["color"], 9, (t-e["m"][i])/0.35, i)
        if e["C"] <= t < e["R"]:
            k = t-e["C"]; num = int(CUENTA)-int(k)
            trazo(d, elipse(540, 1630, 105, 100), e["color"], 11, 1-k/CUENTA, 9)
            d.text((540,1630), str(num), font=mano(int(130+40*np.exp(-(k%1)*8))), fill=e["color"], anchor="mm", stroke_width=2, stroke_fill=e["color"])
        if t >= e["R"]:
            y = 1030+e["ok"]*175; ancho = max(250, e["okimg"].getbbox() and (e["okimg"].getbbox()[2]-e["okimg"].getbbox()[0])*1.08/2+55)
            trazo(d, elipse(540, y, min(ancho, 420), 80), VERDE, 11, (t-e["R"])/0.35, 20+n)
        if u < 0.18 and n:                                  # borrador
            x = int(W*u/0.18)
            d.rounded_rectangle((x-90, 560, x+90, 1500), 30, fill=(190,170,140))
        return lz

    mezcla = np.zeros(int(SR*total)+SR)
    def mete(x, t, vol=1.0):
        i = int(SR*max(0,t)); x = x[:len(mezcla)-i]; mezcla[i:i+len(x)] += x*vol
    for n, e in enumerate(escenas):
        mete(audios[n], e["t0"]); mete(audios[n+5], e["R"]+0.1)
        if n: mete(whoosh(0.4, 0.35), e["t0"]-0.15)
        for m in e["m"][:3]: mete(pop(), m-0.02, 0.45)
        for k in range(int(CUENTA)): mete(tono(1000+k*250, 1000+k*250, 0.18, 28, 0.4), e["C"]+k)
        mete(ding(), e["R"])
    mus = leer(RAIZ/"audio/musica.mp3")
    mezcla += np.tile(mus, len(mezcla)//len(mus)+1)[:len(mezcla)]*0.12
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
    print("total", round(total,2), "revisar:", " ".join(f"{x:.1f}" for x in [0.5]+[y for e in escenas for y in (e["C"]+0.5, e["R"]+1.0)]+[total-0.4]))

if __name__ == "__main__": main(sys.argv[1])
