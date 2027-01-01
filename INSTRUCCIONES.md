# QuizMania: publicación diaria automática

Objetivo: preparar y programar en Metricool los 5 videos del DÍA SIGUIENTE (fecha en America/Mexico_City).

1. `pip install --break-system-packages pillow numpy` si faltan. Se necesita ffmpeg.
2. Revisa con Metricool `getScheduledPosts` (blogId 9269935) ese día: si ya hay publicaciones de quiz no borrador a esas horas, no dupliques.
3. `python3 diario.py temas AAAA-MM-DD`. Escribe una pregunta nueva por cada línea, en español de México, de la categoría indicada.
   Solo datos estables y seguros (nada de "actual" ni récords que cambian); una sola opción correcta. Comprueba cada dato dos veces y,
   si tienes cualquier duda, búscalo en la web o cambia la pregunta. Dificultad fácil o media y una difícil al día.
   Opciones cortas (máx. 24 caracteres). Sin contenido polémico, político ni para adultos.
4. Guarda plan.json (fuera del repositorio o sin subirlo):
   {"fecha":"AAAA-MM-DD","videos":[{"n":1,"categoria":"...","gancho":1,"pregunta":"¿...la *palabra clave*...?",
     "a":"...","b":"...","c":"...","correcta":"B","voz_pregunta":"¿...? Opción A: x. Opción B: y. Opción C: z.",
     "voz_respuesta":"La respuesta correcta es la B: y. Dato breve. ¿Acertaste? Escríbelo en los comentarios."}]}
   En la voz, los números van con letra. El texto de cada opción empieza con "Opción A:", "Opción B:", "Opción C:".
5. ElevenLabs `creative_generate_speech`: 2 llamadas por video (10 al día), model_id eleven_v4, voice_id ojGau167OE7nUATM1xDa (Marto),
   generations_count 1, el mismo flow_id en todas. NUNCA repitas una llamada para reintentar (cobra dos veces).
   Los ganchos ya existen en ganchos/, no los generes.
6. `creative_get_flow_run_status` con todos los session_ids y `_save_result_to_file: true`, hasta que todos terminen.
7. `python3 diario.py render plan.json <archivo_resultado.json>`. Mira un fotograma de cada video antes de seguir
   (texto completo y respuesta correcta marcada en verde).
   El diseño vive en `diseno.py`: todo lo que hay que leer queda entre x=120 y x=960 porque los celulares recortan los lados.
8. `python3 diario.py media AAAA-MM-DD` (reemplaza la rama `media` de este repositorio; devuelve 5 enlaces).
9. Metricool `createScheduledPost` por video, hora según el paso 3, timezone America/Mexico_City, draft false, autoPublish true:
   providers tiktok, instagram, facebook en los 5; youtube SOLO en los videos de las 09:00 y las 18:00
   (en los de 12:00, 15:00 y 21:00 no pongas youtube ni youtubeData; prueba de 2 al día aprobada el 2027-01-01); text = pregunta + emoji + 5 hashtags (#quiz #trivia #tema ... #quizmania);
   tiktokData {title (máx. 90), isAigc true}; instagramData {type REEL}; facebookData {type REEL};
   youtubeData {title (máx. 100, termina en #Shorts), type short, privacy public, madeForKids false}; media [enlace].
   No pongas la respuesta en el texto.
10. Sube `usadas.csv` a la rama main (commit y push).
11. Si algo falla (créditos, permisos, descargas), no publiques nada a medias con errores: programa solo los videos correctos
    y avisa claramente qué faltó. Termina con un resumen corto en español: temas, preguntas, respuestas y horarios.
12. Antes de terminar, revisa con `getScheduledPosts` las publicaciones de ayer y de hoy. Si alguna red aparece con status ERROR,
    dilo en el resumen (red, video y motivo). No la vuelvas a publicar sin que la persona lo pida.
