// Plugins that hang, fill the memory, flood the reader or stand still, beside LeafPeek's whole reader in a real browser: who is ended, who comes back, and that the reading goes on (docs/browser-reader.md, "When a plugin goes wrong").
// LeafPeek's own plugins are played by copies of the example. What counts is what the page tells the test's server.
import assert from "node:assert/strict";
import { test } from "node:test";
import { COUNTS, DRAWS, OURS, isAgain, notHere, opened, plugin } from "./beside-the-reader.mjs";

const skip = notHere();
/** Milliseconds for which nothing that a plugin does may hold the reader up. */
const LONGEST_HOLD = 100;
/** They draw, and have been started again so often. */
const back = (names, again) => (now) => names.every((name) => now[name].draws && now[name].on && now[name].again === again);
const STOPPED = "Stopped, because other plugins ended while it ran. It may have used too much memory. Start it again if you trust it.";

test("one of LeafPeek's own that loops without end is started again within 15 seconds, and the others and the reading go on", { skip }, async (t) => {
  // Each run loops at its fifth drawing
  const loops = 'let count = 0; const from = Date.now(); leafpeek.draw(() => { count += 1; if (count === 5) for (;;); return [{ type: "notice", text: String(count) }]; }); leafpeek.data(() => ({ count, from }));';
  await opened(t, { ours: ["own_a", "counts", "loops"], change: (its) => { its["loops.js"] = plugin("loops", `export default (leafpeek) => { ${loops} };`); its["counts.js"] = plugin("counts", COUNTS); } }, async ({ run, until, draws, state }) => {
    await draws(["own_a", "counts", "loops"]);
    const from = performance.now();
    await run("anew()");
    const goesOn = run('grows("counts", 12)'); // more than the 10 seconds of the loop let through if it held up the others
    const again = await until(({ loops }) => loops.again === 1 && loops.draws, 30);
    t.diagnostic(`drew again ${((again - from) / 1000).toFixed(1)} s after its first drawing`);
    assert.ok(again - from < 16_500, "15 seconds, and the four drawings before the loop");
    assert.equal(isAgain(state(), ["own_a", "counts"]), 0);
    await goesOn;
    const held = await run("held()"), log = await run("log()");
    t.diagnostic(`the reader was held up for ${held.toFixed(0)} ms at most`);
    assert.ok(held <= LONGEST_HOLD, `${held} ms`);
    assert.ok(log.some((line) => line.includes("the plugin loops crashed: hangs: it owed an answer for 10 seconds while its guard went on answering, so it was ended; starting it again at once")), log.join("\n"));
  });
});

const FILLS = `export default (leafpeek) => { ${DRAWS} const kept = [], go = () => { for (let n = 0; n < 20; n += 1) kept.push(new Array(1e5).fill(0).map((_, i) => ({ i }))); setTimeout(go, 0); }; setTimeout(go, 500); };`;

test("a loaded plugin that fills its memory, six times: LeafPeek's own draw again within 10 seconds each time and stay on, and it is off", { skip }, async (t) => {
  await opened(t, { loads: { fills: FILLS } }, async ({ run, until, changes, draws, state }) => {
    const took = []; // from the moment in which it begins to run, which is before anything ended
    let from = await draws(OURS);
    for (let round = 1; round <= 6; round += 1) {
      took.push((await until(back(OURS, round), 60)) - from);
      assert.deepEqual([state().fills.on, state().fills.problem], [false, STOPPED]);
      from = performance.now();
      if (round < 6) await run(round % 2 ? 'again("fills")' : 'turn("fills", true)'); // on "Manage plugins", and on its own page;
    }
    const held = await run("held()"), log = await run("log()"), pauses = log.filter((line) => /the plugin own_.* starting it again/.test(line));
    t.diagnostic(`all drew again ${took.map((time) => (time / 1000).toFixed(1)).join(", ")} s after the stranger's was started; the reader was held up for ${held.toFixed(0)} ms at most`);
    assert.ok(took.every((time) => time < 10_000), took.join());
    assert.ok(held <= LONGEST_HOLD, `${held} ms`);
    assert.equal(pauses.length, 6 * OURS.length);
    assert.ok(pauses.every((line) => line.includes("starting it again at once")), pauses.join("\n"));
    assert.ok(changes.every((now) => OURS.every((name) => now[name].on)));
  });
});

