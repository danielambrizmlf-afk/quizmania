#!/usr/bin/env python3
"""Uso: python generar.py preguntas.csv
Opcional: audio/<id>_pregunta.mp3, audio/<id>_respuesta.mp3, audio/musica.mp3"""
import csv, math, struct, subprocess, sys, tempfile, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

AQUI = Path(__file__).resolve().parent
W, H = 1440, 2160
FILAS = [1043, 1236, 1425]          # centro vertical de A, B, C

def buscar_fuente():
    for p in [AQUI/"plantilla/fuente.ttf",
              Path("/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat-Italic[wght].ttf")]:
        if p.exists(): return p
    sys.exit("Pon Montserrat-Italic (variable) en plantilla/fuente.ttf")

def fuente(tam, peso="ExtraBold Italic"):
    f = ImageFont.truetype(str(buscar_fuente()), tam)
    f.set_variation_by_name(peso)
    return f

def borrar(img, caja):
    """Borra texto interpolando el fondo entre los bordes izquierdo y derecho."""
    x0, y0, x1, y1 = caja
    px = img.load()
    for y in range(y0, y1):
        a, b = px[x0-1, y], px[x1, y]
        for x in range(x0, x1):
            t = (x-x0)/(x1-x0)
            px[x, y] = tuple(round(a[i]*(1-t)+b[i]*t) for i in range(3))

def borrar_pregunta(img):
    """Rellena el interior del cuadro de la pregunta, sin tocar sus bordes."""
    color = (7, 13, 68)
    capa = Image.new("RGB", img.size, color)
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon([(158,512),(1282,512),(1355,685),(1282,868),(158,868),(85,685)], fill=255)
    img.paste(capa, (0, 0), mask.filter(ImageFilter.GaussianBlur(3)))

def texto(d, xy, s, f, color="white", ancla="mm"):
    d.text((xy[0]+4, xy[1]+7), s, font=f, fill=(0, 0, 25), anchor=ancla)
    d.text(xy, s, font=f, fill=color, anchor=ancla)

def lineas(pregunta, f, ancho):
    """Separa en líneas; las palabras entre *asteriscos* van en amarillo."""
    palabras, amarillo = [], False
    for w in pregunta.split():
        if w.startswith(("*", "¿*")): amarillo = True
        palabras.append((w.replace("*", ""), amarillo))
        if "*" in w[1:] or (w.count("*") == 2): amarillo = False
    res = [[]]
    for p in palabras:
        prueba = " ".join(x[0] for x in res[-1]+[p])
        if res[-1] and f.getlength(prueba) > ancho: res.append([])
        res[-1].append(p)
    return res

