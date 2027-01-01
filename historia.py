#!/usr/bin/env python3
"""Historia animada con datos curiosos, estilo caricatura, con pregunta para adivinar al final.
Uso: python3 historia.py carpeta salida.mp4
La carpeta lleva guion.json, voz.mp3, palabras.json e img1.png, img2.png...
guion.json: {"escenas":[{"desde":"frase tal como suena","img":1,"arriba":"...","abajo":"...","color":[r,g,b]}],
             "adivina":{"desde":"Qué existió","opciones":["..","..",".."],"correcta":1,"pausa":"segundos.","respuesta":"Es la"}}"""
import json, subprocess, sys, tempfile, wave, unicodedata
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from animar import tono, pop, ding, whoosh, boom, leer, clamp, out_back, SR
W, H, FPS = 1080, 1920, 30

def norm(s):
    s = unicodedata.normalize("NFKD", s.lower()).encode("ascii","ignore").decode()
    return "".join(c for c in s if c.isalnum())

def buscar(palabras, frase, desde=0):
    f = [norm(x) for x in frase.split()]
    for i in range(desde, len(palabras)-len(f)+1):
        if all(norm(palabras[i+k]["text"]) == f[k] for k in range(len(f))): return i
    sys.exit(f"no encontré la frase: {frase}")

def lilita(t): return ImageFont.truetype(str(AQUI/"plantilla/LilitaOne-Regular.ttf"), t)

def titulo(arriba, abajo, color):
    im = Image.new("RGBA", (W, 330)); d = ImageDraw.Draw(im)
    for s, tam, col, y in ((arriba, 76, (255,255,255), 70), (abajo, 112, tuple(color), 185)):
        while lilita(tam).getlength(s) > 820: tam -= 4
        d.text((W/2, y+8), s, font=lilita(tam), fill=(20,14,50), anchor="mm", stroke_width=12, stroke_fill=(20,14,50))
        d.text((W/2, y), s, font=lilita(tam), fill=col, anchor="mm", stroke_width=10, stroke_fill=(35,24,80))
    return im

def opcion(i, texto, modo):
    im = Image.new("RGBA", (820, 138)); d = ImageDraw.Draw(im)
    fondo, tinta = {"normal": ((48,36,110), "white"), "luz": ((255,165,45), "white"), "ok": ((45,200,105), "white")}[modo]
    d.rounded_rectangle((3,10,816,134), 36, fill=(20,14,50))
    d.rounded_rectangle((3,3,816,124), 36, fill=fondo, outline=(255,255,255), width=6)
    d.ellipse((24,22,108,106), fill="white"); d.text((66,64), "ABC"[i], font=lilita(56), fill=(48,36,110), anchor="mm")
    t = 60
    while lilita(t).getlength(texto) > 640: t -= 2
    d.text((465,64), texto, font=lilita(t), fill=tinta, anchor="mm")
    return im

def poner(lz, p, cx, cy, esc=1.0, alfa=1.0):
    if esc <= 0.02 or alfa <= 0.02: return
    if abs(esc-1) > 0.004: p = p.resize((int(p.width*esc), int(p.height*esc)), Image.BILINEAR)
    if alfa < 1: p = p.copy(); p.putalpha(p.getchannel("A").point(lambda v: int(v*alfa)))
    lz.paste(p, (int(cx-p.width/2), int(cy-p.height/2)), p)

