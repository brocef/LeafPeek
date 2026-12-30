// Takes from a worker's scope every name that no plugin is promised, so that a plugin finds the same everywhere and does not come to rest on what a browser happens to have.
//
// THIS PROTECTS NOBODY. A name that is gone can be got back in ways that nobody has thought of. What keeps a plugin from the internet, the site and the player's data is the browser: the frame's `sandbox` and its policy, which
// hold for every worker in it (web/library/src/reader/plugins/frames.ts). The tests try each way out in a worker that still has all its names (tests/browser/plugin-ways-out.test.mjs).

/** Gives the names that could not be taken. */
export function takeAway(scope: object, kept: ReadonlySet<string>): string[] {
  const left: string[] = [];
  // Most names of a worker are properties of what its scope inherits from
  for (let of: object | null = scope; of !== null && of !== Object.prototype; of = Object.getPrototypeOf(of) as object | null) {
    for (const name of Object.getOwnPropertyNames(of)) {
      if (kept.has(name) || Reflect.deleteProperty(of, name)) continue;
      // Not to be looked at by its name: a getter that is asked on what it is inherited from throws
      if (Object.getOwnPropertyDescriptor(of, name)?.writable) (of as Record<string, unknown>)[name] = undefined;
      else left.push(name);
    }
  }
  return left;
}
