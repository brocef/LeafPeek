"use client";
// Settings: the owners (LeafPeek, then each plugin by title) and the form for the one chosen, built from its declarations and
// its values (the parent spec's "Settings on the page"). A switch and a list send when changed; a field sends on Enter or when
// it is left, only when its text differs from the value shown and the page's own check takes it. The field then says
// "Saving…" until the view holds the sent value. From then on it follows the view: "Saved", or "Not saved; see the notices." while
// the view says that the host could not write the value (the view's `unsaved`). It says the host's reason when the host refuses, and
// "Not saved…" too when the host took it and no view holds it 5 seconds later; these two stay until the field changes.
import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import type { Json } from "../read/basics.js";
import type { Control, Declaration, ReadView, ViewPlugin } from "../read/view.js";
import { allowed, check, NO_LIMIT } from "./allowed.js";
import { AskButton, openMessage } from "./Ask.js";
import { Missing } from "./Missing.js";
import { Named } from "./Named.js";
import { Link } from "./navigation.js";
import { RunSwitch } from "./PluginPage.js";
import type { Sender } from "./send.js";
import { Switch } from "./Switch.js";

export const CORE = "core";
export const SAVING = "Saving…";
export const SAVED = "Saved";
export const NOT_SAVED = "Not saved; see the notices.";
export const RESTART = "Applies when LeafPeek next starts.";
/** Said where icons can be shown. */
export const CREDIT = "Item icons: the game's artwork, © Nexon.";
/** Milliseconds after the host took a value within which a view should hold it. */
export const HELD_WITHIN = 5000;
/** A plugin's setting drawn as its Run switch, not a second time. */
export const RUN = "started";

/** "log_files_kept" as "Log files kept". */
export function labelOf(name: string): string {
  const spaced = name.replaceAll("_", " ");
  return spaced.charAt(0).toUpperCase() + spaced.slice(1);
}

function shownText(setting: Declaration, value: Json): string {
  if (typeof value === "string") return value;
  if (setting.no_limit !== null && value === setting.no_limit) return NO_LIMIT;
  return typeof value === "number" ? String(value) : "";
}

/** A field's status once a view has held the sent value: the words come from the newest view each time the field is drawn. */
const HELD = Symbol("held");

/** Sending one value and following it until the view holds it, and from then on whether the value the view holds is in the file.
 * `unsaved`: the host could not write the value the view holds. */
function useSending(current: Json, unsaved: boolean, send: Sender | null) {
  const [status, setStatus] = useState<string | typeof HELD | null>(null);
  const pending = useRef<{ value: Json; taken: boolean } | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const latest = useRef(current);
  latest.current = current;
  const stop = () => {
    if (timer.current !== null) clearTimeout(timer.current);
    timer.current = null;
  };
  useEffect(() => stop, []);
  useEffect(() => {
    const sent = pending.current;
    if (sent && sent.taken && Object.is(sent.value, current)) {
      pending.current = null;
      stop();
      setStatus(HELD);
    }
  }, [current]);

  const sendValue = async (message: Record<string, unknown>, value: Json) => {
    if (!send) return;
    stop();
    pending.current = { value, taken: false };
    setStatus(SAVING);
    const answer = await send(message);
    if (pending.current?.value !== value) return; // changed again meanwhile
    if (!answer.taken) {
      pending.current = null;
      setStatus(answer.reason);
      return;
    }
    pending.current = { value, taken: true };
    if (Object.is(value, latest.current)) {
      pending.current = null;
      setStatus(HELD);
      return;
    }
    timer.current = setTimeout(() => {
      timer.current = null;
      if (pending.current?.value === value) {
        pending.current = null;
        setStatus(NOT_SAVED);
      }
    }, HELD_WITHIN);
  };
  const clear = () => {
    stop();
    pending.current = null;
    setStatus(null);
  };
  const held = status === HELD;
  return { status: held ? (unsaved ? NOT_SAVED : SAVED) : status, held, setStatus, sendValue, clear };
}

/** Whether a text field's text stands for this value: "1.50" does for 1.5. */
function standsFor(setting: Declaration, text: string, value: Json): boolean {
  if (text === shownText(setting, value)) return true;
  const found = check(setting, text);
  return "value" in found && Object.is(found.value, value);
}

