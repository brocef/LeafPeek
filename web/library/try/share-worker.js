// The plain page's worker: takes the newest picture at most twice a second, tells its size and draws it small.
import { NewestPicture } from "../dist/share/index.js";

const PACE = 500; // milliseconds between two pictures; a real reader keeps its own pace
let seen = null;

function follow(pictures) {
  let count = 0, size = "", takenAt = -Infinity;
  const newest = new NewestPicture(pictures, {
    arrived() {
      if (performance.now() - takenAt < PACE) return;
      const picture = newest.take();
      takenAt = performance.now();
      count += 1;
      const now = `${picture.displayWidth} × ${picture.displayHeight}`;
      seen.getContext("2d").drawImage(picture, 0, 0, seen.width, seen.height);
      picture.close();
      postMessage({ count, size: now, resized: now !== size });
      size = now;
    },
    ended(error) {
      seen.getContext("2d").clearRect(0, 0, seen.width, seen.height); // the page keeps no picture
      postMessage({ ended: true, count, error: error && String(error) }); // no reading is under way: arrived() finishes its own
    },
  });
}

onmessage = ({ data }) => {
  if (data.seen) seen = data.seen;
  else follow(data.pictures);
};
