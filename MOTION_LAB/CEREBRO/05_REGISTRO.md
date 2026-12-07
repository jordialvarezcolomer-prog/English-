# Registro (memoria del proyecto)

## 2026-12-07 · Sesión 1 · análisis, cerebro y demo
**Entradas**: 3 vídeos (A fútbol, B y C fuga de prisión), curva JSON del usuario, enlace de artefacto de curvas (no accesible: «not found»).
**Hecho**
- Análisis fotograma a fotograma (hojas 1 fps, tiras 15 fps, fotogramas completos) + medición por código (cámara, cortes, color, subtítulo).
- 65 movimientos de cámara segmentados → **una sola curva**: `cubic-bezier(.40,.17,.63,.89)`; deriva basal 0.035-0.044/s.
- Diagnóstico de la curva del usuario: 4 claves con velocidad 0 + influencia 83 % = 3 pulsos, pico 6.16×, 70 % del tiempo casi parada. Arreglo A (2 claves + curva ref) y B (velocidad continua), ambos con prueba.
- Cerebro (`CEREBRO/`), biblioteca (`library.json` + 3 atlas generados), motor (`motion.mjs`, `character2d.mjs`), escena y render deterministas, **demo agrícola de 11.2 s** (576×1024).
**Lecciones**
- Un `Object.assign(mesh, {position})` falla (propiedad solo lectura en three.js): usar `.position.set`.
- El obturador del whip **no debe cruzar el corte** (mezcla dos planos → fantasma). Limitar submuestras a su lado del corte.
- Con ≥ 24 submuestras el whip se ve como desenfoque; con 10 y obturador de 2 f se ve como imágenes fantasma.
- Cabeza al 30-40 % del ancho exige cámara a ≈ 8-10 m de un personaje de 2.9 m de ancho de billboard con fov 31-34°.
- Contorno de referencia = casi negro limpio (la skill antigua decía «marrón ondulado»).
**Pendiente / dudas**
- Voz: el MP3 de ElevenLabs no pudo descargarse en la sesión (URL firmada denegada por permisos). Colocar `05_AUDIO/voice_farm.mp3` y ejecutar `python3 05_AUDIO/make_audio.py`.
- Calibrar muelles/overshoot de personaje con medición real (ahora PROPUESTA).
- El usuario debe confirmar si las 3 referencias son el estándar definitivo (aviso: son de otros creadores; solo estudio).
- Enlace de artefacto de curvas: pedir «Copiar chaves» de más curvas.

## Sesión 2 · mejoras («mejora todo esto primero»)
- Cámara: estimador validado con vídeo sintético; corregida la afirmación falsa de subestimación; whip = corte duro + desenfoque horizontal (medido).
- Personajes: cabeza/ojos/contorno calibrados por medición; lienzo del sprite ampliado a 768 px (**bug**: el torso inclinado de Mabel se recortaba al borde de la textura de 512 px).
- 3D: DOF real por z-buffer (`fx.mjs`), haces volumétricos + polvo; 8 escenarios nuevos (`scenes_extra.mjs`) y multitud instanciada.
- Biblioteca: 15/15 expresiones y 12/12 poses dibujadas.
- Audio: música + efectos procedurales y mezcla ffmpeg; subtítulos y cortes re-sincronizados a las marcas de palabra de la voz.
**Lecciones**: con `scene.background` definido, un pase transparente de personajes pinta el fondo opaco: poner `background = null` en ese pase. `MeshDepthMaterial` como `overrideMaterial` ignora alphaTest (los billboards deben ocultarse en el pase de profundidad).
