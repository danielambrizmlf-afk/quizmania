#!/usr/bin/env python3
"""Video animado: python3 animar.py  (usa animar.video(q, voces, marcas, salida))"""
import math, random, subprocess, sys, tempfile, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
import generar as g

FPS, SR, S = 30, 44100, 0.75
CW, CH, OY = 1080, 1920, 0
EXTRA = 400                      # alto extra (a 1440) para llenar 9:16
QY = int(775*S)
FIL = [int(y*S) for y in (1190, 1415, 1640)]
CY = int((1786+EXTRA)*S)

def clamp(x): return max(0.0, min(1.0, x))
def out_back(x):
    x = clamp(x); c = 1.9
    return 1 + (c+1)*(x-1)**3 + c*(x-1)**2
def out3(x): return 1-(1-clamp(x))**3
def chico(im): return im.resize((int(im.width*S), int(im.height*S)), Image.LANCZOS)

# ---------- sonidos ----------
def tono(f0, f1, dur, caida, vol):
    t = np.arange(int(SR*dur))/SR
    fase = 2*np.pi*np.cumsum(np.linspace(f0, f1, len(t)))/SR
    return vol*np.sin(fase)*np.exp(-t*caida)*np.minimum(1, t*400)
def whoosh(dur=0.5, vol=0.5):
    n = int(SR*dur); r = np.random.default_rng(3).standard_normal(n)
    y, a = np.zeros(n), 0.0
    for i in range(n):
        k = 0.02+0.35*math.sin(math.pi*i/n)**2
        a += k*(r[i]-a); y[i] = a
    return vol*y*np.sin(np.pi*np.arange(n)/n)**2*1.6
def boom(): return tono(140, 40, 0.7, 6, 0.8)
def pop(): return tono(350, 900, 0.14, 22, 0.5)
def tic(n): return tono(1000 if n > 2 else 1500, 1000 if n > 2 else 1500, 0.18, 28, 0.45)
def ding():
    y = np.zeros(int(SR*1.6))
    for i, f in enumerate([784, 988, 1175, 1568]):
        x = tono(f, f, 1.6-i*0.09, 3.5, 0.22); ini = int(SR*i*0.09)
        y[ini:ini+len(x)] += x
    return y
def leer(p, desde=0):
    b = subprocess.check_output(["ffmpeg","-v","error","-ss",str(desde),"-i",str(p),"-f","f32le","-ac","1","-ar",str(SR),"-"])
    return np.frombuffer(b, np.float32).astype(float)

# ---------- piezas ----------
def recorte(img, caja, forma):
    m = Image.new("L", img.size, 0); d = ImageDraw.Draw(m)
    if forma == "hex":
        d.polygon([(30,685),(150,478),(1290,478),(1410,685),(1290,895),(150,895)], fill=255)
    else:
        d.rounded_rectangle((caja[0]+6, caja[1]+6, caja[2]-6, caja[3]-6), 88, fill=255)
    pieza = img.convert("RGBA"); pieza.putalpha(m.filter(ImageFilter.GaussianBlur(5)))
    return chico(pieza.crop(caja))

def rampa(W, h, ini, fin, sube):
    """Máscara de altura h que se desvanece entre las filas ini y fin."""
    col = Image.new("L", (1, h))
    for y in range(h):
        t = clamp((y-ini)/(fin-ini))
        col.putpixel((0, y), int(255*(t if sube else 1-t)))
    return col.resize((W, h))

def fondo_limpio(base):
    W, H = base.size; alto = H+EXTRA
    col = Image.new("RGB", (1, alto))
    for y in range(alto):
        t = clamp((y-462)/(1470+EXTRA))
        col.putpixel((0, y), (int(14+6*t), 14, int(82+20*t)))
    out = col.resize((W, alto))
    arriba = base.crop((0, 0, W, 466))
    out.paste(arriba, (0, 0), rampa(W, 466, 432, 465, False))
    abajo = base.crop((0, 1530, W, H))
    out.paste(abajo, (0, 1530+EXTRA), rampa(W, H-1530, 0, 130, True))
    return out

def estrella(r, color):
    im = Image.new("RGBA", (r*6, r*6)); d = ImageDraw.Draw(im); c = r*3
    pts = [(c+(r if i%2 == 0 else r*0.35)*math.cos(i*math.pi/4), c+(r if i%2 == 0 else r*0.35)*math.sin(i*math.pi/4)) for i in range(8)]
    d.polygon(pts, fill=color+(255,))
    halo = im.filter(ImageFilter.GaussianBlur(r*0.8)); halo.alpha_composite(im)
    return halo

def poner(lienzo, pieza, cx, cy, esc=1.0, alfa=1.0, ang=0):
    if esc <= 0.02 or alfa <= 0.02: return
    p = pieza
    if abs(esc-1) > 0.005: p = p.resize((max(1, int(p.width*esc)), max(1, int(p.height*esc))), Image.BILINEAR)
    if ang: p = p.rotate(ang, expand=True, resample=Image.BILINEAR)
    if alfa < 1: p = p.copy(); p.putalpha(p.getchannel("A").point(lambda v: int(v*alfa)))
    lienzo.paste(p, (int(cx-p.width/2), int(cy-p.height/2)), p)

