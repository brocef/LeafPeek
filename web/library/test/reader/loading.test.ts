// @vitest-environment node
// Plugins from files, on the worker's side: with a made-up LeafPeek, and a made-up answer of the browser on whether it keeps them apart.
import { expect, test, vi } from "vitest";
import { Broke } from "../../src/reader/broke.js";
import { Loading, type LoadsPlugins, type PluginAnswer } from "../../src/reader/plugins/loading.js";

const STEP = "a step";
const file = new TextEncoder().encode("a file").buffer as ArrayBuffer;

/** A LeafPeek that keeps so many plugins, and what it was asked. */
function leafpeek(kept = 0) {
  const asked: unknown[][] = [];
  const notes = (name: string) => (...given: unknown[]) => void asked.push([name, ...given]);
  const reader: LoadsPlugins = {
    apart: notes("apart"),
    plugins_from_files: () => JSON.stringify({ apart: null, plugins: Array.from({ length: kept }, () => ({ there: true })) }),
    plugin_file: (_, given) => (asked.push(given === undefined ? ["look"] : ["load", given]), given === undefined ? '{"name": "one"}' : ""),
    start_kept: notes("start_kept"),
    go_back: notes("go_back"),
    remove_plugin: notes("remove_plugin"),
    handle: () => (asked.push(["handle"]), STEP),
  };
  return { reader, asked };
}

/** Answers of the browser, each given by hand. */
function browser() {
  const answers: ((does: boolean) => void)[] = [];
  return { answers, keeps: vi.fn(() => new Promise<boolean>((settle) => answers.push(settle))) };
}

const turn = async () => { for (let count = 0; count < 10; count += 1) await Promise.resolve(); };

function played(kept = 0) {
  const { answers, keeps } = browser(), changed = vi.fn(), steps: string[] = [];
  const loading = new Loading(keeps, changed), one = leafpeek(kept);
  const does = (asks: () => string) => (steps.push(asks()), true);
  loading.is(one.reader, does);
  const asks = async (ask: Parameters<Loading["ask"]>[0]): Promise<PluginAnswer[]> => {
    const told: PluginAnswer[] = [];
    await loading.ask(ask, (answer) => told.push(answer));
    return told;
  };
  return { loading, answers, keeps, changed, steps, asks, does, ...one };
}

test("without a kept plugin the browser is not asked, and with one it is, before any of them runs", async () => {
  expect(played(0).keeps).not.toHaveBeenCalled();
  for (const does of [true, false]) {
    const { answers, asked, steps, keeps } = played(1);
    expect(keeps).toHaveBeenCalledTimes(1);
    expect(asked).toEqual([]);
    answers[0]!(does);
    await turn();
    expect([asked, steps]).toEqual([[["apart", does], ["handle"]], [STEP]]);
  }
});

test("a file is not even handed to LeafPeek before the browser has answered; a yes is asked for once, and a no again at the next try", async () => {
  const { answers, asked, asks, keeps } = played();
  const first = asks({ does: "look", file });
  await turn();
  expect(asked).toEqual([]);
  answers[0]!(false);
  await first;
  expect(asked[0]).toEqual(["apart", false]);
  const second = asks({ does: "look", file });
  answers[1]!(true);
  expect(await second).toEqual([{ answer: { name: "one" } }]);
  asked.length = 0;
  expect(await asks({ does: "load", file, checksum: "5", agreed: ["reads:shop"], copy: true })).toEqual([{ answer: null }]);
  expect(asked).toEqual([["load", '{"checksum":"5","agreed":["reads:shop"],"copy":true}'], ["handle"]]);
  expect(keeps).toHaveBeenCalledTimes(2);
});

test("a kept one that is started again waits for the browser's answer too, and brings with it what the player has seen", async () => {
  const { answers, asked, asks, changed } = played();
  const started = asks({ does: "start", name: "one", agreed: ["names"] });
  await turn();
  expect(asked).toEqual([]);
  answers[0]!(true);
  expect(await started).toEqual([{ answer: null }]);
  expect([asked, changed.mock.calls.length]).toEqual([[["apart", true], ["handle"], ["start_kept", "one", ["names"]], ["handle"]], 1]);
});

test("two that wait at once are answered by one try", async () => {
  const { answers, asks, keeps, asked } = played(1);
  const both = [asks({ does: "look", file }), asks({ does: "look", file })];
  await turn();
  answers[0]!(true);
  expect((await Promise.all(both)).flat()).toHaveLength(2);
  expect(keeps).toHaveBeenCalledTimes(1);
  expect(asked.filter(([name]) => name === "apart")).toHaveLength(1);
});

test("what changes something is shown and saved, and a list or a look is not", async () => {
  const { asks, asked, changed, steps } = played();
  expect(await asks({ does: "list" })).toEqual([{ answer: { apart: null, plugins: [] } }]);
  expect([changed.mock.calls.length, steps]).toEqual([0, [""]]);
  await asks({ does: "go_back", name: "one" });
  await asks({ does: "remove", name: "one", data: true });
  expect(asked).toEqual([["go_back", "one"], ["handle"], ["remove_plugin", "one", true], ["handle"]]);
  expect([changed.mock.calls.length, steps]).toEqual([2, ["", STEP, STEP]]);
});

test("a refusal comes in LeafPeek's words, and nothing follows from it; when LeafPeek breaks, whoever runs it learns of it too", async () => {
  const { asks, reader, changed, steps, loading } = played();
  reader.go_back = () => { throw new Error("no such plugin"); };
  expect(await asks({ does: "go_back", name: "x" })).toEqual([{ why: "no such plugin" }]);
  expect([changed.mock.calls.length, steps]).toEqual([0, [""]]);
  const broke = new Broke("", "unreachable"), caught: unknown[] = [];
  reader.go_back = () => { throw broke; };
  loading.is(reader, (work) => { try { work(); } catch (error) { caught.push(error); } return true; });
  expect(await asks({ does: "go_back", name: "x" })).toEqual([{ why: broke.message }]);
  expect(caught).toEqual([broke]);
});

test("a LeafPeek that is made anew is told a yes at once, and else the browser is asked anew, whatever became of the first try", async () => {
  const { loading, answers, does, keeps, asked: old } = played(1), next = leafpeek(1), third = leafpeek(1);
  loading.is(next.reader, does);
  expect(keeps).toHaveBeenCalledTimes(2);
  answers[0]!(false); // its frame has ended with the old one
  await turn();
  expect([old, next.asked]).toEqual([[], []]);
  answers[1]!(true);
  await turn();
  expect(next.asked).toEqual([["apart", true], ["handle"]]);
  loading.is(third.reader, does);
  expect([third.asked, keeps.mock.calls.length]).toEqual([[["apart", true]], 2]);
});

test("while LeafPeek ends, or before it is there, nothing is done and the page is told so", async () => {
  const { loading, reader, asks, asked } = played();
  loading.is(reader, () => false);
  const why = { why: "LeafPeek does not run at the moment." };
  expect(await asks({ does: "remove", name: "one", data: true })).toEqual([why]);
  expect(asked).toEqual([]);
  const told: PluginAnswer[] = [];
  await new Loading(async () => true, () => undefined).ask({ does: "look", file }, (answer) => told.push(answer));
  expect(told).toEqual([why]);
});