function Field({ owner, setting, value, unsaved, send }: {
  owner: string; setting: Declaration; value: Json; unsaved: boolean; send: Sender | null;
}) {
  const label = labelOf(setting.name);
  const id = useId();
  const described = `${id}-about`;
  const { status, held, setStatus, sendValue, clear } = useSending(value, unsaved, send);
  const message = (next: Json) => ({ type: "setting", owner, name: setting.name, value: next });
  const [text, setText] = useState(() => shownText(setting, value));
  const changed = useRef(false); // holds text not yet sent
  const missed = useRef(false); // the value changed while the field had focus and nothing was typed
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => {
    const focused = input.current !== null && input.current.ownerDocument.activeElement === input.current;
    if (changed.current) return;
    if (focused) missed.current = true;
    else setText(shownText(setting, value));
  }, [value]);

  const submit = () => {
    if (!changed.current) {
      if (missed.current) setText(shownText(setting, value)); // left with nothing typed: show the value it missed
      missed.current = false;
      return;
    }
    if (text === shownText(setting, value)) {
      changed.current = false;
      return;
    }
    const found = check(setting, text);
    if ("problem" in found) {
      setStatus(found.problem);
      return;
    }
    changed.current = false;
    void sendValue(message(found.value), found.value);
  };
  const pressed = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === "Enter") submit();
  };

  let control;
  let outdated = false; // a text field with focus keeps its text when the value changes elsewhere: "Saved" is not about that text
  if (setting.type === "boolean") {
    control = <Switch label={label} quiet on={value === true} change={send ? (on) => { clear(); void sendValue(message(on), on); } : null} />;
  } else if (setting.choices !== null) {
    const choices = setting.choices.includes(shownText(setting, value)) ? setting.choices : [shownText(setting, value), ...setting.choices];
    control = (
      <select id={id} className="lp-select" value={shownText(setting, value)} disabled={!send} aria-describedby={described}
        onChange={(event) => { clear(); void sendValue(message(event.target.value), event.target.value); }}>
        {choices.map((choice) => <option key={choice} value={choice}>{choice}</option>)}
      </select>
    );
  } else {
    const numeric = setting.type === "integer" || setting.type === "number";
    // The keys that a phone shows for numbers have no letters, and often no minus
    const keys = !numeric || setting.no_limit !== null ? undefined : setting.type === "integer" ? "numeric" : "decimal";
    outdated = held && !standsFor(setting, text, value);
    control = (
      <input ref={input} id={id} className={`lp-field${numeric ? " lp-field-number" : ""}`} type="text"
        inputMode={keys} value={text} disabled={!send}
        aria-describedby={described} title={numeric ? allowed(setting) : undefined}
        onChange={(event) => { changed.current = true; missed.current = false; clear(); setText(event.target.value); }} onKeyDown={pressed} onBlur={submit} />
    );
  }
  return (
    <div className="lp-setting">
      {setting.type === "boolean" ? <span className="lp-setting-label" aria-hidden="true">{label}</span>
        : <label className="lp-setting-label" htmlFor={id}>{label}</label>}
      <span id={described} className="lp-setting-about">
        {setting.description}{setting.restart && <> <span className="lp-restart">{RESTART}</span></>}
      </span>
      <span className="lp-setting-control">{control}</span>
      <span className="lp-setting-status" role="status">{outdated ? null : status}</span>
    </div>
  );
}

/** The owner's settings file and log, opened on the computer that runs LeafPeek, where the program offers it. */
function Files({ owner, can, send }: { owner: string; can: readonly Control[]; send: Sender | null }) {
  if (!can.includes("configure") && !can.includes("logs")) return null;
  return (
    <div className="lp-setting lp-setting-files">
      {can.includes("configure") && <AskButton label="Open settings file" message={openMessage("configure", owner)} send={send} />}
      {can.includes("logs") && <AskButton label="Open log" message={openMessage("logs", owner)} send={send} />}
    </div>
  );
}

function Form({ owner, declarations, values, unsaved, plugin, can, send }: {
  owner: string; declarations: Declaration[]; values: Record<string, Json>; unsaved: string[]; plugin: ViewPlugin | null;
  can: readonly Control[]; send: Sender | null;
}) {
  const shown = plugin ? declarations.filter((d) => d.name !== RUN) : declarations;
  return (
    <div className="lp-form">
      <Files owner={owner} can={can} send={send} />
      {plugin && <div className="lp-setting lp-setting-switches"><RunSwitch plugin={plugin} send={send} /></div>}
      {shown.map((setting) => (
        <Field key={setting.name} owner={owner} setting={setting} value={values[setting.name] ?? null}
          unsaved={unsaved.includes(setting.name)} send={send} />
      ))}
      {shown.length === 0 && !plugin && <p className="lp-empty">Nothing to change here.</p>}
    </div>
  );
}

export function Settings({ owner = CORE, view, send }: { owner?: string; view: ReadView; send: Sender | null }) {
  const plugin = owner === CORE ? null : view.plugins.find((p) => p.name === owner) ?? null;
  const core = Object.hasOwn(view.declarations, CORE) ? view.declarations[CORE] : [];
  const credited = owner === CORE && (view.icons !== null || core.some((d) => d.name === "item_icons"));
  const owners: Pick<ViewPlugin, "name" | "title" | "from">[] = [{ name: CORE, title: "LeafPeek", from: "leafpeek" }, ...view.plugins];
  return (
    <>
      <header className="lp-page-head"><h1>Settings</h1></header>
      <div className="lp-settings">
        <nav className="lp-owners" aria-label="Whose settings">
          {owners.map((o) => (
            <Link key={o.name} to={{ page: "settings", owner: o.name }} className={`lp-nav${o.name === owner ? " lp-nav-current" : ""}`}
              current={o.name === owner}><Named plugin={o} /></Link>
          ))}
        </nav>
        {owner !== CORE && plugin === null ? <Missing name={owner} /> : (
          <div>
            <Form key={owner} owner={owner} declarations={Object.hasOwn(view.declarations, owner) ? view.declarations[owner] : []}
              values={plugin ? plugin.settings : view.settings}
              unsaved={Object.hasOwn(view.unsaved, owner) ? view.unsaved[owner] : []} plugin={plugin}
              can={view.controls?.can ?? []} send={send} />
            {credited && <p className="lp-credit">{CREDIT}</p>}
          </div>
        )}
      </div>
    </>
  );
}
