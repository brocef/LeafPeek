// Objects in which a misspelt name is an error, and not undefined.

/** By this a helper says that it wants a value and the plugin did not. @internal */
export const FOR_A_HELPER: unique symbol = Symbol("for a helper");

/** JavaScript itself asks any object for these: `JSON.stringify` for the first, `await` for the second. */
const ASKED_ANYWAY = ["toJSON", "then"];

/**
 * What stands behind an object, as its prototype: reading a name that the object does not have comes here. The object itself is an ordinary one, so that `structuredClone` can copy it. It refuses a Proxy.
 *
 * `set`: what happens where something is written to a name that is not there. Without it the name is made, as on any object.
 */
export function behind(missing: (name: string) => unknown, { forHelper, set }: { forHelper?: (name: string, helper: string) => void; set?: () => never } = {}): object {
  return new Proxy(Object.create(null) as object, {
    get: (_, name) => {
      if (name === FOR_A_HELPER) return forHelper;
      if (typeof name === "symbol" || ASKED_ANYWAY.includes(name)) return undefined;
      return name in Object.prototype ? Reflect.get(Object.prototype, name) : missing(name);
    },
    ...(set && { set }),
  });
}