def pantalla(q):
    import unicodedata
    cat = unicodedata.normalize("NFKD", q["categoria"].lower()).encode("ascii","ignore").decode()
    propia = AQUI/f"plantilla/base_{cat}.png"
    base = Image.open(propia if propia.exists() else AQUI/"plantilla/base.png").convert("RGB")
    verde = Image.open(AQUI/"plantilla/verde.png").convert("RGB")
    for img in (base, verde):
        borrar_pregunta(img)
        for y in FILAS: borrar(img, (385, y-62, 1180, y+66))
    borrar(base, (480, 362, 950, 448))
    d = ImageDraw.Draw(base)
    t = 76
    while fuente(t).getlength(q["categoria"].upper()) > 450: t -= 2
    texto(d, (716, 405), q["categoria"].upper(), fuente(t))

    for tam in range(104, 50, -2):
        f = fuente(tam); ls = lineas(q["pregunta"], f, 1120)
        if len(ls) <= 3: break
    alto = tam*1.24
    for i, l in enumerate(ls):
        y = 683 + (i-(len(ls)-1)/2)*alto
        x = 720 - f.getlength(" ".join(w for w, _ in l))/2
        for w, am in l:
            # los signos ¿ ? finales se quedan en blanco
            cuerpo = w.rstrip("?") if am else w
            texto(d, (x, y), cuerpo, f, (255, 222, 20) if am else "white", "lm")
            if cuerpo != w: texto(d, (x+f.getlength(cuerpo), y), w[len(cuerpo):], f, ancla="lm")
            x += f.getlength(w+" ")

    ops = [q["a"], q["b"], q["c"]]
    fuentes = []
    for s in ops:
        t = 90
        while fuente(t).getlength(s) > 830: t -= 2
        fuentes.append(fuente(t))
    for s, y, fo in zip(ops, FILAS, fuentes):
        texto(d, (425, y), s, fo, ancla="lm")

    # respuesta correcta: se copia la barra verde de la fila B a la fila que toque
    i = "ABC".index(q["correcta"].strip().upper())
    barra = verde.crop((95, FILAS[1]-100, 1345, FILAS[1]+100))
    mask = Image.new("L", barra.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((8, 8, 1242, 192), 90, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(5))
    resp = base.copy()
    resp.paste(barra, (95, FILAS[i]-100), mask)
    d2 = ImageDraw.Draw(resp)
    d2.ellipse((112, FILAS[i]-90, 352, FILAS[i]+92), fill=None)
    # restaurar el círculo de la letra original y el texto
    circ = Image.new("L", (W, H), 0)
    ImageDraw.Draw(circ).ellipse((105, FILAS[i]-95, 357, FILAS[i]+97), fill=255)
    resp.paste(base, (0, 0), circ)
    texto(d2, (425, FILAS[i]), ops[i], fuentes[i], ancla="lm")
    return base, resp

def iluminar(img, i, texto_op, fo):
    """Ilumina en ámbar la opción i, reutilizando la barra verde de la plantilla."""
    verde = Image.open(AQUI/"plantilla/verde.png").convert("RGB")
    borrar(verde, (385, FILAS[1]-62, 1180, FILAS[1]+66))
    barra = verde.crop((95, FILAS[1]-100, 1345, FILAS[1]+100))
    r, g, b = barra.split()
    blanco = Image.merge("RGB", (r, r, r)).split()[0]      # conserva los brillos
    ambar = Image.merge("RGB", (g, Image.blend(blanco, g, 0.7), r.point(lambda v: v//3)))
    mask = Image.new("L", ambar.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((8, 8, 1242, 192), 90, fill=255)
    out = img.copy()
    out.paste(ambar, (95, FILAS[i]-100), mask.filter(ImageFilter.GaussianBlur(5)))
    circ = Image.new("L", img.size, 0)
    ImageDraw.Draw(circ).ellipse((105, FILAS[i]-95, 357, FILAS[i]+97), fill=255)
    out.paste(img, (0, 0), circ)
    texto(ImageDraw.Draw(out), (425, FILAS[i]), texto_op, fo, ancla="lm")
    return out

def contador(img, n):
    im = img.copy(); d = ImageDraw.Draw(im)
    d.ellipse((550, 1620, 882, 1952), fill=(12, 18, 70), outline=(255, 196, 30), width=20)
    d.ellipse((578, 1648, 854, 1924), outline=(255, 240, 170), width=5)
    texto(d, (716, 1788), str(n), fuente(180))
    return im

def duracion(p):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",str(p)]))

def tics(ruta):
    sr = 44100
    with wave.open(str(ruta), "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        for n in range(6):
            hz = 1400 if n == 5 else 900
            w.writeframes(b"".join(struct.pack("<h", int(9000*math.sin(2*math.pi*hz*i/sr)*math.exp(-i/sr*28))) for i in range(sr)))

def video(q, tmp, salida):
    base, resp = pantalla(q)
    voz1 = AQUI/f"audio/{q['id']}_pregunta.mp3"; voz2 = AQUI/f"audio/{q['id']}_respuesta.mp3"
    t1 = duracion(voz1)+0.5 if voz1.exists() else float(q.get("dur_p") or 5.5)+0.5
    t2 = duracion(voz2)+1.0 if voz2.exists() else float(q.get("dur_r") or 4.0)+1.0
    pregunta = [(base, t1)]
    if q.get("marcas"):     # segundos: inicio de A, de B, de C y fin de C
        m = [float(x) for x in q["marcas"].split()]
        pregunta = [(base, m[0])]
        for i, op in enumerate([q["a"], q["b"], q["c"]]):
            tam = 90
            while fuente(tam).getlength(op) > 830: tam -= 2
            pregunta.append((iluminar(base, i, op, fuente(tam)), m[i+1]-m[i]))
        pregunta.append((base, t1-m[3]))
    cuadros = pregunta + [(contador(base, n), 1.0) for n in range(5, -1, -1)] + [(resp, t2)]
    lista = []
    for k, (im, t) in enumerate(cuadros):
        im.save(tmp/f"{k}.png"); lista.append(f"file '{tmp}/{k}.png'\nduration {t}")
    lista.append(f"file '{tmp}/{len(cuadros)-1}.png'")
    (tmp/"l.txt").write_text("\n".join(lista))
    total = t1+6+t2
    tics(tmp/"tics.wav")
    ent = ["-f","concat","-safe","0","-i",str(tmp/"l.txt"), "-i", str(tmp/"tics.wav")]
    filtros, mezcla, n = [f"[1:a]adelay={int(t1*1000)}:all=1[tic]"], ["[tic]"], 2
    for ruta, inicio, vol in [(voz1, 0, 1), (voz2, t1+6, 1), (AQUI/"audio/musica.mp3", 0, 0.18)]:
        if not ruta.exists(): continue
        if ruta.name == "musica.mp3": ent += ["-stream_loop","-1"]
        ent += ["-i", str(ruta)]
        filtros.append(f"[{n}:a]adelay={int(inicio*1000)}:all=1,volume={vol}[a{n}]"); mezcla.append(f"[a{n}]"); n += 1
    filtros.append(f"{''.join(mezcla)}amix=inputs={len(mezcla)}:duration=longest:normalize=0,apad[a]")
    subprocess.run(["ffmpeg","-y","-v","error",*ent,"-filter_complex",";".join(filtros),
        "-vf",f"fps=30,tpad=stop_mode=clone:stop_duration={t2},split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=35,eq=brightness=-0.08[bg];[b]scale=1080:1620[fg];[bg][fg]overlay=0:150,setsar=1","-map","0:v","-map","[a]","-r","30","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",
        "-t",str(total),str(salida)], check=True)

if __name__ == "__main__":
    (AQUI/"videos").mkdir(exist_ok=True)
    for q in csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")):
        with tempfile.TemporaryDirectory() as t:
            video(q, Path(t), AQUI/f"videos/{q['id']}.mp4")
        print("listo:", q["id"])
