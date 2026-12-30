from PIL import Image, ImageDraw, ImageFilter
from playwright.sync_api import sync_playwright
import io
TEMAS={'biologia':['🧬','🫀','🔬','🧠','🌱'],'astronomia':['🪐','🚀','🔭','🌍','🌙'],'matematicas':['➗','📐','🧮','🔢','📊'],
'literatura':['📚','🪶','📖','✍️','📜'],'cine':['🎬','🍿','🎥','🎞️','🏆'],'musica':['🎸','🎤','🎹','🎧','🥁'],
'tecnologia':['💻','🤖','📱','🛰️','💡'],'mitologia':['⚡','🐉','🏛️','🔱','🦄'],'cultura general':['💡','❓','🌎','🧠','🏆'],
'naturaleza':['🌿','🦋','🌊','🐢','🌳'],'gastronomia':['🍕','🌮','🍣','👨‍🍳','🍫'],'psicologia':['🧠','💭','🧩','👁️','💡'],
'series':['📺','🍿','🎭','🛋️','⭐'],'videojuegos':['🎮','👾','🕹️','🏆','🍄']}
Q='plantilla/'
def limpio():
    base=Image.open(Q+'base.png').convert('RGB'); W,H=base.size
    g=Image.new('RGB',(1,H)); st=[(0,(8,10,55)),(470,(14,14,85)),(1520,(18,14,100)),(1750,(28,18,120)),(1900,(22,14,95)),(H,(22,14,95))]
    for (a,c),(b,d) in zip(st,st[1:]):
        for y in range(a,b): g.putpixel((0,y),tuple(round(c[i]+(d[i]-c[i])*(y-a)/(b-a)) for i in range(3)))
    m=Image.new('L',(W,H),0); d=ImageDraw.Draw(m)
    d.polygon([(0,0),(350,0),(335,130),(345,300),(330,462),(0,462)],fill=255)
    d.polygon([(1110,0),(W,0),(W,462),(1150,462),(1150,330),(1100,290),(1110,130)],fill=255)
    d.rectangle((0,1532,W,1872),fill=255); d.rectangle((0,1350,92,1540),fill=255); d.rectangle((1295,1470,W,1540),fill=255)
    d.polygon([(0,1872),(330,1872),(0,1960)],fill=255); d.polygon([(1000,1872),(W,1872),(W,1945)],fill=255)
    base.paste(g.resize((W,H)),(0,0),m.filter(ImageFilter.GaussianBlur(10)))
    px=base.load()
    for x0,x1 in [(365,480),(955,1075)]:
        for y in range(358,455):
            c=px[x0-6,y]
            for x in range(x0,x1): px[x,y]=c
    return base
base=limpio()
pos=[(170,235,200),(1265,235,200),(260,1750,210),(720,1735,250),(1180,1750,210),(422,405,62),(1018,405,62)]
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1440,'height':2160})
    for slug,e in TEMAS.items():
        items=e+[e[0],e[0]]
        h='<body style="margin:0;width:1440px;height:2160px;background:transparent;font-family:\'Noto Color Emoji\'">'
        h+='<svg width="1440" height="2160" style="position:absolute"><path d="M80 1575C330 1515 480 1630 720 1555S1130 1515 1370 1585" fill="none" stroke="#ff4fd8" stroke-width="7" stroke-dasharray="24 18"/></svg>'
        for em,(x,y,s) in zip(items,pos):
            glow='filter:drop-shadow(0 0 18px #5fe1ff) drop-shadow(0 0 6px #fff)' if s>100 else ''
            h+=f'<div style="position:absolute;left:{x}px;top:{y}px;transform:translate(-50%,-50%);font-size:{s}px;line-height:1;white-space:nowrap;{glow}">{em}</div>'
        pg.set_content(h); art=Image.open(io.BytesIO(pg.screenshot(omit_background=True))).convert('RGBA')
        out=base.copy(); out.paste(art,(0,0),art); out.save(Q+f'base_{slug}.png')
    b.close()
c=Image.new('RGB',(1440,1080))
for i,s in enumerate(TEMAS):
    c.paste(Image.open(Q+f'base_{s}.png').resize((205,308)),((i%7)*206,(i//7)*310))
c.crop((0,0,1440,620)).save('/tmp/claude-0/-home-claude/2d66ea18-59aa-517c-a92e-b175bec479cb/scratchpad/f.png')
