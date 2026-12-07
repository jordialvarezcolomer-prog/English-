# Protocolo: de idea a vídeo (10 pasos)

0. **Preparación (siempre)**: lee `CLAUDE.md`, `estilo.json`, `INDICE_PARA_IA.md`; mira ≥ 3 hojas de `ref/*/sheets` y `ref/strips`.
1. **Ficha de idea** (`03_PLANTILLAS/idea.plantilla.json`): tema, mensaje, gancho de 2 s, tono «dato real + giro». **Verifica datos con fuentes**; lo dudoso se dice «según…» o se omite.
2. **Traducción al estilo** (`02_TRADUCTOR_DE_TEMAS.md`): protagonistas (rol + pelo/sombrero + objeto en mano), escenarios 3D con luz definida, 3 objetos clave, contraste cálido/frío, giro visual, inserto gráfico del clímax. Lista lo que falta en la biblioteca.
3. **Guion** (`guion.plantilla.md`): 30-60 s, inglés UK, frases de 5-12 palabras, ~2.5-3 palabras/s. **El usuario lo aprueba.**
4. **Lista de planos** (`planos.plantilla.json`): un plano o cambio de cámara por frase; un solo punto de atención por plano; tipo de plano + curva de la biblioteca; transición (whip / fundido / corte).
5. **Recursos nuevos** solo si faltan, cumpliendo la biblia (≥ 10 objetos, textura con relieve, 3 planos de profundidad). Añádelos a `library.json` con su `impl`.
6. **Montaje**: copia `04_RENDER/demo_farm.mjs` → `demo_<tema>.mjs` y `farm_scene.mjs` → `<tema>_scene.mjs`. Define `SHOTS` (cámara con curvas de `motion.mjs`), animación de personajes (expresión swap + `track` de pose + `kick`), subtítulos (`SUBS`), DoF por plano (`DOF`), whips.
7. **Audio**: voz (TTS o locución del usuario) + música a la mitad del volumen de la voz + efectos (whoosh en whips, «pop» en swaps clave). Los tiempos por palabra alimentan `SUBS`. *(Pendiente de integrar al render.)*
8. **Render y QA**: `render_demo.mjs`; pasa `04_CONTROL_CALIDAD.md` entero con hoja de contactos al lado de la referencia.
9. **Entrega**: MP4 + título + 3-5 hashtags + resumen honesto (qué se midió, qué se miró a ojo, qué falló).
10. **Memoria**: lecciones en `05_REGISTRO.md`. Si el usuario corrige el estilo → actualizar **a la vez** `estilo.json`, biblia y código.
