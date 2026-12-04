export type Vec2 = [number, number];
export type Vec3 = [number, number, number];
export type Tone = 'normal' | 'laugh' | 'excited' | 'shout' | 'whisper' | 'sarcastic' | 'deadpan' | 'sad';
export type Anim = 'idle' | 'run' | 'sprint' | 'celebrate' | 'shrug' | 'point' | 'fall' | 'dance' | 'panic' | 'wave';

export type Actor = {
  id: string;
  kind: 'home' | 'away' | 'suit' | 'ref' | 'keeper' | 'coat';
  at: Vec2;
  to?: Vec2;
  anim?: Anim;
  hair?: 'none' | 'one' | 'blond' | 'dark' | 'red';
  hat?: 'bucket' | 'umbrella';
  num?: number;
  scale?: number;
  face?: Vec2; // look-at point (x,z) when not moving
  start?: number; // 0..1 fraction of the scene when the movement starts
  end?: number; // 0..1 fraction of the scene when it ends
  skin?: string;
};

export type Prop = {
  type: 'goal' | 'sign' | 'bucket' | 'puddle' | 'cone';
  at: Vec2;
  rot?: number;
  text?: string;
  size?: Vec2;
  color?: string;
  textColor?: string;
  y?: number;
  appear?: number; // fraction when it pops in
};

export type BallPath = { from: Vec3; to: Vec3; arc?: number; start?: number; end?: number };

export type CamPreset = 'wide' | 'mid' | 'close' | 'top' | 'low' | 'side' | 'orbit';
export type Cam = {
  preset?: CamPreset;
  focus?: Vec2;
  focusTo?: Vec2;
  pos?: Vec3; look?: Vec3; posTo?: Vec3; lookTo?: Vec3;
  shake?: number; fov?: number;
};

export type Scene = {
  id: string;
  say: string; // what the TTS reads (with [audio tags])
  tone?: Tone;
  caption?: string; // {y|yellow} {r|red} {b|blue} {g|green}
  clock?: string; // "3'" => shows scoreboard
  score?: [number, number];
  big?: { text: string; color?: string };
  tag?: { actor: string; text: string; sub?: string; subColor?: string };
  cam?: Cam;
  cast?: Actor[];
  props?: Prop[];
  ball?: BallPath;
  rain?: boolean;
  crowd?: 'calm' | 'jump';
  fx?: 'flash' | 'shake';
  sfx?: 'whistle' | 'roar' | 'fail';
  pad?: number; // seconds of silence after the line
};

export type Team = { name: string; short: string; shirt: string; shorts: string; socks: string };
export type Episode = {
  title: string;
  home: Team;
  away: Team;
  scenes: Scene[];
};
export type Timing = { from: number; frames: number; audio: string | null };
export type EpisodeProps = { episode: string; data?: Episode; timings?: Timing[] };
