# Control de calidad (todo en verde antes de entregar)

## A. Fidelidad al estilo (hoja de contactos al lado de la referencia)
- [ ] Contorno ≈ 4 % del ancho de cabeza, casi negro, continuo.
- [ ] Cabeza 30-40 % del ancho en planos medios; 70-100 % en reacciones.
- [ ] Ojos óvalos negros; boca con rejilla de dientes en emociones fuertes.
- [ ] Brazos tubo + punto; piernas palo; sin dedos ni cuello; sombra de contacto.
- [ ] 3D con textura y relieve (cero superficies lisas); ≥ 10 objetos en tomas de entorno; 3 planos de profundidad.
- [ ] Contraste cálido/frío; un color dominante por escena; acento saturado.
- [ ] Fondo desenfocado en planos con 2D cercano; nítido en anchos.
- [ ] Grano + viñeta.

## B. Movimiento (medible)
- [ ] Cámara: `diagnose()` por movimiento → `interiorStops = 0`, `peakOverMean < 2`, `maxFrameStep < 8 %`.
- [ ] Ninguna clave con velocidad 0 ni influencia > 50 % (salvo `hold` intencionado).
- [ ] `drift` activo: velocidad entre movimientos 0.02-0.08 pantalla/s (comprobable con `tools/analyze_video.py` sobre tu render).
- [ ] Expresiones = swap de 1-2 f; poses con velocidad continua; overshoot ≤ 18 %.
- [ ] Whips de ~4 f con desenfoque suave (≥ 24 submuestras) y corte en el pico.

## C. Subtítulos y ritmo
- [ ] Centro y = 0.646 ± 0.03. Contorno grueso. Cambio instantáneo. Dorado en cifras/clave.
- [ ] Cada frase = cambio de plano o de cámara. Gancho en 2 s.
- [ ] Voz ~2.5-3 palabras/s; música a la mitad de volumen. *(audio: pendiente)*

## D. Contenido
- [ ] Hechos con fuente. Frases citadas = documentadas o claramente ficticias.
- [ ] Reglas de personas reales de `CLAUDE.md` cumplidas.
- [ ] Sin marcas de agua ni tarjetas de terceros. Sin escudos oficiales/patrocinadores.

## E. Técnico
- [ ] 1080×1920 @ 30 fps, H.264, yuv420p, sin fotogramas negros ni duplicados.
- [ ] Revisados a ojo: primer fotograma, cada corte/whip, último fotograma.
- [ ] Informe honesto: qué se midió, qué se vio a ojo, qué falló/queda pendiente.
