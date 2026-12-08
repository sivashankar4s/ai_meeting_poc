// How far the mouth is open (0..1), from the loudness of the interviewer's voice (0..1).
export const SILENCE = 0.08; // at or below this the mouth is closed
export const FULL = 0.22; // at or above this it is fully open; recorded speech reads about 0.12..0.22
const ATTACK_MS = 30;
const RELEASE_MS = 40; // closed within 0.2 s of silence

export function nextOpening(previous: number, level: number, elapsedMs: number): number {
  const target = Math.min(Math.max(((level || 0) - SILENCE) / (FULL - SILENCE), 0), 1);
  const time = target > previous ? ATTACK_MS : RELEASE_MS;
  const next = previous + (target - previous) * (1 - Math.exp(-Math.max(elapsedMs, 0) / time));
  return target === 0 && next < 0.02 ? 0 : next;
}