test("ends that lie apart: the loaded plugin is stopped at the first, and all of LeafPeek's own come back at once, also 5, 30 and 59 seconds after it", { skip }, async (t) => {
  await opened(t, { loads: { harmless: `export default (leafpeek) => { ${DRAWS} };` } }, async ({ run, until, draws, state }) => {
    await draws();
    const ended = async (name, again) => { await run(`kill("${name}")`); await until(back([name], again), 30); };
    await ended("own_a", 1);
    assert.deepEqual([state().harmless.on, state().harmless.problem], [false, STOPPED]);
    for (const [name, seconds] of [["own_b", 5], ["own_c", 25]]) { await run(`forward(${seconds})`); await ended(name, 1); }
    await run("forward(22)"); // less than a minute, with what the test itself took
    await ended("own_a", 2);
    const pauses = async () => (await run("log()")).filter((line) => line.includes("starting it again")).map((line) => /starting it again (at once|in \d+ seconds)/.exec(line)[1]);
    assert.deepEqual(await pauses(), Array(4).fill("at once"));
    // The minute is over: one that has not ended by itself before still comes back at once, and then with a pause
    await run("forward(60)");
    await ended("own_a", 3);
    await run('kill("own_a")');
    await until(({ own_a: own }) => own.problem !== "", 30);
    await run("forward(6)");
    await until(back(["own_a"], 4), 30);
    assert.deepEqual((await pauses()).slice(4), ["at once", "in 5 seconds"]);
    assert.ok(OURS.every((name) => state()[name].on));
  });
});

/** Lets a plugin reach the channel itself, as one could that got around the kit. */
const around = (its) => { its["plugin-kit.js"] = `setTimeout.around = { post: postMessage.bind(self), MessageChannel, WebAssembly };\n${its["plugin-kit.js"]}`; };
/** Loaded in the place of one of LeafPeek's own each, what is said of them once they have given it back, and after how many ends they do. */
const FAILS_AT = {
  own_a: ['throw new Error("made to fail"); export default () => {};', /^Title of own_a could not start: .*made to fail/, 1],
  own_b: [`export default (leafpeek) => { let count = 0; leafpeek.draw(() => { count += 1; if (count === 3) for (;;); return [{ type: "notice", text: "stands in" }]; }); };`, /^Title of own_b did not answer, and was turned off\. If your computer stays busy, close all tabs with LeafPeek\. Loading the page anew is not enough\.$/, 1],
  own_c: ['const { post } = setTimeout.around; export default (leafpeek) => { let count = 0; leafpeek.draw(() => { count += 1; if (count === 3) for (;;) post("x"); return [{ type: "notice", text: "stands in" }]; }); };', /^Title of own_c was ended: it sent more than 200 messages a second, and was turned off\. If your computer stays busy, close all tabs with LeafPeek\. Loading the page anew is not enough\.$/, 3],
};
const IN_THE_MIDDLE = `export default (leafpeek) => { let count = 0; leafpeek.draw(() => { count += 1; if (count === 3) throw new Error("made to fail later"); return [{ type: "notice", text: "stands in, drawing " + count }]; }); };`;

