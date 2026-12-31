// What a page tells its test while it goes on, for tests/browser/page.mjs, which writes VISIT before this. It is loaded before the page's own script, so that it also hears when that one cannot be loaded.
{
  let steps = 0;
  const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify({ visit: VISIT, ...what }) }).then(() => {}, () => {}); // a test that has ended hears nothing any more
  /** What the page does next. Nobody has to wait for the promise: the test puts the steps in their order by their numbers. */
  globalThis.step = (what) => tell("/step", { number: (steps += 1), what });
  const uncaught = (what) => void tell("/uncaught", { what });
  // Heard on the way down, since the error of a script that cannot be loaded never comes up to the window.
  addEventListener("error", ({ target, error, message, filename, lineno }) => uncaught(target !== window ? `${target.src ?? target.href} could not be loaded` : `${error?.stack ?? message} (${filename}:${lineno})`), true);
  addEventListener("unhandledrejection", ({ reason }) => uncaught(`${reason?.stack ?? reason}`));
}
