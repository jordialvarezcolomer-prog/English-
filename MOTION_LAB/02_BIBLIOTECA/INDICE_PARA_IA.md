# Índice de la biblioteca (para IA)

Datos: `library.json` (11 personajes, 15 expresiones, 12 poses, 28 props, 14 escenarios, 8 planos tipo, 7 movimientos, 8 curvas, 12 VFX, 4 transiciones). Cada entrada con `impl` ya tiene código; las demás son **pendientes de crear** (descritas con la referencia de dónde salen).

## Atlas visuales (míralos antes de crear)
| archivo | contenido | origen |
|---|---|---|
| `atlas/expressions.png` | las 15 expresiones implementadas, mismo personaje | generado de `03_MOTOR/character2d.mjs` (original) |
| `atlas/characters.png` | 4 variantes de personaje con la misma gramática | idem |
| `atlas/scenes/*.png` (+ `_contact.png`) | estadio con multitud, vestuario, celda día/noche, cámara acorazada, subsuelo, periódico, pantalla CCTV | `04_RENDER/scenes_extra.mjs` |
| `atlas/poses.png` | 12 poses implementadas | idem |
| `../ref/A_tree/sheets/*.png`, `../ref/C_full/sheets/*.png` | hojas de contacto 1 fps de las referencias (plano a plano) | estudio |
| `../ref/strips/*.png` | tiras a 15 fps: emerger del agujero, entrada del juvenil con whip, caída por el agujero | estudio |
| `../ref/full/*.png` | fotogramas a resolución completa para estudiar trazo y textura | estudio |
| `../data/*_camera*.png`, `../data/user_curve_analysis.png` | trazas de cámara medidas; comparación de curvas | medido |

## Cómo buscar
1. **Personaje** → `characters` por rol; si no hay, combina `drawCharacter({outfit,outfit2,hair,hairColor,hat,skin})`.
2. **Expresión** → `expressions` (implementadas arriba; las `pendiente` se añaden a `EXPRESSIONS` en `character2d.mjs` y a `atlas.html`).
3. **Escenario** → `sets`; construidos: `farm_day` (`farm_scene.mjs`) y `stadium/locker_room/cell_day/cell_night/vault/underground/newspaper/screenInsert` + `crowd()` (`scenes_extra.mjs`); faltan plane_cabin, bank_street, canteen, cell_block, xray_checkpoint y la cenital del estadio. Regenerar stills: `node tools/render_scenes.mjs`. Para otro tema, crea `<tema>_scene.mjs` con la misma estructura (`buildWorld()` → `{scene, char2D, …}`).
4. **Plano y cámara** → `shots` + `curves`.
5. **Regenerar atlas**: `node tools/make_atlas.mjs`.

## Estado
Construido: motor de movimiento + pruebas; personaje 2D (15 expresiones, 12 poses, props: taza, pala, saco); escena agrícola + 8 escenarios nuevos + multitud instanciada; DOF real por profundidad; luz volumétrica y polvo; whip como corte + desenfoque medido; audio procedural y mezcla; render determinista.
Pendiente: 5 escenarios (cabina de avión, calle del banco, comedor, bloque de celdas, control de rayos X) y la cenital del estadio; voz real mezclada (falta el MP3); render a 1080×1920; calibrar overshoot de poses con medición; más curvas del usuario (artefacto no accesible).
