# Biblia de estilo

> Valores exactos y su procedencia: `estilo.json`. Aquí, el porqué.

## 1. La idea en una frase
**Un dibujo plano de dibujos animados pegado sobre un diorama 3D vivo.** El cerebro del espectador acepta la mezcla porque el 2D es *muy* simple (cabezón + palos) y el 3D es *muy* rico (luz, textura, profundidad, cámara que respira).

## 2. Personaje 2D (siempre igual de simple)
- **Cabeza grande en forma de huevo**, relleno crema plano (#f8f3e7) con un rubor suave (#f6cfc3) en pómulos/mentón. En plano medio ocupa **30-40 % del ancho** de pantalla; en primer plano de reacción, 70-100 %.
- **Contorno grueso casi negro** (#16080d), ≈ **4 % del ancho de la cabeza**, continuo, esquinas redondeadas.
- **Ojos = óvalos negros sólidos.** Sin brillos. El carácter lo dan los párpados (una línea gruesa encima) y las cejas.
- **Boca**: raya, sonrisa torcida, o **rejilla de dientes blancos en un óvalo negro** (con gotitas de saliva) para emoción fuerte.
- **Cuerpo = judía** de color vivo con un degradado lateral; detalles mínimos (botones, banda, corbata).
- **Brazos = tubos finos** con el contorno del color de la ropa y **un punto negro de mano**. Nada de dedos.
- **Piernas = dos palos finos**, largos en las tomas de fútbol, más cortos en las de interior.
- **Sombra de contacto** elíptica suave. El 2D recibe tinte de color del plano y viñeta, pero **nunca sombreado 3D**.
- Variedad de personajes = pelo, sombrero, objeto en mano, color de ropa, 1 rasgo (bigote, gafas, aparato dental). **Misma gramática siempre.**

## 3. Expresión
Cambio **duro** de 1-2 fotogramas, sincronizado con la palabra clave. Catálogo en `library.json → expressions`. Efectos de cara: estrellitas (mareo), gota de sudor, vapor + cara roja (ira). Parpadeo de 2 fotogramas cada ~3 s en reposo.

## 4. Escenario 3D
- **Siempre con volumen y luz propia**: luz cálida dominante + relleno frío (o al revés).
- **Texturas con relieve, suciedad y grano**: ladrillo, hormigón, madera con vetas, metal rayado, césped con bandas, polvo. Un plano liso = fallo.
- **≥ 10 objetos** legibles por toma de entorno y **3 planos de profundidad** (primer plano / medio / fondo).
- Luz volumétrica en haces con partículas de polvo cuando hay ventana o foco.
- Recurso narrativo estrella: el **corte de terreno** (sección) para mostrar lo que pasa «bajo tierra» o «dentro» de algo.
- Multitudes: miles de cabezas 2D diminutas **instanciadas**, que reaccionan en bloque.

## 5. Cámara (lo MEDIDO)
- **Nunca está quieta**: deriva basal de 0.035-0.044 pantalla/s (p90 ≈ 0.08).
- **Movimientos**: mediana 1.37 s (p10 0.65 – p90 2.78); pico de velocidad ≈ **1.4 × la media** y a mitad del recorrido (mediana 52 %; 68 % entre 35 y 65 %).
- **Una sola forma de curva** para todos los movimientos: `cubic-bezier(.40,.17,.63,.89)`; solo cambian duración y amplitud. Influencias efectivas 30-45 %.
- Empujes (push-in) de 6-12 % en planos medios; en reacciones, micro-push.
- **Transiciones**: whip de ~4 fotogramas (desenfoque direccional, corte en el pico), fundido cruzado de ~3 fotogramas con la cámara ya en marcha, o corte seco en la palabra clave.
- **Profundidad de campo**: fondo desenfocado cuando el 2D está cerca; todo nítido en tomas anchas.

## 6. Ritmo y narración
- Gancho en 2 s. Frases de 5-12 palabras, ~2.5-3 palabras/s. **Cada frase cambia de plano o de cámara.**
- Dato real + giro. Clímax con **inserto gráfico**: periódico en perspectiva, pantalla CCTV, cronómetro, cifra con lluvia de billetes, sello «RECORD».
- 30-60 s; la tarjeta final de TikTok de las referencias **no** se imita.

## 7. Subtítulos
- Centro vertical **y = 0.646** de la altura (medido en A y C: 0.646 y 0.647).
- Sans-serif ultra negra, relleno blanco, contorno negro muy grueso. Cambio instantáneo. 1-2 palabras (estilo C) o 2-4 (estilo A). **Dorado** (#ffd23f) para cifras y palabra clave.

## 8. Color
Contraste cálido/frío en cada plano, un color dominante por escena, un acento saturado. Paletas medidas en `estilo.json → color`. Grano fino + viñeta suave siempre.

## 9. Anti-reglas (si aparece alguno, rehacer)
- Colores planos sin textura en el 3D. · Cámara parada. · Velocidad 0 en claves intermedias. · Bocas interpoladas. · Personaje 2D con sombreado 3D o dedos. · Contorno fino o ondulado. · Fondo nítido tras una reacción en primer plano. · Subtítulo fuera de y≈0.646. · Plano sin punto de atención claro.

## 10. Idioma
Inglés británico (colour, football, pavement, “mum”). Tono: seco, irónico, un poco absurdo.

## 11. Divergencias detectadas respecto a la skill anterior
- Antes: «contorno marrón ondulado». Las 3 referencias adjuntas: **contorno casi negro, limpio**. → se sigue la referencia.
- Antes: «influencias de curva 82 %». Medido en la referencia: **30-45 %** y velocidad continua. → ver `07_ANALISIS_CURVAS.md`.
