---
name: videos-ia
description: "Videos IA — crea shorts verticales (YouTube Shorts/TikTok/Reels) de cualquier tema en el estilo medido del proyecto MOTION_LAB: personajes 2D planos (cabezón + palitos) sobre escenarios 3D con cámara viva y movimiento fluido. Úsala cuando el usuario envíe una idea de vídeo, pida un short, un guion, un personaje/escenario nuevo, o diga 'Videos IA'."
---

# Videos IA (versión alineada con el cerebro del repo)

Raíz del proyecto: la carpeta `MOTION_LAB/` (en el repo `jordialvarezcolomer-prog/English-`, o copiada a `C:\Users\Lenovo\Desktop\Videos\UK\MOTION_LAB\`). Todo lo que necesitas está dentro: **no dependas de rutas que no existan**; compruébalo con `ls` antes.

## Paso 0 (obligatorio)
Lee `MOTION_LAB/CLAUDE.md` → sigue su lista de lectura (biblia, `estilo.json`, análisis de referencias, biblioteca, análisis de curvas) y **mira con la herramienta de imágenes** los atlas y las hojas de `ref/`.

## Proceso
Sigue `CEREBRO/01_PROTOCOLO_IDEA_A_VIDEO.md` (10 pasos). El usuario aprueba el guion antes del montaje. Verifica datos con fuentes.

## Reglas clave (resumen; mandan CLAUDE.md y estilo.json)
- Curva de cámara única `ease('ref_camera')`; nunca velocidad 0 en claves intermedias ni influencia > 50 %; deriva siempre activa.
- Expresiones = swap duro 1-2 f; poses = velocidad continua.
- 3D con textura/relieve, ≥ 10 objetos, 3 planos de profundidad, DoF cuando el 2D está cerca.
- Subtítulos a y = 0.646, blanco con contorno negro grueso, dorado en clave.
- Personas reales: solo con las 5 condiciones de CLAUDE.md.
- No copiar nada de las referencias (fotogramas, personajes, guion, marca de agua).
- Informe final honesto: medido / visto a ojo / pendiente.

## Comandos
`npm install` · `npm test` · `node 04_RENDER/render_demo.mjs [--still t]` · `node tools/make_atlas.mjs` · `python3 tools/analyze_video.py ref/<x>`
