# Análisis de curvas de movimiento

## 1. Tu curva (JSON del usuario)
`duracao_s 1, 30 fps, 4 claves bézier en t = 0, .333, .667, 1 con valores 0, 33.3, 66.7, 100 %.`
Todas las claves tienen **velocidad 0** (entrada y salida); influencias: salida 82.5 %, entrada 85 %.

Reproducido y medido con `tools/analyze_user_curve.py` y `03_MOTOR/motion.test.mjs` (`aeSegment` + `diagnose`):

| métrica | tu curva | referencia (mediana) | 2 claves + curva ref | 4 claves, vel. continua |
|---|---|---|---|---|
| pico / velocidad media | **6.16×** (614 %/s en t = .83 s; coincide con tu «pico 615 en 83 %») | 1.4× | 1.40× | 1.33× |
| paradas interiores | **4** (velocidad ≈ 0.2 %/s en .333 y .667) | 0 | 0 | 0 |
| % del tiempo casi parada (< 15 % del pico) | **70 %** | ≈ 0 | 0 | 3.5 % |
| mayor salto en un fotograma (30 fps) | **12.6 %** del recorrido | 4.7 % | 4.7 % | 4.4 % |

### Por qué no es fluida (3 causas)
1. **Velocidad 0 en las claves intermedias.** Cada tramo arranca y frena a cero: el movimiento va a tirones de tres golpes por segundo («pulsos»), aunque los valores sean una rampa lineal perfecta.
2. **Influencia 82-85 %.** Con asas casi tan largas como el tramo, el Bézier equivale a `cubic-bezier(.83, 0, .15, 1)`: casi toda la distancia se recorre en el último 20 % del tramo. La curva es un «latigazo»: pico de 6× la media.
3. **Quedan pocos fotogramas útiles.** A 30 fps, un tramo de 0.333 s son 10 fotogramas; con ese perfil 7 son casi invisibles y 3 hacen todo el trabajo (saltos de 12 % por fotograma → se percibe estroboscópico).

### Arreglos (ambos probados en `motion.test.mjs`)
- **A. Dos claves + curva de la referencia**: `cubic-bezier(.40,.17,.63,.89)` (`ease('ref_camera')`). Pico 1.4× la media.
- **B. Conservar las claves intermedias** pero con **velocidad continua** (`track()`, Hermite monótono PCHIP): la velocidad en cada clave = media ponderada de las pendientes vecinas (≈ 100 %/s aquí); extremos con velocidad 0 para arrancar y frenar suave. Pico 1.33×.
- Si usas After Effects/Premiere a mano: en las claves intermedias fija **velocidad = pendiente media** (no 0) e **influencia 33 %**; en los extremos, influencia ≤ 45 %.

## 2. Qué dice la referencia (65 movimientos de cámara medidos)
- Forma única: **`cubic-bezier(.40,.17,.63,.89)`** (mediana; tercio lento `.42,.21,.64,.85`, medio `.30,.14,.62,.89`, rápido `.40,.16,.63,.92`).
- Pico en el **52 %** del recorrido (68 % de movimientos entre 35 % y 65 %): casi simétrica, ligeramente más larga la frenada.
- Duración mediana 1.37 s (0.65 – 2.78); velocidad pico mediana 0.28 pantalla/s.
- **Deriva basal** 0.035-0.044 pantalla/s entre movimientos: la cámara respira siempre.
- Whip ≈ 4 fotogramas (observado): `cubic-bezier(.55,0,1,1)` (entrada; la salida es su espejo, así el corte cae en el pico de velocidad) + 32 submuestras de obturador al renderizar (PROPUESTA calibrada en la demo).

## 3. Reglas de oro de movimiento
1. Una curva por movimiento; solo claves donde cambia la **intención**, nunca para «puntuar» un movimiento continuo.
2. **Velocidad continua** en claves intermedias. Si el objeto debe parar de verdad, usa `hold:true` y una pausa ≥ 0.25 s.
3. Pico ≤ 1.6× la media para cámara; hasta 3× para golpes de personaje (kick/overshoot) y siempre con muelle de retorno.
4. Expresiones: **swap** (sin interpolar). Poses y cámara: interpolar.
5. Anticipación (retroceso 5-10 %) solo en acciones de personaje, no en cámara.
6. Entre movimientos: `drift()` ± 0.04.
7. Antes de entregar: `diagnose(f)` del movimiento → `interiorStops = 0`, `peakOverMean < 2`, `maxFrameStep < 8 %`.

## 4. Pendiente
- No pude abrir el enlace del artefacto que enviaste (`claude.ai/artifact/H2ECMZ…` → «not found» desde esta sesión). Si tienes más curvas, pásalas como el JSON de arriba («Copiar chaves») y las audito igual.
