"use client";
// Loading a plugin from a file: choosing it, LeafPeek's look at it, the player's answer, and the loading. Only the newest file counts: when another one is chosen meanwhile, or the player says no, a late answer is dropped.
import { useEffect, useRef, useState } from "react";
import type { LookedAt, PluginsFromFiles } from "../reader/plugins/from-files.js";

/** A file that the browser can read again later, in Chrome and Edge (`showOpenFilePicker`). */
export interface Chosen {
  getFile(): Promise<File>;
}
type Picks = (wanted: object) => Promise<Chosen[]>;

export type Stage =
  | { at: "nothing" }
  | { at: "looking"; name: string }
  | { at: "looked"; name: string; looked: LookedAt; loading: boolean; why: string | null }
  | { at: "refused"; name: string; why: string };

const NOTHING: Stage = { at: "nothing" };
const GONE = "The browser could not read the file. It may have been moved, renamed or deleted. Choose it once more.";
const WANTED = { types: [{ description: "Plugin for LeafPeek", accept: { "text/javascript": [".js"] } }] };

/** The files that can be read again, by the names of the plugins that were loaded from them. They are known for as long as the reader lives, whatever page is shown. */
const known = new WeakMap<PluginsFromFiles, Map<string, Chosen>>();
function filesOf(plugins: PluginsFromFiles): Map<string, Chosen> {
  const files = known.get(plugins) ?? new Map<string, Chosen>();
  known.set(plugins, files);
  return files;
}

/** @param loaded is told of each plugin that was loaded */
export function useLoading(plugins: PluginsFromFiles, loaded: (what: LookedAt) => void) {
  const [stage, setStage] = useState<Stage>(NOTHING);
  const turn = useRef(0), chosen = useRef<Chosen | null>(null);
  useEffect(() => () => void (turn.current += 1), []); // the page was left: nobody waits any more

  /** @param again it is the file of the plugin with this name, which is loaded at once when there is nothing to ask. Whether it gets a copy is such a question: one that was wanted and never made would be given up without a word */
  const look = async (name: string, reads: () => Promise<Blob>, from: Chosen | null, again: string | null = null) => {
    const its = (turn.current += 1);
    chosen.current = from;
    setStage({ at: "looking", name });
    const file = await reads().catch(() => null);
    const found = file === null ? { why: GONE } : await plugins.look(file);
    if (its !== turn.current) return;
    if ("why" in found) return setStage({ at: "refused", name, why: found.why });
    const { answer } = found;
    if (again === answer.file.name && answer.file.new.length === 0 && !answer.file.copy) return load(name, answer, false);
    setStage({ at: "looked", name, looked: answer, loading: false, why: null });
  };

  const load = async (name: string, looked: LookedAt, copy: boolean) => {
    const its = (turn.current += 1), from = chosen.current;
    setStage({ at: "looked", name, looked, loading: true, why: null });
    const done = await plugins.load(looked, copy);
    if (!("why" in done)) {
      if (from) filesOf(plugins).set(looked.file.name, from);
      else filesOf(plugins).delete(looked.file.name); // the one that was known is another file
    }
    if (its !== turn.current) return;
    if ("why" in done) return setStage({ at: "looked", name, looked, loading: false, why: done.why });
    setStage(NOTHING);
    loaded(looked);
  };

  return {
    stage,
    /** A file that the player chose in a field for files. */
    take: (file: File) => void look(file.name, async () => file, null),
    /** Asks the browser for a file that it can read again. False where it has no such way, or refuses it. */
    async pick(): Promise<boolean> {
      const picks = (globalThis as unknown as { showOpenFilePicker?: Picks }).showOpenFilePicker;
      if (!picks) return false;
      try {
        const [one] = await picks(WANTED);
        if (one) void look((one as unknown as { name?: string }).name ?? "", () => one.getFile(), one);
        return true;
      } catch (error) {
        return (error as Error).name === "AbortError"; // the player chose none
      }
    },
    load: (copy: boolean) => { if (stage.at === "looked" && !stage.loading) void load(stage.name, stage.looked, copy); },
    leave() {
      turn.current += 1;
      setStage(NOTHING);
    },
    /** Reads the same file once more, for whoever has just changed it. Null when that cannot be done. */
    again: (plugin: string): (() => void) | null => {
      const from = filesOf(plugins).get(plugin);
      return from ? () => void look((from as unknown as { name?: string }).name ?? "", () => from.getFile(), from, plugin) : null;
    },
    forget: (plugin: string) => void filesOf(plugins).delete(plugin),
  };
}
