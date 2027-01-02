// What the measurements beside this file ask a Chromium's own port for DevTools, above all how much memory it uses.
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";

const MB = 1024 * 1024;

/** Asks the browser by its own port for DevTools, which listens on this computer alone. */
export class Asks {
  #socket; #last = 0; #open = new Map(); #hears = new Set();

  static async of(profile, seconds = 30) {
    const file = join(profile, "DevToolsActivePort"), end = performance.now() + seconds * 1000;
    for (;;) {
      const [port, path] = existsSync(file) ? readFileSync(file, "utf8").split("\n") : [];
      if (path) {
        const its = new Asks();
        its.#socket = new WebSocket(`ws://127.0.0.1:${port}${path}`);
        await new Promise((settle, fail) => { its.#socket.onopen = settle; its.#socket.onerror = () => fail(new Error("the browser's DevTools gave no connection")); });
        its.#socket.onmessage = ({ data }) => its.#hear(JSON.parse(data));
        return its;
      }
      if (performance.now() > end) throw new Error(`the browser did not say within ${seconds} seconds where its DevTools are`);
      await new Promise((settle) => setTimeout(settle, 50)); // the browser writes a file, and nothing tells of it
    }
  }

  #hear({ id, result, error, method, params }) {
    if (method) return this.#hears.forEach((one) => one(method, params));
    const { settle, fail } = this.#open.get(id);
    this.#open.delete(id);
    if (error) fail(new Error(error.message));
    else settle(result);
  }

  ask(method, params = {}, sessionId) {
    const id = (this.#last += 1);
    return new Promise((settle, fail) => { this.#open.set(id, { settle, fail }); this.#socket.send(JSON.stringify({ id, method, params, ...(sessionId && { sessionId }) })); });
  }

  close() {
    this.#socket.close();
  }

  /** Has the browser clear up the JavaScript of each plugin's frame and of the workers in it, the guard and the plugin. Else a count tells mostly how long ago it last did so by itself. */
  async clears() {
    const workers = [], hear = (method, params) => { if (method === "Target.attachedToTarget" && params.targetInfo.type === "worker") workers.push(params.sessionId); };
    const findsIts = (session) => this.ask("Target.setAutoAttach", { autoAttach: true, waitForDebuggerOnStart: false, flatten: true }, session);
    this.#hears.add(hear);
    const frames = [];
    for (const { type, url, targetId } of (await this.ask("Target.getTargets")).targetInfos) {
      if (type !== "iframe" || !url.endsWith("/plugin-frame.html")) continue;
      const { sessionId } = await this.ask("Target.attachToTarget", { targetId, flatten: true });
      frames.push(sessionId);
      await findsIts(sessionId);
    }
    for (let at = 0; at < workers.length; at += 1) await findsIts(workers[at]); // a worker in a worker is found by it, so the list grows meanwhile
    this.#hears.delete(hear);
    if (frames.length === 0 || workers.length < 2 * frames.length) throw new Error(`the browser showed ${workers.length} workers in ${frames.length} plugins' frames, and each has two: what was not cleared up would be counted`);
    for (const session of [...frames, ...workers]) await this.ask("HeapProfiler.collectGarbage", {}, session);
    for (const sessionId of frames) await this.ask("Target.detachFromTarget", { sessionId });
  }

  /** The same for the page and the workers in it, LeafPeek's reader among them. */
  async clearsPage(session) {
    const workers = [], hear = (method, params) => { if (method === "Target.attachedToTarget" && params.targetInfo.type === "worker") workers.push(params.sessionId); };
    this.#hears.add(hear);
    await this.ask("Target.setAutoAttach", { autoAttach: true, waitForDebuggerOnStart: false, flatten: true }, session);
    this.#hears.delete(hear);
    if (workers.length === 0) throw new Error("the browser showed no worker of the page: what was not cleared up would be counted");
    for (const one of [session, ...workers]) await this.ask("HeapProfiler.collectGarbage", {}, one);
    await this.ask("Target.setAutoAttach", { autoAttach: false, waitForDebuggerOnStart: false, flatten: true }, session);
  }

  /** The memory of the page's process and of that in which the plugins run, as the browser's own Task Manager counts it: what each has for itself alone. */
  async memory(session) {
    const events = [];
    let over;
    const done = new Promise((settle) => (over = settle));
    const hear = (method, params) => { if (method === "Tracing.dataCollected") events.push(...params.value); else if (method === "Tracing.tracingComplete") over(); };
    this.#hears.add(hear);
    await this.ask("Tracing.start", { transferMode: "ReportEvents", traceConfig: { includedCategories: ["disabled-by-default-memory-infra", "blink.user_timing"], excludedCategories: ["*"], memoryDumpConfig: { triggers: [] } } });
    const { success } = await this.ask("Tracing.requestMemoryDump", { levelOfDetail: "detailed" });
    // The browser does not say which process is whose. So the page and each plugin's frame leave a mark, after the memory was counted
    const mark = (name, session) => this.ask("Runtime.evaluate", { expression: `performance.mark("${name}")` }, session);
    await mark("gate-page", session);
    for (const { type, url, targetId } of (await this.ask("Target.getTargets")).targetInfos) {
      if (type !== "iframe" || !url.endsWith("/plugin-frame.html")) continue;
      const { sessionId } = await this.ask("Target.attachToTarget", { targetId, flatten: true });
      await mark("gate-plugins", sessionId);
      await this.ask("Target.detachFromTarget", { sessionId });
    }
    // One more than there are plugins: a guard was started beside a silent one, and is in the numbers (web/library/src/reader/plugins/watch.ts)
    const { result: { value: frames } } = await this.ask("Runtime.evaluate", { expression: 'document.querySelectorAll("iframe").length', returnByValue: true }, session);
    await this.ask("Tracing.end");
    await done;
    this.#hears.delete(hear);
    if (!success) throw new Error("the browser did not say how much memory it uses");
    const marked = (mark) => new Set(events.filter(({ name }) => name === mark).map(({ pid }) => pid)), [page, plugins] = [marked("gate-page"), marked("gate-plugins")];
    const own = (of) => {
      let sum = 0;
      const parts = {};
      for (const { pid, args } of events) {
        if (!of.has(pid) || !args?.dumps) continue;
        sum += parseInt(args.dumps.process_totals?.private_footprint_bytes ?? "0", 16);
        for (const [name, { attrs }] of Object.entries(args.dumps.allocators ?? {})) {
          const part = ["malloc", "v8", "blink_gc", "partition_alloc"].find((one) => one === name);
          if (part && attrs?.size) parts[part] = (parts[part] ?? 0) + parseInt(attrs.size.value, 16) / MB;
        }
      }
      return { size: sum / MB, parts, processes: of.size, pids: [...of], shared: [...of].some((pid) => of === plugins && page.has(pid)) };
    };
    return { page: own(page), plugins: own(plugins), frames };
  }
}
