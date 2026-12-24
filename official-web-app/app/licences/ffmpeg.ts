// What FFmpeg's licence asks to be shown, for the page's own text. test/plain/licences.test.ts compares it with the reader's list of parts.
export const FFMPEG = {
  version: "4.4.1",
  source: "https://github.com/FFmpeg/FFmpeg/archive/refs/tags/n4.4.1.tar.gz",
  recipe: "https://github.com/pyodide/pyodide-recipes/tree/314-20260911/packages/libffmpeg",
};

/** FFmpeg is compiled into OpenCV's one file, so whoever changes it needs these too. */
export const OPENCV = {
  source: "https://files.pythonhosted.org/packages/17/06/68c27a523103dad5837dc5b87e71285280c4f098c60e4fe8a8db6486ab09/opencv-python-4.11.0.86.tar.gz",
  recipe: "https://github.com/pyodide/pyodide-recipes/tree/314-20260911/packages/opencv-python",
};