def main(carpeta, salida):
    D = Path(carpeta); G = json.load(open(D/"guion.json")); P = json.load(open(D/"palabras.json"))
    voz = leer(D/"voz.mp3")
    A = G["adivina"]
    ip = buscar(P, A["pausa"]); ir = buscar(P, A["respuesta"], ip)
    corte = (P[ip]["end"] + P[ir]["start"])/2                  # aquí se meten 3 s de cuenta atrás
    PAUSA = 3.0
    def T(x): return x + (PAUSA if x >= corte else 0) + 0.15
    n = int(SR*corte)
    voz = np.concatenate([voz[:n], np.zeros(int(SR*PAUSA)), voz[n:]])
    total = len(voz)/SR + 1.4
    C, R = T(corte) - PAUSA, T(P[ir]["start"])
    iq = buscar(P, A["desde"]); q0 = T(P[iq]["start"]) - 0.1
    ops_t, j = [], iq
    for _ in A["opciones"]:
        j = buscar(P, "Opción", j); ops_t.append(T(P[j]["start"])); j += 1
    fin_ops = T(P[ip-2]["start"])
    escenas, k = [], 0
    for e in G["escenas"]:
        k = buscar(P, e["desde"], k)
        escenas.append(dict(e, t=0.0 if not escenas else T(P[k]["start"]) - 0.12, tit=titulo(e["arriba"], e["abajo"], e["color"])))
    for a, b in zip(escenas, escenas[1:]+[{"t": total}]): a["fin"] = b["t"]
    imgs = {e["img"]: Image.open(D/f"img{e['img']}.png").convert("RGB").resize((1200, 2150), Image.LANCZOS) for e in escenas}
    ops = [{m: opcion(i, o, m) for m in ("normal","luz","ok")} for i, o in enumerate(A["opciones"])]
    oscuro = Image.new("RGB", (W, H), (22,14,60))
    sombra = Image.new("L", (1, H))
    for y in range(H): sombra.putpixel((0, y), int(190*clamp((660-y)/330)))
    sombra = sombra.resize((W, H))

    def foto(e, t, idx):
        v = clamp((t-e["t"])/max(1.0, e["fin"]-e["t"]))
        z = (1.0 + 0.12*v) if idx % 2 == 0 else (1.16 - 0.12*v)
        z *= 1 + 0.05*np.exp(-(t-e["t"])*9)                    # golpe al cambiar
        cw, ch = 1080/z, 1920/z; cx, cy = 600, 1075
        return imgs[e["img"]].transform((W, H), Image.EXTENT, (cx-cw/2, cy-ch/2, cx+cw/2, cy+ch/2), Image.BILINEAR)

    def cuadro(t):
        idx = max(i for i, e in enumerate(escenas) if e["t"] <= t); e = escenas[idx]
        lz = foto(e, t, idx)
        v = t - e["t"]
        if idx and v < 0.22 and escenas[idx-1]["img"] != e["img"]:       # barrido entre escenas
            corte_x = int(W*(1-v/0.22)**2)
            if corte_x > 0: lz.paste(foto(escenas[idx-1], t, idx-1).crop((0,0,corte_x,H)), (0,0))
        if t >= q0: lz = Image.blend(lz, oscuro, 0.62*clamp((t-q0)/0.3))
        lz.paste(oscuro, (0,0), sombra)
        poner(lz, e["tit"], W/2, 400, 0.6+0.4*out_back(v/0.28) if idx else 1.0)
        if t >= q0:
            for i in range(len(ops)):
                habla = ops_t[i] <= t < (ops_t[i+1] if i+1 < len(ops) else fin_ops)
                modo, esc, alfa = ("luz" if habla else "normal"), (1.04 if habla else 1.0), 1.0
                if t >= R:
                    if i == A["correcta"]: modo, esc = "ok", 1.04+0.06*np.exp(-(t-R)*5)
                    else: modo, alfa = "normal", 1-0.65*clamp((t-R)/0.25)
                poner(lz, ops[i][modo], W/2, 1090+i*175, esc*out_back((t-q0-i*0.1)/0.3), alfa)
        if C <= t < R - 0.05 and t < C+PAUSA:
            k = t-C; num = int(PAUSA)-int(k); d = ImageDraw.Draw(lz)
            d.ellipse((440,1450,640,1650), fill=(255,205,40), outline=(35,24,80), width=12)
            d.text((540,1550), str(num), font=lilita(int(120+40*np.exp(-(k%1)*8))), fill=(35,24,80), anchor="mm")
        d = ImageDraw.Draw(lz); d.rectangle((0, 0, int(W*t/total), 10), fill=(255,205,40))
        return lz

    mezcla = np.zeros(int(SR*total)+SR)
    def mete(x, t, vol=1.0):
        i = int(SR*max(0,t)); x = x[:len(mezcla)-i]; mezcla[i:i+len(x)] += x*vol
    mete(voz, 0.15); mete(boom(), 0, 0.4)
    for a, e in zip(escenas, escenas[1:]):
        if a["img"] != e["img"]: mete(whoosh(0.4, 0.35), e["t"]-0.12)
        else: mete(pop(), e["t"], 0.35)
    for x in ops_t: mete(pop(), x, 0.5)
    for k in range(int(PAUSA)): mete(tono(1000+k*250, 1000+k*250, 0.18, 28, 0.45), C+k)
    mete(ding(), R)
    mus = leer(AQUI/"audio/musica.mp3")
    mezcla += np.tile(mus, len(mezcla)//len(mus)+1)[:len(mezcla)]*0.12
    mezcla = np.clip(mezcla, -1, 1)
    with tempfile.TemporaryDirectory() as tmp:
        wav = f"{tmp}/a.wav"
        with wave.open(wav, "w") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mezcla*32000).astype("<i2").tobytes())
        ff = subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",wav,
            "-c:v","libx264","-preset","veryfast","-crf","24","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart","-t",f"{total:.2f}",str(salida)], stdin=subprocess.PIPE)
        for k in range(int(total*FPS)): ff.stdin.write(cuadro(k/FPS).tobytes())
        ff.stdin.close()
        if ff.wait(): sys.exit("ffmpeg falló")
    marcas = [e["t"]+1.0 for e in escenas] + [C+0.5, R+1.0]
    print("total", round(total,2), "revisar:", " ".join(f"{x:.1f}" for x in marcas))

if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
