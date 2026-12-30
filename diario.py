#!/usr/bin/env python3
"""python3 diario.py temas AAAA-MM-DD
   python3 diario.py render plan.json resultado.json [resultado2.json ...]
   python3 diario.py media AAAA-MM-DD      (sube los videos a la rama media y muestra los enlaces)"""
import csv, datetime as dt, json, shutil, subprocess, sys, tempfile
from pathlib import Path
AQUI = Path(__file__).resolve().parent
TEMAS = ["Historia","Geografía","Ciencia","Biología","Astronomía","Matemáticas","Literatura","Cine","Música","Deportes",
         "Tecnología","Arte","Mitología","Cultura general","Naturaleza","Gastronomía","Psicología","Series","Videojuegos"]
HORAS = ["09:00","12:00","15:00","18:00","21:00"]
GANCHOS = {1: ("¡ALTO!", "¿PUEDES ACERTAR", "EN 5 SEGUNDOS?"), 2: ("¿MUY LISTO?", "DEMUÉSTRALO", "EN 5 SEGUNDOS"),
           3: ("¡RETO!", "¿LO LOGRARÁS", "EN 5 SEGUNDOS?")}
USADAS = AQUI/"usadas.csv"

def temas(fecha):
    d = (dt.date.fromisoformat(fecha) - dt.date(2026, 12, 31)).days
    for n, hora in enumerate(HORAS):
        k = d*5 + n
        print(f"n={n+1} hora={hora} categoria={TEMAS[k % 19]} gancho={k % 3 + 1}")
    if USADAS.exists():
        print("\nPreguntas ya usadas (no repetir):"); print(USADAS.read_text())

def render(plan, resultados):
    import animar
    media = {}
    for r in resultados:
        for m in json.load(open(r))["media"]: media[m["prompt"].strip()] = m
    P = json.load(open(plan))
    (AQUI/"videos").mkdir(exist_ok=True); (AQUI/"audio").mkdir(exist_ok=True)
    for q in P["videos"]:
        archivos, ms = [], {}
        for clave in ("voz_pregunta", "voz_respuesta"):
            m = media[q[clave].strip()]; ms[clave] = m
            f = AQUI/f"audio/{P['fecha']}_{q['n']}_{clave}.mp3"
            if not f.exists(): subprocess.run(["curl","-sSf","--max-time","120","-o",str(f),m["master_url"]], check=True)
            archivos.append(f)
        w = ms["voz_pregunta"]["words"]
        marcas = [x["start"] for x in w if x["text"].startswith("Opción")]
        assert len(marcas) == 3, f"video {q['n']}: no encontré las 3 opciones"
        marcas.append(w[-1]["end"])
        assert q["correcta"] in "ABC"
        animar.video(q, [AQUI/f"ganchos/{q['gancho']}.mp3", *archivos], marcas,
                     AQUI/f"videos/{P['fecha']}_{q['n']}.mp4", semilla=q["n"], gancho=GANCHOS[q["gancho"]])
        print("listo", q["n"], flush=True)
    nuevo = not USADAS.exists()
    with open(USADAS, "a", newline="") as f:
        w = csv.writer(f)
        if nuevo: w.writerow(["fecha","categoria","pregunta"])
        for q in P["videos"]: w.writerow([P["fecha"], q["categoria"], q["pregunta"].replace("*", "")])

def git(*a, cwd):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()

def media(fecha):
    url = git("remote", "get-url", "origin", cwd=AQUI)
    repo = url.split("github.com/")[1].removesuffix(".git")
    with tempfile.TemporaryDirectory() as t:
        git("init", "-q", cwd=t)
        for v in sorted((AQUI/"videos").glob(f"{fecha}_*.mp4")): shutil.copy(v, t)
        git("add", ".", cwd=t)
        git("-c","user.name=QuizMania","-c","user.email=noreply@anthropic.com","commit","-q","-m",f"videos {fecha}", cwd=t)
        sha = git("rev-parse", "HEAD", cwd=t)
        git("fetch", "-q", t, "HEAD", cwd=AQUI)
        git("push", "-q", "--force", "origin", f"{sha}:refs/heads/media", cwd=AQUI)
        for v in sorted(Path(t).glob("*.mp4")):
            print(f"https://raw.githubusercontent.com/{repo}/{sha}/{v.name}")

if __name__ == "__main__":
    c = sys.argv[1]
    if c == "temas": temas(sys.argv[2])
    elif c == "render": render(sys.argv[2], sys.argv[3:])
    elif c == "media": media(sys.argv[2])
