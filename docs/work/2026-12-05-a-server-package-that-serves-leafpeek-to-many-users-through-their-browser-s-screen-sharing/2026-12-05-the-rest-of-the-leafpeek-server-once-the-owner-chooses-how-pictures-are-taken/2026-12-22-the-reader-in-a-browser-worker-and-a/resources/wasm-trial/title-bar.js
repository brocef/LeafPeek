// How many rows of a shared picture are the window's title bar. Told from the picture's size alone, since the browser says nothing about it.
const SIZES = [[1024, 768], [1280, 720], [1366, 768], [1920, 1080], [1920, 1200], [2560, 1440]]; // the game's windows (docs/compatibility.md)
const SCALES = [1, 2]; // 2: a Retina screen, which shows each pixel of the game as four
// The only bars seen in kept pictures are a Mac's: 28 rows at 1366 × 796, and 56 at 2732 × 1592 (scale 2). A little room is left for other systems.
const LEAST = 24, MOST = 36; // rows, times the scale

/** `byHand`: the number of `--title-bar`, or null. Gives the rows to cut, and whether the size is one that is known, with a bar or without. */
export function titleBar(width, height, byHand = null) {
  if (byHand !== null) return { rows: byHand < height ? byHand : 0, known: true };
  const rows = new Set();
  for (const scale of SCALES) for (const [w, h] of SIZES) {
    if (width !== w * scale) continue;
    const over = height - h * scale;
    if (over === 0) return { rows: 0, known: true };
    if (over >= LEAST * scale && over <= MOST * scale) rows.add(over);
  }
  return rows.size === 1 ? { rows: [...rows][0], known: true } : { rows: 0, known: false };
}
