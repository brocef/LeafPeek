// Whole files in and out of the program's folder, for the tests: it takes and gives them in pieces (web/library/src/reader/keeping.ts, `Folder`).
const PIECE = 65_536; // as the program has them

/** @param size as `walk` says it */
export function readWhole(folder, path, size) {
  const bytes = new Uint8Array(size);
  for (let at = 0; at < size; at += PIECE) bytes.set(folder.read(path, at, Math.min(PIECE, size - at)), at);
  return bytes;
}

export function writeWhole(folder, path, bytes) {
  let at = 0;
  do folder.take(path, bytes.length, at, bytes.subarray(at, at + PIECE)); while ((at += PIECE) < bytes.length);
}
