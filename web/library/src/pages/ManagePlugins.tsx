"use client";
// "Manage plugins": loads plugins from files, and shows all that there are, where each is from, whether it runs, and why not. An app has this page when it gives `App` the `plugins` of a reader.
import { useCallback, useEffect, useId, useRef, useState, useSyncExternalStore, type KeyboardEvent, type ReactNode } from "react";
import type { ViewPlugin } from "../read/view.js";
import type { Answered, LookedAt, PluginList, PluginsFromFiles } from "../reader/plugins/from-files.js";
import type { PluginKept, PluginOwn } from "../reader/plugins/loading.js";
import { Asks, isLost, LoadPlugin, Reason, Refused } from "./LoadPlugin.js";
import { Sign } from "./Named.js";
import { Link } from "./navigation.js";
import { megabytes } from "./plugin-words.js";
import { takesTime } from "./PluginPage.js";
import { MANAGE } from "./Sidebar.js";
import { StateMark } from "./State.js";
import { inMarks, saidAtStart, Stranger } from "./Stranger.js";
import { useLoading } from "./useLoading.js";

/** Where in its code an error came up, as browsers write it behind the words: " at default (one.js:8:30) at …". Only its writer can use that. */
const PLACES = /\s+at \S.*?:\d+:\d+.*$/s;

/** Why it does not run, in LeafPeek's words. The title that they begin with, and what the plugin itself said, stand in marks. */
function Why({ plugin: { why, called, title, stands_in_for } }: { plugin: PluginKept }) {
  const start = saidAtStart(why);
  if (!start) {
    const its = [called, title, stands_in_for].find((one) => one !== null && one !== "" && [" ", "'s "].some((next) => why.startsWith(one + next)));
    return its ? <><Stranger>{its}</Stranger>{why.slice(its.length)}</> : <>{why}</>;
  }
  const { said: all } = start, said = all.replace(PLACES, "");
  return (
    <>
      <Stranger>{start.title}</Stranger> could not start. It said: <Stranger>{said}</Stranger>
      {said !== all && <details className="lp-more"><summary>For whoever wrote it</summary><Stranger>{all}</Stranger></details>}
    </>
  );
}

/** Its title as its file gives it. */
const titleOf = ({ name, title, called, stands_in_for }: PluginKept): string => (stands_in_for === null ? called : null) ?? title ?? name;

type Step = "nothing" | "remove" | "delete";

/** LeafPeek does not take its file any more, such as a newer one that gives up what the plugin asks for. Only then is the version of a file that is there not known. */
const isRefused = ({ there, version }: PluginKept): boolean => there && version === null;

/** The questions before a plugin or its data go. The focus begins at the button that changes nothing.
 * @param going it is being done, and nothing here could stop it any more */
function Leaving({ plugin, step, go, busy, going, remove }: { plugin: PluginKept; step: Exclude<Step, "nothing">; go(step: Step): void; busy: boolean; going: boolean; remove(data: boolean): void }) {
  const safe = useRef<HTMLButtonElement>(null), id = useId(), title = <Stranger>{titleOf(plugin)}</Stranger>;
  useEffect(() => safe.current?.focus(), [step]);
  const keys = (event: KeyboardEvent) => { if (event.key === "Escape" && !going) go("nothing"); };
  const asks = (question: ReactNode, about: string, buttons: ReactNode) => (
    <div className="lp-question" role="group" aria-labelledby={`${id}-question`} aria-describedby={`${id}-about`} onKeyDown={keys}>
      <strong id={`${id}-question`}>{question}</strong>
      <p id={`${id}-about`} className="lp-card-text">{about}</p>
      <div className="lp-card-actions">{buttons}</div>
    </div>
  );
  if (step === "remove") {
    return asks(<>Remove {title}?</>, "What it has kept can stay in this browser, for when you load it again.", <>
      <button type="button" className="lp-button" disabled={busy} onClick={() => remove(false)}>Remove it, but keep its data</button>
      <button type="button" className="lp-button" disabled={busy} onClick={() => go("delete")}>Remove it and delete its data…</button>
      <button ref={safe} type="button" className="lp-button" disabled={going} onClick={() => go("nothing")}>Cancel</button>
    </>);
  }
  const own = plugin.stands_in_for === null ? "" : ` LeafPeek's own ${plugin.stands_in_for} keeps everything that it has.`;
  return asks(<>Delete all that {title} has kept?</>, `Its settings and its data go for good. This cannot be undone.${own}`, <>
    <button type="button" className="lp-button" disabled={busy} onClick={() => remove(true)}>Delete for good</button>
    <button ref={safe} type="button" className="lp-button" disabled={going} onClick={() => go("nothing")}>Keep it</button>
  </>);
}

/** Of one that is on. None begins before a game is shared.
 * @param listed the app shows it among the plugins of a shared game */