def letrero(s, tam, color, borde=(10,8,60)):
    f = g.fuente(tam, "Black Italic")
    while f.getlength(s) > 940: tam -= 4; f = g.fuente(tam, "Black Italic")
    im = Image.new("RGBA", (int(f.getlength(s))+90, int(tam*1.6)))
    d = ImageDraw.Draw(im)
    d.text((im.width/2, im.height/2), s, font=f, fill=color+(255,), anchor="mm", stroke_width=max(5, tam//13), stroke_fill=borde+(255,))
    return im

def video(q, voces, marcas, salida, recorte_pregunta=0.0, semilla=7, gancho=("¡ALTO!", "¿PUEDES ACERTAR", "EN 5 SEGUNDOS?")):
    rnd = random.Random(semilla)
    base, resp = g.pantalla(q)
    ops = [q["a"], q["b"], q["c"]]; ok = "ABC".index(q["correcta"])
    normales, luz = [], []
    for i, op in enumerate(ops):
        tam = 90
        while g.fuente(tam).getlength(op) > 830: tam -= 2
        caja = (80, g.FILAS[i]-100, 1360, g.FILAS[i]+100)
        normales.append(recorte(base, caja, "bar"))
        luz.append(recorte(g.iluminar(base, i, op, g.fuente(tam)), caja, "bar"))
    verde = recorte(resp, (80, g.FILAS[ok]-100, 1360, g.FILAS[ok]+100), "bar")
    pregunta = recorte(base, (0, 455, 1440, 915), "hex")
    limpio = fondo_limpio(base)
    marco = chico(limpio).convert("RGB")
    oscuro = ImageEnhance.Brightness(marco.filter(ImageFilter.GaussianBlur(14))).enhance(0.35)

    # rayos giratorios
    rayos = Image.new("L", (1600, 1600), 0); d = ImageDraw.Draw(rayos)
    for k in range(14):
        a = k*360/14
        d.pieslice((0, 0, 1600, 1600), a, a+10, fill=34)
    rayos = rayos.filter(ImageFilter.GaussianBlur(6))
    colores = [(255,210,40), (70,220,255), (255,70,190), (255,255,255)]
    chispas = [estrella(r, c) for r in (6, 9, 13) for c in colores]
    parts = [(rnd.choice(chispas), rnd.uniform(0, CW), rnd.uniform(0, CH), rnd.uniform(25, 90), rnd.uniform(0, 6.3)) for _ in range(34)]
    confeti = [(rnd.choice(chispas), rnd.uniform(-math.pi, 0), rnd.uniform(500, 1500), rnd.uniform(-200, 200)) for _ in range(90)]

    voz_h, voz_p, voz_r = leer(voces[0]), leer(voces[1], recorte_pregunta), leer(voces[2])
    H = len(voz_h)/SR + 0.25
    m = [H + x - recorte_pregunta for x in marcas]
    C = H + len(voz_p)/SR + 0.3            # inicio de la cuenta
    R = C + 5                               # respuesta
    total = R + len(voz_r)/SR + 1.0

    h1 = letrero(gancho[0], 230, (255,222,20), (190,20,60))
    h2 = letrero(gancho[1], 100, (255,255,255))
    h3 = letrero(gancho[2], 112, (255,222,20))
    h4 = letrero(q["categoria"].upper(), 62, (90,225,255))
    cta = letrero("¡SÍGUEME PARA MÁS!", 78, (255,222,20), (190,20,90))

    def cuadro(t):
        lz = (marco if t >= H else oscuro).copy()
        rot = rayos.rotate(t*12, resample=Image.BILINEAR)
        if t < H:
            lz.paste((120, 80, 255), (CW//2-800, 950-800), rot.point(lambda v: v*2))
        else:
            zona = Image.new("L", (CW, CH), 0); zona.paste(rot, (CW//2-800, 900-800))
            corte = Image.new("L", (CW, CH), 0); ImageDraw.Draw(corte).rectangle((0, 360, CW, 1500), fill=255)
            corte = corte.filter(ImageFilter.GaussianBlur(25))
            lz.paste((110, 90, 255), (0, 0), Image.composite(zona, Image.new("L", (CW, CH), 0), corte))
        for sp, x, y, v, fase in parts:
            yy = (y - v*t) % CH
            poner(lz, sp, x + 25*math.sin(t*1.3+fase), yy, 1.0, 0.35+0.45*abs(math.sin(t*2+fase)))

        if t < H:                                          # gancho
            golpe = 1 + 2.2*(1-out3(t/0.25))
            tiembla = math.sin(t*70)*14*(1-clamp((t-0.25)/0.35)) if t > 0.2 else 0
            sal = 1 - clamp((t-(H-0.18))/0.18)
            poner(lz, h1, CW/2+tiembla, 850, golpe*(1+0.03*math.sin(t*9)), sal, -4)
            poner(lz, h2, CW/2, 1140, out_back((t-0.45)/0.3), sal)
            poner(lz, h3, CW/2, 1270, out_back((t-0.8)/0.3)*(1+0.04*math.sin(t*10)), sal)
            poner(lz, h4, CW/2, 1500, out_back((t-1.15)/0.3), sal)
        else:
            u = t - H
            e = out_back(u/0.45)
            poner(lz, pregunta, CW/2, QY + 4*math.sin(t*2), 1.02*e*(1+0.008*math.sin(t*3)))
            for i in range(3):
                ini = m[i] - 0.2
                if t < ini: continue
                p = out_back((t-ini)/0.4)
                x = CW/2 + (1-p)*(-1100 if i != 1 else 1100)
                habla = m[i] <= t < m[i+1]
                pieza = luz[i] if habla else normales[i]
                esc = 1 + (0.035*abs(math.sin((t-m[i])*5)) if habla else 0)
                alfa = 1.0
                if t >= R:
                    if i == ok:
                        pieza = verde; esc = 1 + 0.12*math.exp(-(t-R)*4)*abs(math.cos((t-R)*11)) + 0.025*math.sin((t-R)*6)
                    else:
                        alfa = 1 - 0.6*clamp((t-R)/0.3)
                poner(lz, pieza, x, OY+FIL[i], esc, alfa)

        if C <= t < R:                                     # cuenta atrás
            v = t - C; n = 5 - int(v); frac = v % 1
            rojo = n <= 2
            col = (255,60,70) if rojo else (255,196,30)
            disco = Image.new("RGBA", (300, 300)); d = ImageDraw.Draw(disco)
            d.ellipse((12, 12, 288, 288), fill=(12,18,70,245), outline=(60,60,120), width=20)
            d.arc((12, 12, 288, 288), -90, -90+360*(1-v/5), fill=col, width=20)
            d.text((150, 150), str(n), font=g.fuente(150), fill="white", anchor="mm", stroke_width=4, stroke_fill=col)
            poner(lz, disco, CW/2, CY, 1 + 0.28*math.exp(-frac*9))
            if rojo:
                borde = Image.new("L", (CW, CH), int(150*math.exp(-frac*5)))
                ImageDraw.Draw(borde).rounded_rectangle((45, 45, CW-45, CH-45), 80, fill=0)
                lz.paste((255, 30, 60), (0, 0), borde.filter(ImageFilter.GaussianBlur(30)))

        if t >= R:                                         # respuesta
            v = t - R
            if v < 1.8:
                for sp, ang, vel, ex in confeti:
                    x = CW/2 + math.cos(ang)*vel*v*0.9 + ex*v
                    y = OY+FIL[ok] + math.sin(ang)*vel*v + 900*v*v
                    poner(lz, sp, x, y, 1.3, 1-clamp((v-1.2)/0.6))
            poner(lz, cta, CW/2, CY, out_back((v-2.2)/0.4)*(1+0.04*math.sin(t*7)))

        # destellos de transición
        for momento, fuerza in ((H, 0.8), (R, 0.55)):
            v = t - momento
            if 0 <= v < 0.25: lz = Image.blend(lz, Image.new("RGB", lz.size, "white"), fuerza*(1-v/0.25))
        return lz

    # audio
    mezcla = np.zeros(int(SR*total)+SR)
    def mete(x, t, vol=1.0):
        i = int(SR*max(0, t)); x = x[:len(mezcla)-i]; mezcla[i:i+len(x)] += x*vol
    mete(boom(), 0); mete(pop(), 0.45); mete(pop(), 0.8); mete(pop(), 1.15)
    mete(voz_h, 0.05); mete(voz_p, H); mete(voz_r, R+0.35)
    mete(whoosh(), H-0.3); mete(boom(), H, 0.5)
    for i in range(3): mete(whoosh(0.3, 0.35), m[i]-0.3); mete(pop(), m[i]-0.02, 0.7)
    for k in range(5): mete(tic(5-k), C+k); mete(tono(90, 50, 0.2, 18, 0.6), C+k)
    mete(ding(), R); mete(boom(), R, 0.6); mete(pop(), R+2.2)
    musica = leer(g.AQUI/"audio/musica.mp3")
    musica = np.tile(musica, len(mezcla)//len(musica)+1)[:len(mezcla)]
    mezcla += musica*0.16
    mezcla = np.clip(mezcla, -1, 1)
    with tempfile.TemporaryDirectory() as tmp:
        wav = f"{tmp}/a.wav"
        with wave.open(wav, "w") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((mezcla*32000).astype("<i2").tobytes())
        ff = subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{CW}x{CH}","-r",str(FPS),"-i","-",
            "-i",wav,"-c:v","libx264","-preset","veryfast","-crf","27","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart","-t",f"{total:.2f}",str(salida)], stdin=subprocess.PIPE)
        for k in range(int(total*FPS)):
            ff.stdin.write(cuadro(k/FPS).tobytes())
        ff.stdin.close()
        if ff.wait(): sys.exit("ffmpeg falló")
    return H, C, R, total