test("loaded in the place of LeafPeek's own, a plugin that fails at its start, loops or floods gives the place back and says why, one that fails once goes on, and after all of them LeafPeek reads on", { skip }, async (t) => {
  await opened(t, { ours: [...OURS, "counts"], change: (its) => { around(its); its["counts.js"] = plugin("counts", COUNTS); } }, async ({ run, load, until, draws, state }) => {
    await draws();
    await load("own_d", IN_THE_MIDDLE);
    await run('shows("own_d", "made to fail later")');
    await run('shows("own_d", "stands in, drawing 9")');
    for (const [name, [code, , ends]] of Object.entries(FAILS_AT)) {
      await load(name, code);
      for (let end = 1; end < ends; end += 1) {
        await until(({ [name]: its }) => its.from === "file" && its.draws && its.again === end - 1, 30);
        await until(({ [name]: its }) => !its.draws && its.problem.includes("It starts again 45 seconds after that."), 30);
        await run("forward(46)");
      }
      // Else the next wait is over before anything has happened. The first of them never runs
      if (name !== "own_a") await until(({ [name]: its }) => its.from === "file" && its.draws && its.again === ends - 1, 30);
      await until(({ [name]: its }) => its.from !== "file" && its.on && its.draws, 30);
    }
    await run('grows("counts", 5)');
    const { files, own } = await run("listed()");
    for (const [name, [, why]] of Object.entries(FAILS_AT)) {
      assert.deepEqual([files[name].aside, files[name].on, own[name].replaced, own[name].on], [true, false, false, true], name);
      assert.match(files[name].why, why);
    }
    const ended = (await run("log()")).filter((line) => line.includes("the plugin own_b crashed"));
    assert.equal(ended.length, 1, ended.join("\n"));
    assert.match(ended[0], /hangs: it owed an answer for 10 seconds .*; it stays off until the player turns it on again/);
    assert.deepEqual([files.own_d.on, files.own_d.why, state().own_d.from, state().own_d.again], [true, "", "file", 0]);
    assert.equal(isAgain(state(), ["counts"]), 0);
  });
});

/** A program with one function, `f`, which is an endless loop. */
const LOOP = [0, 97, 115, 109, 1, 0, 0, 0, 1, 4, 1, 96, 0, 0, 3, 2, 1, 0, 7, 5, 1, 1, 102, 0, 0, 10, 9, 1, 7, 0, 3, 64, 12, 0, 11, 11];

test("a plugin from a file with an endless loop in WebAssembly is ended as one in JavaScript, and all others go on", { skip }, async (t) => {
  const loops = `const { WebAssembly } = setTimeout.around; export default (leafpeek) => { let count = 0; const { f } = new WebAssembly.Instance(new WebAssembly.Module(new Uint8Array([${LOOP}]))).exports;
    leafpeek.draw(() => { count += 1; if (count === 3) f(); return [{ type: "notice", text: "here" }]; }); };`;
  await opened(t, { files: { loops, counts: COUNTS }, change: around }, async ({ run, draws, until, state }) => {
    await draws();
    await until(({ loops: its }) => !its.on, 30);
    assert.match(state().loops.problem, /^Title of loops did not answer, and was turned off\. If your computer stays busy, close all tabs with LeafPeek\./);
    await run('grows("counts", 5)');
    assert.equal(isAgain(state(), [...OURS, "counts"]), 0);
  });
});

test("loaded in the place of LeafPeek's own, a plugin that fills its memory gives the place back at once and says why", { skip }, async (t) => {
  await opened(t, { loads: { own_a: FILLS } }, async ({ run, until }) => {
    await until((now) => now.own_a.from === "file" && now.own_a.draws, 30);
    await until((now) => now.own_a.from !== "file" && OURS.every((name) => now[name].draws && now[name].on), 60);
    const { files, own } = await run("listed()");
    assert.deepEqual([files.own_a.aside, files.own_a.on, files.own_a.why, own.own_a.replaced], [true, false, STOPPED, false]);
  });
});