const runs = ({ starting, takes }: Pick<PluginKept, "starting" | "takes">, listed: boolean): string => (starting ? "is still starting." : listed || takes !== null ? "runs." : "is on, and runs while a game is shared.");

/** Whether it runs, in one line.
 * @param own the one of LeafPeek's own whose name it has, which the player may have turned off
 * @param listed as above */
function stateOf(plugin: PluginKept, own: PluginOwn | undefined, listed: boolean): ["On" | "Off" | "Problem", string] {
  if (!plugin.there) return ["Off", "Removed. What it has kept is still in this browser."];
  if (plugin.asks.length > 0) return ["Problem", "Does not run: it would now get more than you have agreed to."];
  if (plugin.aside) return [plugin.why === "" ? "Off" : "Problem", `Does not run. LeafPeek's own ${plugin.stands_in_for ?? "plugin"} has its place back${own?.on === false ? ", and is off" : ""}.`];
  if (isRefused(plugin)) return ["Problem", "Does not run."];
  if (plugin.on) return plugin.why === "" ? ["On", runs(plugin, listed).replace(/^./, (first) => first.toUpperCase())] : ["Problem", "Is on, but has a problem."];
  return plugin.why === "" ? ["Off", "Is off. You turned it off."] : ["Problem", "Was stopped."];
}

