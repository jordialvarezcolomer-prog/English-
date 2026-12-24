import SYNC from './sync.json';
export const FPS = 60;
export const DURATION_S = 60.5;
export const TOTAL = FPS * DURATION_S; // 3630

/** SYNC. The choreography (scenes, cameras) is written on the script's original marks ("story time").
 *  `warp` maps the recorded voice (video time) onto it; the anchor pairs [video, story] live in sync.json.
 *  `from`/`to` below are story time; subtitles use the word times of the recording (words.json). */
export const warp = (v: number) => {
  const k = SYNC as [number, number][];
  let i = 0; while (i < k.length - 2 && v >= k[i + 1][0]) i++;
  return k[i][1] + ((v - k[i][0]) / (k[i + 1][0] - k[i][0])) * (k[i + 1][1] - k[i][1]);
};
export type Line = {from: number; to: number; text: string; key: string[]};
export const LINES: Line[] = [
  {from: 0, to: 4, text: "How do you press in 7-a-side without running like headless chickens?", key: ["press", "headless", "chickens"]},
  {from: 4, to: 7, text: "If one man jumps alone, two passes take him out.", key: ["one", "alone", "two", "out"]},
  {from: 7, to: 10, text: "And it's less than half an 11-a-side pitch.", key: ["half", "11-a-side"]},
  {from: 10, to: 12, text: "First, the trap:", key: ["trap"]},
  {from: 12, to: 16, text: "your striker blocks the centre-back, so the keeper only has one full-back.", key: ["striker", "centre-back", "full-back"]},
  {from: 16, to: 19, text: "That pass is the trigger: everybody jumps at once!", key: ["trigger", "everybody", "once"]},
  {from: 19, to: 23, text: "The midfielder on that side presses in a curve, cutting off the inside pass.", key: ["midfielder", "curve", "inside"]},
  {from: 23, to: 27, text: "The touchline is an extra defender: nobody gets out that way.", key: ["touchline", "defender", "nobody"]},
  {from: 27, to: 31, text: "The striker blocks the pass back, and the other midfielder marks theirs.", key: ["striker", "back", "marks"]},
  {from: 31, to: 35, text: "And your three defenders push up to halfway, leaving no gaps.", key: ["three", "push", "gaps"]},
  {from: 35, to: 39, text: "The far full-back? Leave him: that's the hardest pass.", key: ["full-back", "Leave", "hardest"]},
  {from: 39, to: 44, text: "No pass, no space, they lose it, and you're one pass from goal.", key: ["lose", "goal"]},
  {from: 44, to: 49, text: "They get out? Don't chase: everyone drops back and goes again.", key: ["Don't", "chase", "back"]},
  {from: 49, to: 54, text: "So pressing isn't running more: it's running all at once.", key: ["more", "all", "once"]},
  {from: 54, to: 58, text: "For me, the striker is the key: if he doesn't jump, nobody does.", key: ["key", "striker", "nobody"]},
  {from: 58, to: 61, text: "Comment which position you play.", key: ["Comment", "position"]},
];
