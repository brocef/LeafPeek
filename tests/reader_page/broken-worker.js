// broken.mjs in a worker of a browser. The page hands it the pictures, since it may load only what lies beside it.
import { played } from "./broken.mjs";
import { programOf } from "./lib/reader/rust.js";

onmessage = async ({ data: { pictures, ...what } }) => {
  try {
    const shown = Object.fromEntries(await Promise.all(Object.entries(pictures).map(async ([name, png]) => {
      const picture = await createImageBitmap(png, { colorSpaceConversion: "none", premultiplyAlpha: "none" }), pen = new OffscreenCanvas(picture.width, picture.height).getContext("2d", { willReadFrequently: true });
      pen.drawImage(picture, 0, 0);
      return [name, pen.getImageData(0, 0, picture.width, picture.height)];
    })));
    const module = await WebAssembly.compileStreaming(fetch(new URL("leafpeek.wasm", location.href)));
    postMessage({ told: played(programOf, module, shown, what) });
  } catch (error) {
    postMessage({ failed: String(error?.stack ?? error) });
  }
};
