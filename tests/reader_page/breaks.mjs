// Breaks LeafPeek in Rust in the middle of a call, for the tests of what follows. Nothing in the program is made for it, so the very program that is given out is tested: while it works it asks JavaScript for
// the time, for random bytes and for lines in the console, and at such a moment this
// - calls it a second time. It does not allow that, and so ends with a real fault of its own ("panic"), or
// - puts its stack to the very end, where it breaks at the next function that needs some ("stack").
// The calls for the files ask for nothing. Those break as they begin: `since` is 0 then, `name` is "called", and only "stack" can do it.
// Import it before the reader.
const { Instance } = WebAssembly;
let wanted = null, asked = [], inside = null, since = 0;

WebAssembly.Instance = class {
  constructor(module, imports) {
    const each = (functions, change) => Object.fromEntries(Object.entries(functions).map(([name, one]) => [name, typeof one === "function" ? change(name, one) : one]));
    const breaksAt = (moment) => {
      if (!wanted?.when(moment)) return;
      const { how } = wanted;
      if ((wanted.times -= 1) === 0) wanted = null;
      if (how === "stack") made.exports.__stack_pointer.value = 0;
      else made.exports.page_call();
    };
    const watched = (name, real) => (name === "broke" ? real : (...given) => {
      asked.push(name);
      since += 1;
      breaksAt({ name, number: asked.length, inside, since });
      return real(...given);
    });
    const made = new Instance(module, Object.fromEntries(Object.entries(imports).map(([from, functions]) => [from, each(functions, watched)])));
    this.exports = each(made.exports, (name, real) => (...given) => {
      [inside, since] = [name, 0];
      try {
        breaksAt({ name: "called", number: 0, inside, since });
        return real(...given);
      } finally {
        inside = null;
      }
    });
  }
};

/** From now on it breaks as soon as `when` says so of something that it asks: its `name`; its `number`, from 1; the call that the page made, `inside`; and how much was asked `since` that call began. */
export function breaks(when, { how = "panic", times = 1 } = {}) {
  asked = [];
  wanted = when && { when, how, times };
}
/** What it has asked for since then. */
export const whatItAsked = () => asked;
