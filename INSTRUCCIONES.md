# QuizManía: 2 videos al día (desde el 2027-01-02)

Pedido por el dueño: cada día, preparar y programar los 2 videos del DÍA SIGUIENTE (America/Mexico_City):
- **15:00 — historia con datos curiosos** (caricatura, como el video del sueño que le encantó).
- **21:00 — trivia larga de 5 preguntas**, con un diseño DISTINTO cada día.
Ambos llevan SIEMPRE la marca QuizManía (logo y nombre) para que no se los roben.

## Pasos
1. `pip install --break-system-packages pillow numpy` si faltan. Se necesita ffmpeg.
2. Metricool `getScheduledPosts` (blogId 9269935) del día siguiente. Si ya hay publicación no borrador a las 15:00 o 21:00,
   no la dupliques; si están las dos, termina sin generar nada.
3. Revisa `usadas.csv` (preguntas y temas ya usados) y las carpetas `historias/` y `trivias/`. No repitas.
4. **Tema de la historia:** cualquier tema (historia, ciencia, espacio, animales, geografía, arte, cuerpo, etc.; NO siempre
   el cuerpo y distinto al del día anterior). Debe abrir con un gancho fuerte, dar 3–4 datos sorprendentes y terminar con una
   pregunta para adivinar. Comprueba cada dato en la web; sin política, polémica ni contenido adulto. 50–80 s.
5. **Trivia:** 5 preguntas de un mismo tema (distinto al de la historia), de fácil a difícil, una sola respuesta correcta,
   verificadas. Opciones cortas. 70–89 s como máximo (Facebook limita los Reels por API a 90 s).
6. **Créditos de ElevenLabs:** máximo ~3,800 por día (plan de 121,606 al mes; revisa `account_get_usage` antes).
   Historia: 5 imágenes `gemini-3.1-flash-image` 9:16 (~406 c/u) en estilo "flat vector cartoon, thick dark outlines, vivid colors",
   sin texto, + 1 sola voz (~800). Trivia: diseño dibujado con código (sin imágenes) + 10 voces cortas (~700).
   Si no alcanzan los créditos, no generes: avisa.
7. Voz: `creative_generate_speech`, eleven_v4, voice_id ojGau167OE7nUATM1xDa (Marto), generations_count 1, un mismo flow_id.
   NUNCA repitas una llamada para reintentar (cobra dos veces). Números con letra. Menciona QuizManía en el guion.
   Opciones leídas como "Opción A: x." para que cada una se ilumine al decirla.
   Resultados con `creative_get_flow_run_status` y `_save_result_to_file: true`; las imágenes tardan unos minutos.
8. **Historia:** carpeta `historias/FECHA_tema/` con img1..5.png, voz.mp3, palabras.json (`media[].words`) y guion.json
   (ver `historias/2027-01-02_tiempo/`). Render: `python3 historia.py historias/FECHA_tema videos/historia.mp4`.
9. **Trivia:** carpeta `trivias/FECHA_tema/` con un `video.py` propio. Escribe un diseño NUEVO (fondo, tipografía,
   colores, animación, cuenta regresiva) distinto a los anteriores: ver `trivias/2027-01-01_cuerpo` (ilustración a pantalla
   completa) y `trivias/2027-01-02_examen` (pizarrón). Ideas: concurso de TV, mapa de aventura, consola retro, expediente
   secreto, chat de celular, cómic. Texto entre x=120 y x=960 (los celulares recortan los lados); arriba de y=210 libre para el logo.
10. **Marca:** `python3 marca/marca.py videos/x.mp4 videos/mn_x.mp4 [y1,y2,y3,y4]` (alturas del nombre tenue sin tapar texto).
11. Revisa fotogramas de TODO el video ya con marca: textos completos, sin encimarse, respuesta correcta marcada.
12. `python3 diario.py media mn` sube `videos/mn_*.mp4` a la rama `media` y da los enlaces.
13. Programa con `createScheduledPost`: autoPublish true, draft false, providers tiktok, instagram, facebook y youtube;
    text = gancho + emoji + 5 hashtags (#quizmania siempre), sin la respuesta; tiktokData {title (máx. 90), isAigc true};
    instagramData {type REEL, isAiGenerated true}; facebookData {type REEL};
    youtubeData {title (máx. 100, termina en "| QuizManía"), type short, privacy public, madeForKids false}; media [enlace].
14. Agrega a `usadas.csv` (fecha,categoria,pregunta o tema), commit y push a main (guion, voces, imágenes y video.py).
15. Si algo falla, no publiques videos con errores: avisa qué faltó. Revisa también con `getScheduledPosts` si ayer u hoy hubo
    alguna red con status ERROR y dilo. No republiques sin que la persona lo pida. Resumen corto en español sencillo.
