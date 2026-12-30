// Objects in which a misspelt name is an error, and not undefined.

/** By this a helper says that it wants a value and the plugin did not. @internal */
export const FOR_A_HELPER: unique symbol = Symbol("for a helper");

/** By this Node asks an object how to print it. @internal */
export const FOR_PRINTING: unique symbol = Symbol.for("nodejs.util.inspect.custom") as never;

/**
 * What the language, Node and programs for tests ask of any object, to learn what it is: `JSON.stringify` for "toJSON", `await` for "then", Node's `console.log` and `assert` for "href", and vitest and
 * Jest for the others and for names that begin with $$, @@ or _. No field of LeafPeek's has such a name.
 */
const ASKED_ANYWAY = /^(?:toJSON|then|href|asymmetricMatch|nodeType|tagName|hasAttribute|(?:\$\$|@@|_).*)$/s;

const made = new WeakSet<object>();

/** Whether this is what stands behind an object of LeafPeek's, which is otherwise a plain one. @internal */
export const isBehind = (prototype: object): boolean => made.has(prototype);

/**
 * What stands behind an object, as its prototype: reading a name that the object does not have comes here. The object itself is an ordinary one, so that `structuredClone` can copy it. It refuses a Proxy.
 *
 * `answers`: what is given for a symbol. `set`: what happens where something is written to a name that is not there. Without it the name is made, as on any object.
 */
export function behind(missing: (name: string) => unknown, { answers = {}, set }: { answers?: Readonly<Record<symbol, unknown>>; set?: () => never } = {}): object {
  const its = new Proxy({}, {
    get: (_, name) => {
      if (typeof name === "symbol") return answers[name];
      if (name in Object.prototype) return Reflect.get(Object.prototype, name);
      return ASKED_ANYWAY.test(name) ? undefined : missing(name);
    },
    ...(set && { set }),
  });
  made.add(its);
  return its;
}