function Kept({ plugin, theOwn, page, waits, plugins, again, done }: {
  plugin: PluginKept;
  theOwn: PluginOwn | undefined;
  /** It has a page of its own in the app now. */
  page: boolean;
  waits: boolean; plugins: PluginsFromFiles;
  /** Reads its file again, where the browser can. */
  again: (() => void) | null;
  /** What was done, for whoever hears the page. */
  done(said: string, removed: boolean): void;
}) {
  const [step, setStep] = useState<Step>("nothing"), [busy, setBusy] = useState(false), [refused, setRefused] = useState<string | null>(null);
  const first = useRef<HTMLButtonElement>(null), heading = useRef<HTMLHeadingElement>(null), back = useRef(false), id = useId();
  useEffect(() => {
    if (back.current) first.current?.focus(); // only now is the button there again
    back.current = false;
  }, [step]);
  useEffect(() => {
    if (refused !== null && isLost(document.activeElement)) heading.current?.focus(); // the button that was pressed was disabled meanwhile, or is gone
  }, [refused]);
  const { name, stands_in_for: own } = plugin, title = titleOf(plugin), [state, words] = stateOf(plugin, theOwn, page), quiet = waits || busy;
  const does = async (what: Promise<Answered<null>>, said: string, removed = false) => {
    setBusy(true);
    setRefused(null);
    const answer = await what;
    setBusy(false);
    setStep("nothing");
    if ("why" in answer) setRefused(answer.why);
    else done(said, removed);
  };
  const go = (next: Step) => {
    setStep(next);
    back.current = next === "nothing";
  };
  const remove = (data: boolean) => void does(plugins.remove(name, data), `${inMarks(title)} ${plugin.there ? "was removed" : "is gone"}${data ? ", and what it had kept was deleted." : ". What it has kept is still in this browser."}`, true);
  const starts = isRefused(plugin) ? null : plugin.asks.length > 0 ? "Agree and start it" : plugin.aside ? "Use this one again" : plugin.on ? null : "Start it";
  return (
    <li className="lp-card" aria-labelledby={id}>
      <h3 ref={heading} id={id} tabIndex={-1} className="lp-card-title"><Sign /><Stranger>{title}</Stranger></h3>
      <p className="lp-card-text"><StateMark state={state} /> {words}{state === "On" && plugin.takes !== null && ` ${takesTime(plugin.takes)}`}</p>
      {plugin.why !== "" && plugin.asks.length === 0 && <div className="lp-warned lp-told">{isRefused(plugin) ? <Reason why={plugin.why} /> : <div><Why plugin={plugin} /></div>}</div>}
      {plugin.asks.length > 0 && <Asks words={plugin.asks} seesNames={plugin.asks.includes("names")} isNew />}
      <p className="lp-card-text">
        {plugin.version !== null && `Version ${plugin.version}. `}Loaded from a file{own !== null && `, for the place of LeafPeek's own ${own}`}. Takes {megabytes(plugin.bytes)} in this browser.
      </p>
      {refused !== null && <Refused why={refused} />}
      <div className="lp-card-actions" hidden={step !== "nothing"}>
        {plugin.there && starts !== null && <button type="button" className="lp-button" disabled={quiet} onClick={() => void does(plugins.start(plugin), `${inMarks(title)} starts.`)}>{starts}</button>}
        {plugin.there && !plugin.aside && again && <button type="button" className="lp-button" disabled={quiet} onClick={again}>Load its file again</button>}
        {plugin.there && own !== null && !plugin.aside && <button type="button" className="lp-button" disabled={quiet} onClick={() => void does(plugins.goBack(name), `LeafPeek's own ${own} has its place back. ${inMarks(title)} keeps what it has.`)}>Go back to LeafPeek's own {own}</button>}
        <button ref={first} type="button" className="lp-button" disabled={quiet} onClick={() => setStep(plugin.there ? "remove" : "delete")}>{plugin.there ? "Remove…" : "Delete what it has kept…"}</button>
        {page && plugin.there && !plugin.aside && <Link to={{ page: "plugin", name }}>Its page and settings</Link>}
      </div>
      {step !== "nothing" && <Leaving plugin={plugin} step={step} go={go} busy={quiet} going={busy} remove={remove} />}
    </li>
  );
}

function Own({ plugin, page }: { plugin: PluginOwn; page: boolean }) {
  const { name, title, on, replaced, problem, takes } = plugin;
  const state = replaced ? "Off" : problem !== "" ? "Problem" : on ? "On" : "Off";
  return (
    <li>
      <StateMark state={state} /> {page && !replaced ? <Link to={{ page: "plugin", name }}>{title}</Link> : title}
      {": "}{replaced ? "stands aside for the one from a file." : problem !== "" ? problem : on ? `${runs(plugin, page)}${takes === null ? "" : ` ${takesTime(takes)}`}` : "is off."}
    </li>
  );
}

function Manage({ plugins, listed }: { plugins: PluginsFromFiles; listed: readonly Pick<ViewPlugin, "name">[] }) {
  const now = useSyncExternalStore(useCallback((told: () => void) => plugins.subscribe(told), [plugins]), () => plugins.current(), () => plugins.current());
  const [list, setList] = useState<PluginList | null>(null), [said, setSaid] = useState("");
  const newest = useRef(0), says = useRef<HTMLParagraphElement>(null);
  const refresh = useCallback(async () => {
    const its = (newest.current += 1), found = await plugins.list();
    if (its === newest.current && "answer" in found) setList(found.answer);
  }, [plugins]);
  useEffect(() => {
    void refresh();
    const stop = plugins.subscribe(() => void refresh());
    return () => {
      newest.current += 1;
      stop();
    };
  }, [plugins, refresh]);
  /** The button that was pressed is often gone now, so the focus goes to the words. */
  const tell = (words: string) => {
    setSaid(words);
    says.current?.focus();
    void refresh();
  };
  const loading = useLoading(plugins, ({ file }: LookedAt) => tell(`${inMarks(file.title)} was loaded. The list below says whether it runs.`));
  useEffect(() => { if (loading.stage.at !== "nothing") setSaid(""); }, [loading.stage.at]); // another file: what was said of the one before is over
  const { stage } = loading, waits = now.waits !== null, isListed = (name: string) => listed.some((one) => one.name === name);
  return (
    <>
      <header className="lp-page-head"><h1>{MANAGE}</h1></header>
      <LoadPlugin stage={stage} waits={now.waits} lasts={now.lasts} stands={(name) => list?.own.some((own) => own.name === name && own.replaced) ?? false} pick={loading.pick} take={loading.take} load={loading.load} leave={loading.leave} />
      <p ref={says} tabIndex={-1} role="status" className="lp-card-text lp-ending">{said}</p>
      {list !== null && now.waits === null && (
        <>
          <section className="lp-told" aria-label="Plugins from files">
            <h2 className="lp-card-title">From files</h2>
            {list.plugins.length === 0 ? <p className="lp-card-text">You have loaded none.</p> : (
              <ul className="lp-kept">
                {list.plugins.map((plugin) => <Kept key={plugin.name} plugin={plugin} theOwn={list.own.find(({ name }) => name === plugin.name)} page={isListed(plugin.name)} waits={waits || stage.at === "looking" || (stage.at === "looked" && stage.loading)} plugins={plugins} again={loading.again(plugin.name)}
                  done={(words, removed) => {
                    if (removed) loading.forget(plugin.name);
                    tell(words);
                  }} />)}
              </ul>
            )}
          </section>
          <section className="lp-told" aria-label="LeafPeek's own plugins">
            <h2 className="lp-card-title">LeafPeek's own</h2>
            <ul className="lp-asks lp-own">{list.own.map((plugin) => <Own key={plugin.name} plugin={plugin} page={isListed(plugin.name)} />)}</ul>
          </section>
        </>
      )}
    </>
  );
}

/** @param listed the plugins of the newest view, each of which has a page of its own. None before a game is shared */
export function ManagePlugins({ plugins, listed }: { plugins: PluginsFromFiles; listed: readonly Pick<ViewPlugin, "name">[] }) {
  // Another reader: nothing that was begun with the one before it holds any more
  const [its, setIts] = useState({ plugins, number: 0 });
  if (its.plugins !== plugins) setIts({ plugins, number: its.number + 1 });
  return <Manage key={its.number} plugins={plugins} listed={listed} />;
}