/** What a plugin does that goes around the kit, once its button is clicked, and what comes of it: why it is ended, or why its drawing is refused while it goes on. */
const ATTACKS = {
  small: ['for (;;) post("x");', "it sent more than 200 messages a second"],
  longest: ['post("x".repeat(500_000_000));', "it sent a text of more than 1,000,000 letters"],
  object: ['post({ type: "draw" });', "it sent something that is no text"],
  channel: ["const { port1 } = new MessageChannel(); post({ port1 }, [port1]);", "it handed something along with a message"],
  bytes: ["const bytes = new ArrayBuffer(8); post(bytes, [bytes]);", "it sent something that is no text"],
  deep: [`setInterval(() => post('{"type":"draw","shapes":[],"panel":' + "[".repeat(10_000) + "]".repeat(10_000) + "}"), 20);`, null, "the drawing was not readable"],
  drawings: ['for (;;) post(drawing("x".repeat(500), 25));', "it sent more than 200 messages a second"],
  heavy: ['const text = `{"type":"draw","shapes":[],"panel":[],"data":[${"0,".repeat(490_000)}0]}`; for (;;) post(text);', "it sent more than 4,000,000 letters a second"], // as many values as such a text can hold
  nested: ['const text = `{"type":"draw","shapes":[],"panel":[],"data":[${`${"[".repeat(800)}${"]".repeat(800)},`.repeat(600)}0]}`; for (;;) post(text);', "it sent more than 4,000,000 letters a second"],
  wide: ['for (;;) post(drawing("\ud55c".repeat(990_000)));', "it sent more than 4,000,000 letters a second"], // letters that take three bytes each
  lines: [`for (;;) post('{"type":"log","line":"' + "\\\\u0061".repeat(2000) + '"}');`, "it sent more than 200 messages a second"],
};
const attack = (name) => `const { post, MessageChannel } = setTimeout.around, drawing = (text, times = 1) => JSON.stringify({ type: "draw", shapes: [], panel: Array(times).fill({ type: "notice", text }), data: null });
export default (leafpeek) => { let goes = false; leafpeek.clicked(() => { goes = true; }); leafpeek.draw(() => { if (goes) { goes = false; ${ATTACKS[name][0]} } return [{ type: "row", pieces: [{ button: "Go", id: "go" }] }]; }); };`;
/** It goes around nothing, and each of its drawings ends in an error of 300 million letters. */
const FAILS = 'export default (leafpeek) => { let fails = false; leafpeek.clicked(() => { fails = true; }); leafpeek.draw(() => { if (fails) throw new RangeError("x".repeat(300_000_000)); return [{ type: "row", pieces: [{ button: "Go", id: "go" }] }]; }); };';
/** It passes everything on, as if there were no guard, and answers the reader's questions. */
const THROUGH = `onmessage = ({ data, ports: [reader] }) => {
  const worker = new Worker(URL.createObjectURL(new Blob([data.kit])));
  worker.onmessage = ({ data, ports }) => reader.postMessage(data, ports);
  reader.onmessage = ({ data }) => (typeof data === "string" ? worker.postMessage(data) : reader.postMessage({ answer: data.ask }));
  worker.postMessage(data.given);
};`;

for (const guarded of [true, false]) {
  const names = Object.keys(ATTACKS).filter((name) => guarded || !["small", "longest"].includes(name)); // the browser would hand those to the reader itself
  test(`plugins that go around the kit ${guarded ? "are held to their limits" : "are held to them by the reader too, without a guard"}, and none holds it up for more than ${LONGEST_HOLD} ms`, { skip }, async (t) => {
    const files = { ...Object.fromEntries(names.map((name) => [name, attack(name)])), ...(guarded && { fails: FAILS, early: 'for (;;) setTimeout.around.post("x"); export default () => {};' }) };
    const change = (its) => {
      around(its);
      if (!guarded) its["plugin-guard.js"] = THROUGH;
    };
    await opened(t, { ours: ["own_a"], files, change, heap: 2000 }, async ({ run, until, draws, state }) => {
      await draws(["own_a", ...names]);
      const held = {}, log = () => run("log()");
      if (guarded) {
        await until(({ early }) => early.problem !== "", 30);
        held.early = await run("held()");
        assert.ok((await log()).some((line) => line.includes("the plugin early crashed: was ended: it sent something before it was ready; starting it again in 45 seconds")));
      }
      for (const name of names) {
        const [, why, problem] = ATTACKS[name];
        await run("anew()");
        await run(`click("${name}")`);
        await until((now) => (why ? now[name].problem === `Title of ${name} was ended: ${why}. It starts again 45 seconds after that.` : now[name].problem !== ""), 30);
        held[name] = await run("held()");
        if (why) assert.ok((await log()).some((line) => line.includes(`the plugin ${name} crashed: was ended: ${why}; starting it again in 45 seconds`)), `${name}: ${state()[name].problem}`);
        else assert.match(state()[name].problem, new RegExp(problem));
      }
      if (guarded) {
        await run("anew()");
        await run('click("fails")');
        await run('shows("fails", "RangeError: xxx")');
        held["a long error"] = await run("held()");
        assert.deepEqual([state().fails.on, state().fails.again, state().fails.problem], [true, 0, ""]);
      }
      t.diagnostic(`held up at most, in ms: ${Object.entries(held).map(([name, time]) => `${name} ${time.toFixed(0)}`).join(", ")}`);
      assert.ok(Object.values(held).every((time) => time <= LONGEST_HOLD), JSON.stringify(held));
      assert.deepEqual([state().own_a.on, state().own_a.again, state().own_a.problem], [true, 0, ""]);
    });
  });
}

