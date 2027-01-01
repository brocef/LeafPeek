// The `plugins` of a reader whose answers a test gives, each when it wants to, so that a slow or a late one can be played.
import { act } from "@testing-library/react";
import type { Answered, FromFilesState, LookedAt, PluginList, PluginsFromFiles } from "../../src/reader/plugins/from-files.js";
import type { PluginFile, PluginKept, PluginOwn } from "../../src/reader/plugins/loading.js";

export const fileOf = (more: Partial<PluginFile> = {}): PluginFile => ({
  name: "mine", title: "Kill Counter", version: "1.2.0", checksum: "a", stands_in_for: null, reads: [], events: [], every_picture: false, sees_names: false, database: false, keeps: 5_000_000,
  before: null, left_by: null, new: [], copy: false, why_no_copy: null, ...more,
});
export const keptOf = (more: Partial<PluginKept> = {}): PluginKept => ({
  name: "mine", title: "Kill Counter", version: "1.2.0", stands_in_for: null, aside: false, why: "", asks: [], on: true, called: "Kill Counter", starting: false, takes: null, there: true, files: 3, bytes: 250_000, ...more,
});
export const ownOf = (more: Partial<PluginOwn> = {}): PluginOwn => ({ name: "debugger", title: "Debugger", on: true, replaced: false, problem: "", starting: false, takes: null, ...more });

export class FakePlugins implements PluginsFromFiles {
  state: FromFilesState = { waits: null, lasts: true };
  kept: PluginList = { apart: true, plugins: [], own: [] };
  /** What was asked, in its order, without the lists. */
  readonly asked: unknown[][] = [];
  private readonly waiting: ((answer: Answered<never>) => void)[] = [];
  private readonly listeners = new Set<() => void>();

  current = () => this.state;
  subscribe(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => void this.listeners.delete(listener);
  }
  list = () => Promise.resolve({ answer: this.kept });
  look = (file: Blob) => this.ask<LookedAt>("look", (file as File).name);
  load = ({ file }: LookedAt, copy: boolean) => this.ask<null>("load", file.name, file.new, copy);
  start = ({ name, asks }: Pick<PluginKept, "name" | "asks">) => this.ask<null>("start", name, asks);
  goBack = (name: string) => this.ask<null>("go back", name);
  remove = (name: string, data: boolean) => this.ask<null>("remove", name, data);

  /** Answers the oldest question that waits, or the one at this place among them. */
  async answers(answer: Answered<unknown>, at = 0): Promise<void> {
    const [settle] = this.waiting.splice(at, 1);
    if (!settle) throw new Error("nobody has asked");
    await act(async () => settle(answer as Answered<never>));
  }
  looked = (more: Partial<PluginFile> = {}, at = 0) => this.answers({ answer: { file: fileOf(more), bytes: new ArrayBuffer(1) } }, at);

  /** Something is another now. */
  async changes(more: Partial<PluginList> = {}, state: Partial<FromFilesState> = {}): Promise<void> {
    [this.kept, this.state] = [{ ...this.kept, ...more }, { ...this.state, ...state }];
    await act(async () => [...this.listeners].forEach((listener) => listener()));
  }

  private ask<What>(...asked: unknown[]): Promise<Answered<What>> {
    this.asked.push(asked);
    return new Promise((settle) => this.waiting.push(settle as (answer: Answered<never>) => void));
  }
}
