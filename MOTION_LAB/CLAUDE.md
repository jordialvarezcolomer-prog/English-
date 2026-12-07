# MOTION_LAB · cerebro del proyecto «Videos IA»

Convierte **cualquier idea** (fútbol, agricultura, ciencia, historia…) en un short vertical con el mismo estilo:
**personajes 2D planos (cabezón + palitos) sobre escenarios 3D con textura, luz y cámara siempre en movimiento**.

El usuario habla español y es principiante: tú haces todo el trabajo técnico, pasos cortos, una pregunta cada vez.
El vídeo se entrega en inglés británico (público UK) salvo que pida otro idioma. Derivados: título + 3-5 hashtags.

## Lee esto antes de crear nada (obligatorio)
1. `CEREBRO/LEEME.md` → mapa del cerebro.
2. `CEREBRO/00_BIBLIA_DE_ESTILO.md` + `CEREBRO/estilo.json` (fuente de verdad; cada valor dice si es MEDIDO / OBSERVADO / PROPUESTA).
3. `CEREBRO/06_ANALISIS_REFERENCIAS.md` → plano a plano de los 3 shorts de referencia.
4. `02_BIBLIOTECA/INDICE_PARA_IA.md` y `02_BIBLIOTECA/library.json` → personajes, expresiones, poses, props, escenarios, planos, curvas. **Reutiliza antes de crear.**
5. `CEREBRO/07_ANALISIS_CURVAS.md` → por qué los movimientos del usuario no eran fluidos y cómo se arreglan.
6. Mira los fotogramas de referencia (`ref/*/sheets/*.png`, `ref/strips/*.png`, `ref/full/*.png`) con la herramienta de imágenes. Son material de estudio: **nunca copies sus fotogramas, personajes, guion ni marcas de agua**.

## Flujo (detalle en `CEREBRO/01_PROTOCOLO_IDEA_A_VIDEO.md`)
idea → ficha (`03_PLANTILLAS/idea.plantilla.json`) → traducción al estilo (`02_TRADUCTOR_DE_TEMAS.md`) → guion (el usuario lo aprueba) → lista de planos (`planos.plantilla.json`) → recursos nuevos (solo los que falten) → montaje (`04_RENDER/demo_*.mjs`) → audio → render → QA (`04_CONTROL_CALIDAD.md`) → entrega → anotar en `05_REGISTRO.md`.

## Motor y comandos (Linux/macOS/Windows con Node ≥ 20)
```bash
npm install                                  # three.js
npm test                                     # pruebas del motor de movimiento (03_MOTOR/motion.test.mjs)
node 04_RENDER/render_demo.mjs --still 4.6   # un fotograma suelto a 04_RENDER/out/still_4.60.png
node 04_RENDER/render_demo.mjs               # vídeo completo → 04_RENDER/out/demo_farm.mp4 (necesita ffmpeg + playwright/chromium)
python3 05_AUDIO/make_audio.py               # música+efectos procedurales y mezcla → demo_farm_audio.mp4 (usa 05_AUDIO/voice_farm.mp3 si existe; música/efectos a la MITAD de la voz)
node tools/render_scenes.mjs [nombre]        # stills de los escenarios 3D de la biblioteca → 02_BIBLIOTECA/atlas/scenes/
node tools/make_atlas.mjs                    # atlas de expresiones, personajes y poses
python3 tools/analyze_video.py ref/<carpeta>   # cortes, cámara, paleta de un vídeo de referencia
python3 tools/extract_moves.py                 # segmenta movimientos de cámara y ajusta Béziers
python3 tools/analyze_user_curve.py            # diagnostica una curva de claves del usuario
```

## Reglas que nunca se rompen
- **Estilo = las 3 referencias + `estilo.json`.** No improvises valores ni mezcles otro estilo. Un cambio de estilo solo si el usuario lo pide; entonces se actualizan `estilo.json`, la biblia y el código **a la vez**.
- **Movimiento:** toda animación de cámara usa `03_MOTOR/motion.mjs`. Prohibido «velocidad 0 en cada clave» y prohibido influencia > 50 % (ver `07_ANALISIS_CURVAS.md`). La cámara nunca está quieta (`drift`).
- **Expresiones:** cambio duro en 1-2 fotogramas. **Poses:** interpoladas con velocidad continua.
- **Efectos:** profundidad de campo = `04_RENDER/fx.mjs#DOF` (z-buffer real, nunca desenfoque por capas); luz = `shaft()` + `dust()`; whip = corte duro + `hblur` de 3-6 fotogramas (medido), no giro de cámara.
- **Texturas:** nada plano en el 3D: relieve + suciedad + grano. ≥10 objetos legibles en tomas de entorno; 3 planos de profundidad; fondo desenfocado cuando el 2D está cerca.
- **Subtítulos:** centro vertical y = 0.646 del alto, blanco con contorno negro grueso, cambio instantáneo, dorado para cifra/palabra clave.
- **Personas reales:** sí, como protagonistas dibujados en el estilo (nombre real + rasgos reconocibles), con estas condiciones: (1) solo hechos verificados con fuente; si es dudoso, «según…» o no se usa; (2) no inventar frases ni motivos como reales; (3) nada de delitos, enfermedades o vida privada inventados; (4) tono respetuoso (muertes, lesiones, sanciones); (5) ni fotos ni retratos fotorrealistas, nunca suplantar su voz. Escudos oficiales y patrocinadores: no; equipaciones genéricas inspiradas en el club.
- **Honestidad:** en el informe final di qué se midió, qué se miró a ojo y qué no se pudo hacer.