/** Sends a process a signal, unless it has ended just now. */
function sent(id, how) {
  try {
    process.kill(id, how);
  } catch (error) {
    if (error.code !== "ESRCH") throw error;
  }
}

/** Behind another tab, the plugins' process stands still for 1 to 6 seconds, up to so many times, while the reader goes on. How often a plugin was started again though nothing had ended, or null for one that is off.
 * @param enough stops at so many */
async function standsStill(t, { times, enough = Infinity, change }) {
  let again;
  await opened(t, { files: { counts: COUNTS }, change }, async ({ run, draws, state, plugins, tools, page }) => {
    await draws();
    const first = await plugins(); // of the browser that this test started, and only those that came with the plugins
    /** Those of them that still run. The browser also keeps one in store, which can end at any time. If the plugins' own ended, they would be started again, and the test would see that. */
    const running = async () => { const now = await plugins(); return first.filter((id) => now.includes(id)); };
    await tools.tab(`${page.address}other.html`);
    assert.equal(await run("hidden()"), true);
    const count = async () => { again = isAgain(await run("plugins()"), [...OURS, "counts"]); };
    for (let time = 0; time < times && again !== null && !(again >= enough); time += 1) {
      const processes = await running(), signal = (how) => processes.forEach((id) => sent(id, how));
      assert.ok(processes.length > 0);
      signal("SIGSTOP");
      try {
        await new Promise((settle) => setTimeout(settle, 1000 + (5000 * ((7 * time) % times)) / (times - 1))); // this is what is tried, and no wait for anything
      } finally {
        signal("SIGCONT");
      }
      if (enough === Infinity) await run('grows("counts", 5)');
      await count();
    }
    assert.ok(state().counts);
  });
  return again;
}
// Windows has no such signals
const still = skip || (process.platform === "win32" && "Windows cannot make a process stand still by a signal");

test("in a page behind another tab nothing is ended when the plugins' process stands still for 1 to 6 seconds, 20 times", { skip: still }, async (t) => {
  assert.equal(await standsStill(t, { times: 20 }), 0);
});

test("once the site no longer has the frame's file, a plugin that is started says so, and starts when it is there again", { skip }, async (t) => {
  await opened(t, { ours: ["own_a"] }, async ({ run, until, draws, page }) => {
    await draws(["own_a"]);
    const name = Object.keys(page.files).find((one) => one.endsWith("/plugin-frame.html")), kept = page.files[name];
    delete page.files[name];
    await run('turn("own_a", false)');
    await until(({ own_a: own }) => !own.on, 30);
    await run('turn("own_a", true)');
    await until(({ own_a: own }) => own.problem.includes("could not be loaded"), 30);
    assert.match((await run("plugins()")).own_a.problem, /^Title of own_a could not be loaded: plugin-frame\.html could not be loaded \(404\)\. LeafPeek tries it again\. If that does not help, load the page anew\.$/);
    page.files[name] = kept;
    await run("forward(200)");
    await until(back(["own_a"], 0), 60); // it had not run, so it was not started again
  });
});

test("the control: without the new guard's word some of LeafPeek's own are started again there though nothing has ended", { skip: still }, async (t) => {
  const change = (its) => {
    const name = "lib/reader/plugins/watch.js", text = String(its[name]), changed = text.replace(/(this\.#trial = trial;\s+)guard\.ask\(\);/, "$1this.#judges(trial);");
    assert.notEqual(changed, text);
    its[name] = changed;
  };
  const again = await standsStill(t, { times: 20, enough: 1, change });
  t.diagnostic(`started again: ${again ?? "one is off"}`);
  assert.notEqual(again, 0);
});
