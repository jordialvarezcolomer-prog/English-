# Análisis de las 3 referencias

> Material de **estudio**. Las referencias son shorts de otros creadores (llevan su marca de agua). No se copian sus fotogramas, personajes ni guion.
> Cómo se midió: `tools/analyze_video.py` (flujo óptico LK + RANSAC → dx, dy, zoom por fotograma; cortes; k-means de color), `tools/extract_moves.py`, `tools/measure_style.py`; ffmpeg `scene` para ritmo de planos; inspección visual de hojas de contacto a 1 fps y tiras a 15 fps (`ref/sheets`, `ref/strips`).

## Qué son A, B y C
| id | tema | duración | notas |
|---|---|---|---|
| A_tree | Fútbol (fichaje de un juvenil, estadio nocturno en Lisboa 2003) | 65.5 s (61.5 + 4 s tarjeta TikTok) | estadio 3D + público 2D instanciado, vestuario, cabina de avión, periódico, lluvia de billetes |
| B_trim | Fuga de prisión (túnel hasta una cámara acorazada) | 50.2 s | **Es la misma historia que C**, versión recortada. Difiere en la animación de los primeros segundos (p. ej. 0-2 s: otra pose y otra palabra). Útil para ver variantes de un mismo guion |
| C_full | Fuga de prisión, versión completa | 59.3 s (55.3 + tarjeta) | 3D casi fotorrealista estilizado + presos 2D |

## A · línea de tiempo (aprox., segundos)
| t | plano | cámara / recurso |
|---|---|---|
| 0-1 | cenital sobre estadio nocturno; zoom a la pancarta del campo | zoom rápido de entrada, luz de focos |
| 1-6 | 3/4 alto sobre el campo; jugadores minúsculos en fila; pancarta «LISBOA 2003» | travelling con paralaje |
| 3-4 | exterior del autobús del equipo + 3 personajes sobre baldosas | corte seco, encuadre simétrico |
| 6-10 | ras de campo, 2-shot de jugadores con gesto aburrido; público 3D desenfocado | whip de entrada (9.47-9.60) |
| 10-12 | primer plano del protagonista: sonrisa irónica → dientes → saluda → guiño con lengua | **hard swap de boca en 1-2 f** (9.93-10.00) |
| 12-13 | cronómetro 0:05 → 0:30 sobre el césped | inserto UI, aguja animada |
| 14-17 | bajo ángulo, primer toque; regate; rival «volteado» con lengua | cámara siguiendo, DoF |
| 17-19 | banquillo: entrenador estalla (cara roja + vapor) → primer plano | corte a primer plano en la palabra clave |
| 20-24 | duelo, regates (step-over), cámara orbitando | movimientos mixtos pan+zoom |
| 24-30 | vestuario: golpe, estrellitas, botella de oxígeno verde | atrezo cómico + texto flotante |
| 30-37 | marcador, puertas rojas, entrenador lleva al chico al vestuario | travelling frontal |
| 38-42 | cabina de avión de pasillo largo: jugadores hablan sin parar | punto de fuga profundo, push-in |
| 43-52 | tres páginas de periódico en perspectiva: titular, foto 2D, cifra «£12,000,000», sello «RECORD», lluvia de billetes 3D | inserto gráfico; cámara deriva/zoom |
| 54-56 | vestuario: camiseta nº7 con destello y estrellas | pop con brillo |
| 57-61 | aéreo del estadio rojo → banquillo → campo «THE REST IS HISTORY» | cierre en espejo del inicio |

**Medidas A**: 46 eventos de cambio en 61.5 s (mediana 0.87 s, media 1.31 s; incluye barridos de cámara). 21 cortes duros detectados por flujo. Subtítulo y = 0.646.

## C · línea de tiempo (aprox., segundos)
| t | plano | cámara / recurso |
|---|---|---|
| 0-3 | celda clara: preso excava, el suelo se rompe, cae al agujero | haz de luz volumétrico, escombros, chispas |
| 3 | **corte de terreno** con el túnel | paneo vertical |
| 4-6 | fundido cruzado (3 f) a la cámara acorazada; la tapa de oro sale volando con grietas; el preso asoma | **match-move**: el empuje continúa a través del fundido |
| 6-7, 10-12 | calle y corte del terreno; el túnel recorre la ciudad | perspectiva larga |
| 8-11 | el preso roba: saco de dinero, carrito de lingotes | push-in lento |
| 13-14 | comedor: 3 presos con cartas, rejas al fondo, TV morada | travelling circular |
| 15-17 | pasillo de celdas con guardias, preso con gafas de sol y sudor | profundidad con rejas, cámara lateral |
| 18-21 | vuelve con dinero, **cae por el agujero** (rotación ≈ 90° en 6 f) | cámara sigue y baja |
| 21-30 | celda de noche (azul), compañero con taza, grieta incandescente, salida del túnel | luz azul + foco naranja (contraste cálido/frío) |
| 31-41 | guardias registran; sábanas, colchón destrozado; fiambrera a cuadros | encuadres cortos, barrotes turquesa |
| 42-43 | monitor CCTV «CAM 24» con el preso fantasma | inserto UI diegético |
| 44-47 | guardias deciden registrar por cabeza; corte de terreno otra vez | |
| 48-53 | puesto de rayos X con pantalla «CURRENCY 97 %» | escena de comedia, UI detallada |
| 53-55 | calle con hojas cayendo, los presos disfrazados con fiambreras | paralaje + partículas |

**Medidas C**: solo 2-3 cortes duros en 55 s; todo lo demás son **movimientos de cámara continuos + fundidos de ~3 f + whips de ~4 f**. Subtítulo y = 0.647.

## Qué hace que «se sienta» este estilo (síntesis)
1. **Contraste de abstracción**: 2D mínimo vs 3D rico.
2. **Cámara viva** con una única curva suave y velocidad continua; nunca se detiene.
3. **Expresión por intercambio duro**, pose por interpolación suave: sensación «dibujado a mano + animación limitada».
4. **Ritmo de edición** atado a la voz: cada frase = nuevo plano.
5. **Inserto gráfico** en el clímax (periódico, CCTV, cifra).
6. **Atrezo y textura** densos; luz con dirección.

## Colores medidos (k-means 12, ver `estilo.json`)
A: ink #16080d 22 %, crema #ebe4d3 12 %, #d0c2a9 11 %, césped #24d334 9 % / #42e94c 8 %, rojo #af020b 4 %.
C: #695f62, #bdbec0, #a19486, #4c3135, #3c4666, #1e254a, #11101f, #ebe7e0, oro #ddb989.

## Límites de este análisis (honestidad)
- Cámara: flujo óptico LK + RANSAC con máscara de tinta; **validado en vídeos sintéticos** (error de pico ≈ 0-3 %, ver `data/estimator_validation.json`). El supuesto anterior «el flujo óptico subestima empujes y whips» era **falso**: el problema era que los whips son cortes duros con desenfoque posterior, no movimientos. Forma de curva: 58 movimientos, Bézier mediana (.372,.182,.641,.884) con IC95 en `estilo.json`.
- Ritmo de planos: ffmpeg cuenta barridos de cámara como cambios. Para A el número real de planos es algo menor que 46.
- Cabezas/ojos/contorno: MEDIDOS en fotogramas completos (`data/head_measures.json`); cambio de expresión = 1 fotograma (medido). Poses: catalogadas mirando tiras a 15 fps; el rebote/overshoot de los muelles es PROPUESTA (el seguimiento falla por oclusión).
- No se analizó el audio de las referencias; el audio del proyecto es propio (procedural + voz generada).
