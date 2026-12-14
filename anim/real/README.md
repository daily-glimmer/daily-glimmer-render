# Realistische Videos (13:00 Erklärvideo, 19:00 positive News)

Ablauf je Video (Ordner anim/real/topics/<thema>/):
1. lines.txt – 6 Sätze Englisch (~420–460 Zeichen, 30–34 s).
2. Stimme: `python3 ../../glim4/tts.py <thema> "" 0.45` im Ordner anim/real/topics (erzeugt l0–l5.wav + tl.json).
3. Bilder: vidiq_image_generate (aspectRatio 9:16, setKind story, ohne model, 3 Bilder = 36 Credits) → s1.jpg … s3.jpg.
4. scenes.json – genau 6 Szenen (eine je Satz), Bilder dürfen wiederholt werden; Vorlagen: topics/reindeer, hare, aurora, taxol.
   Effekte: snow, water, ripple [y0,y1], sway, fog, spores, motes, glint, haze, swim [a,b]. Farben W/Y/G/R/B/P, max ~18 Zeichen/Zeile.
5. Render: `GLIM4=<repo>/anim/glim4 python3 ../../render_real.py scenes.json` (~3–4 Min, 2 parallel möglich).
6. Kontaktbogen bei 1.5/7.5/12/17/22/28 s prüfen.
7. Hosting: vidiq_video_upload localFile → `sh up.sh out.mp4 '<signierte URL aus dem Befehl>'` → vidiq_video_upload uploadId → videoUrl.
