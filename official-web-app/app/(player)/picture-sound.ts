// How the player notices, behind the game, that the picture was taken: a short sound, and the title of the tab. The browser makes the sound itself, so nothing is loaded.
import { TAKEN_TITLE } from "./report-picture-words.ts";

let context: AudioContext | undefined;

/** Called in the player's press, since browsers let a page sound only after one. */
export function prepareSound(): void {
  try {
    context ??= new AudioContext();
    void context.resume().catch(() => undefined);
  } catch {
    // a browser or a computer without sound
  }
}

function sound(): void {
  if (context?.state !== "running") return;
  const tone = context.createOscillator(), loudness = context.createGain(), now = context.currentTime;
  tone.frequency.value = 880;
  loudness.gain.setValueAtTime(0.2, now);
  loudness.gain.exponentialRampToValueAtTime(0.001, now + 0.3); // it fades, so that it does not click
  tone.connect(loudness).connect(context.destination);
  tone.start(now);
  tone.stop(now + 0.3);
}

/** The picture was taken. The title says so until the player looks at the page again. */
export function tellTaken(withSound: boolean): void {
  if (withSound) sound();
  if (document.hasFocus() || document.title === TAKEN_TITLE) return;
  const before = document.title;
  document.title = TAKEN_TITLE;
  addEventListener("focus", () => { document.title = before; }, { once: true });
}
