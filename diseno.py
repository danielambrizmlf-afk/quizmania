"""Diseño de QuizMania pensado para celular (1080x1920).

Los celulares largos recortan los lados del video y TikTok/Reels tapan arriba y abajo,
así que todo lo que hay que leer va dentro de la zona segura: x de 120 a 960, y de 190 a 1660."""
import unicodedata
from PIL import Image, ImageDraw, ImageFilter
import generar as g

CW, CH = 1080, 1920
IZQ, DER = 120, 960
ANCHO = DER - IZQ                      # 840
MARGEN = 40                            # aire alrededor de cada pieza para el brillo neón
Y_LOGO, Y_CATEGORIA, Y_PREGUNTA = 318, 505, 745
Y_OPCIONES = [1020, 1180, 1340]
Y_CUENTA, Y_ICONOS = 1535, 1750
ALTO_PREGUNTA, ALTO_OPCION = 350, 138
AMARILLO, CIAN = (255, 222, 20), (60, 200, 255)

def plantilla(categoria):
    cat = unicodedata.normalize("NFKD", categoria.lower()).encode("ascii", "ignore").decode()
    propia = g.AQUI/f"plantilla/base_{cat}.png"
    return Image.open(propia if propia.exists() else g.AQUI/"plantilla/base.png").convert("RGB")

def difuminado(im, borde):
    """Vuelve transparente el contorno de un recorte para fundirlo con el fondo."""
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((borde, borde, im.width-borde, im.height-borde), borde*2, fill=255)
    out = im.convert("RGBA"); out.putalpha(m.filter(ImageFilter.GaussianBlur(borde*0.6)))
    return out

def fondo(categoria):
    base = plantilla(categoria)
    col = Image.new("RGB", (1, CH))
    for y in range(CH):
        t = y/CH
        col.putpixel((0, y), (int(9+10*t), int(9+7*t), int(54+44*t)))
    out = col.resize((CW, CH)).convert("RGBA")
    aro = base.crop((0, 1860, 1440, 2160)).resize((CW, 225), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", (1, 225))
    for y in range(225): m.putpixel((0, y), int(255*min(1, y/110)))
    aro.putalpha(m.resize((CW, 225)))
    out.alpha_composite(aro, (0, CH-225))
    iconos = difuminado(base.crop((110, 1585, 1330, 1885)).resize((800, 197), Image.LANCZOS), 26)
    out.alpha_composite(iconos, (CW//2-400, Y_ICONOS-98))
    return out.convert("RGB")

def logo(categoria):
    return difuminado(plantilla(categoria).crop((320, 0, 1120, 325)).resize((660, 268), Image.LANCZOS), 22)

def caja(ancho, alto, radio, borde, relleno=(8, 13, 70), grosor=7):
    """Caja con borde neón; la imagen trae MARGEN extra por cada lado."""
    tam = (ancho+2*MARGEN, alto+2*MARGEN)
    r = (MARGEN, MARGEN, MARGEN+ancho, MARGEN+alto)
    halo = Image.new("RGBA", tam, borde+(0,))
    ImageDraw.Draw(halo).rounded_rectangle(r, radio, outline=borde+(255,), width=grosor+12)
    im = halo.filter(ImageFilter.GaussianBlur(14))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(r, radio, fill=relleno+(248,), outline=borde+(255,), width=grosor)
    d.rounded_rectangle((r[0]+grosor+4, r[1]+grosor+4, r[2]-grosor-4, r[3]-grosor-4), max(1, radio-grosor-4),
                        outline=tuple(min(255, c+90) for c in borde)+(110,), width=2)
    return im

def categoria(nombre):
    t = 58
    while g.fuente(t).getlength(nombre.upper()) > 520: t -= 2
    ancho = int(g.fuente(t).getlength(nombre.upper())) + 130
    im = caja(ancho, 92, 46, (255, 190, 30), (14, 18, 80))
    g.texto(ImageDraw.Draw(im), (im.width/2, im.height/2), nombre.upper(), g.fuente(t))
    return im

def pregunta(texto):
    im = caja(ANCHO, ALTO_PREGUNTA, 70, CIAN, grosor=9)
    for tam in range(82, 40, -2):
        f = g.fuente(tam); ls = g.lineas(texto, f, ANCHO-90)
        if len(ls)*tam*1.22 <= ALTO_PREGUNTA-46 and all(f.getlength(" ".join(w for w, _ in l)) <= ANCHO-70 for l in ls): break
    d = ImageDraw.Draw(im)
    for i, l in enumerate(ls):
        y = im.height/2 + (i-(len(ls)-1)/2)*tam*1.22
        x = im.width/2 - f.getlength(" ".join(w for w, _ in l))/2
        for w, amarillo in l:
            cuerpo = w.rstrip("?") if amarillo else w      # el signo ? final queda en blanco
            g.texto(d, (x, y), cuerpo, f, AMARILLO if amarillo else "white", "lm")
            if cuerpo != w: g.texto(d, (x+f.getlength(cuerpo), y), w[len(cuerpo):], f, ancla="lm")
            x += f.getlength(w+" ")
    return im

def opcion(letra, texto, estado="normal"):
    borde, relleno = {"normal": (CIAN, (8, 13, 70)), "luz": ((255, 196, 30), (132, 78, 4)),
                      "verde": ((60, 255, 120), (8, 128, 55))}[estado]
    im = caja(ANCHO, ALTO_OPCION, ALTO_OPCION//2, borde, relleno)
    d = ImageDraw.Draw(im); cy = im.height/2
    d.ellipse((MARGEN+12, cy-57, MARGEN+126, cy+57), fill=(214, 16, 140), outline=(246, 214, 255), width=7)
    g.texto(d, (MARGEN+69, cy), letra, g.fuente(68))
    libre = ANCHO - 150 - 48
    tam = 66
    while g.fuente(tam).getlength(texto) > libre: tam -= 2
    g.texto(d, (MARGEN+150, cy), texto, g.fuente(tam), ancla="lm")
    return im
