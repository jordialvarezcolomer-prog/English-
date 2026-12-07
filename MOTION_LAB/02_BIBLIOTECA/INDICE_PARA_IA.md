# Índice de la biblioteca (para IA)

Datos: `library.json` (11 personajes, 15 expresiones, 12 poses, 28 props, 14 escenarios, 8 planos tipo, 7 movimientos, 8 curvas, 12 VFX, 4 transiciones). Cada entrada con `impl` ya tiene código; las demás son **pendientes de crear** (descritas con la referencia de dónde salen).

## Atlas visuales (míralos antes de crear)
| archivo | contenido | origen |
|---|---|---|
| `atlas/expressions.png` | las 10 expresiones implementadas, mismo personaje | generado de `03_MOTOR/character2d.mjs` (original) |
| `atlas/characters.png` | 4 variantes de personaje con la misma gramática | idem |
| `atlas/poses.png` | 6 poses implementadas | idem |
| `../ref/A_tree/sheets/*.png`, `../ref/C_full/sheets/*.png` | hojas de contacto 1 fps de las referencias (plano a plano) | estudio |
| `../ref/strips/*.png` | tiras a 15 fps: emerger del agujero, entrada del juvenil con whip, caída por el agujero | estudio |
| `../ref/full/*.png` | fotogramas a resolución completa para estudiar trazo y textura | estudio |
| `../data/*_camera*.png`, `../data/user_curve_analysis.png` | trazas de cámara medidas; comparación de curvas | medido |

## Cómo buscar
1. **Personaje** → `characters` por rol; si no hay, combina `drawCharacter({outfit,outfit2,hair,hairColor,hat,skin})`.
2. **Expresión** → `expressions` (implementadas arriba; las `pendiente` se añaden a `EXPRESSIONS` en `character2d.mjs` y a `atlas.html`).
3. **Escenario** → `sets`; el único construido en 3D es `farm_day` (`04_RENDER/farm_scene.mjs`). Para otro tema, crea `<tema>_scene.mjs` con la misma estructura (`buildWorld()` → `{scene, char2D, …}`).
4. **Plano y cámara** → `shots` + `curves`.
5. **Regenerar atlas**: `node tools/make_atlas.mjs`.

## Estado
Construido: motor de movimiento + pruebas, renderizador de personaje 2D (10 expresiones, 6 poses), escena 3D agrícola completa, render determinista con whip por submuestreo, DoF falso por capas, subtítulos, demo de 11.2 s.
Pendiente: estadio, vestuario, cabina, celda/cámara acorazada, periódico/inserto UI, multitud instanciada, 5 expresiones y 6 poses más, DoF real (bokeh), audio integrado, render a 1080×1920, vídeo de calibración contra la referencia.
