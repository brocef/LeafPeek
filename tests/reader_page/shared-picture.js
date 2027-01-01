// A canvas in the place of the game's window, for the pages of the tests. Nothing of a screen is taken.
/** A share whose window holds this picture, drawn anew each 100 ms, so that the stream gives pictures although nothing changes. */
export async function sharedPicture(address) {
  const picture = new Image();
  picture.src = address;
  await picture.decode();
  const canvas = Object.assign(document.createElement("canvas"), { width: picture.width, height: picture.height }), pen = canvas.getContext("2d", { colorSpace: "srgb" });
  const draw = () => pen.drawImage(picture, 0, 0);
  draw();
  const drawing = setInterval(draw, 100), track = canvas.captureStream().getVideoTracks()[0];
  let end;
  const ended = new Promise((settle) => (end = settle));
  const stop = () => { clearInterval(drawing); track.stop(); end("page"); };
  return { pictures: new MediaStreamTrackProcessor({ track }).readable, browser: "Google Chrome 159 on Win32", ended, stop, source: () => ({ surface: "window", scale: 1 }) };
}
