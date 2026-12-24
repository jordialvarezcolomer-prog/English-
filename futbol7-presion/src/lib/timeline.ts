export const FPS = 60;
export const DURATION_S = 61;
export const TOTAL = FPS * DURATION_S; // 3660

/** SYNC MARKS. When the voice-over is recorded, only the numbers in this file need to move. */
export type Line = {from: number; to: number; text: string; key: string[]};
export const LINES: Line[] = [
  {from: 0, to: 4, text: '¿Cómo se presiona en fútbol 7 sin correr como pollos sin cabeza?', key: ['presiona', 'pollos', 'cabeza']},
  {from: 4, to: 7, text: 'Si salta uno solo, con dos pases lo dejan fuera.', key: ['uno', 'solo', 'dos', 'fuera']},
  {from: 7, to: 10, text: 'Y eso que el campo es menos de la mitad que el de fútbol 11.', key: ['mitad', '11']},
  {from: 10, to: 12, text: 'Primero, la trampa:', key: ['trampa']},
  {from: 12, to: 16, text: 'tu delantero tapa al central, y al portero solo le queda un lateral.', key: ['delantero', 'central', 'lateral']},
  {from: 16, to: 19, text: 'Ese pase es la señal: ¡saltáis todos a la vez!', key: ['señal', 'todos', 'vez']},
  {from: 19, to: 23, text: 'El medio de ese lado va a por él en curva para cerrarle el pase por dentro.', key: ['medio', 'curva', 'dentro']},
  {from: 23, to: 27, text: 'La banda es un defensa más: por ahí no sale nadie.', key: ['banda', 'defensa', 'nadie']},
  {from: 27, to: 31, text: 'El delantero tapa la vuelta al portero, y el otro medio se pega al mediocentro.', key: ['delantero', 'portero', 'mediocentro']},
  {from: 31, to: 35, text: 'Y tus tres defensas suben hasta el mediocampo para no dejar huecos.', key: ['tres', 'suben', 'huecos']},
  {from: 35, to: 39, text: '¿Y el lateral del otro lado? Déjalo solo: es el pase más difícil.', key: ['lateral', 'solo', 'difícil']},
  {from: 39, to: 44, text: 'Sin pase y sin espacio, la pierde, y estás a un pase del gol.', key: ['pierde', 'gol']},
  {from: 44, to: 49, text: '¿Que se escapan? No persigas: todos atrás y a empezar otra vez.', key: ['No', 'persigas', 'atrás']},
  {from: 49, to: 54, text: 'Así que presionar no es correr más: es correr todos a la vez.', key: ['más', 'todos', 'vez']},
  {from: 54, to: 58, text: 'Para mí, la clave es el delantero: si él no salta, no salta nadie.', key: ['clave', 'delantero', 'nadie']},
  {from: 58, to: 61, text: 'Comenta en qué posición juegas tú.', key: ['Comenta', 'posición', 'tú']},
];
