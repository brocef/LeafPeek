"use client";
// The first part of "Manage plugins": the button that asks for a file, and what the player reads before any of its code runs. The words of the stranger who wrote it stand in marks (Stranger.tsx).
import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import type { LookedAt } from "../reader/plugins/from-files.js";
import { MANAGE } from "./Sidebar.js";
import { ALWAYS, allOf, compared, inWords, megabytes, refusal } from "./plugin-words.js";
import { Stranger } from "./Stranger.js";
import type { Stage } from "./useLoading.js";

/** Shown before each "Load". What it says is held to section 2 of the plugin kit's spec: what shutting a plugin in stops, and what it does not. */
export const HONEST = "LeafPeek does not know who wrote this plugin, and has not checked it. It cannot reach the internet, your accounts or your files. It can show you wrong numbers, draw something that looks like LeafPeek, and slow your computer down, sometimes until you close all tabs with LeafPeek. You can remove it at any time.";
/** Party Quester is the one plugin whose numbers a page can pass on. */
const TO_THE_PARTY = "If you share your party quest with your party, the others see the numbers that this plugin gives.";

/** Why a file is not taken, in paragraphs. */
export function Reason({ why }: { why: string }) {
  const { says, more, quotes } = refusal(why);
  return <><p>{says}</p>{more !== null && <p>{more}</p>}{quotes !== null && <p><Stranger>{quotes}</Stranger></p>}</>;
}

/** The same, read out at once. */
export function Refused({ why, children }: { why: string; children?: ReactNode }) {
  return (
    <div className="lp-banner lp-tone-bad" role="alert">
      <span className="lp-mark" aria-hidden="true">✕</span>
      <div className="lp-banner-text lp-told">{children}<Reason why={why} /></div>
    </div>
  );
}

function List({ title, lines }: { title: string; lines: readonly string[] }) {
  const id = useId();
  if (lines.length === 0) return null;
  return (
    <div>
      <h3 id={id} className="lp-asks-title">{title}</h3>
      <ul className="lp-asks" aria-labelledby={id}>{lines.map((line) => <li key={line}>{line}</li>)}</ul>
    </div>
  );
}

/** What words of a manifest let a plugin see, when it is told something, and what it keeps.
 * @param room bytes that it may keep, where the page says that further down */
export function Asks({ words, seesNames, room, isNew = false }: { words: readonly string[]; seesNames: boolean; room?: number; isNew?: boolean }) {
  const { sees, told, keeps } = inWords(words, seesNames, room);
  return (
    <>
      <List title={isNew ? "New: it also gets to see" : "It gets to see"} lines={isNew ? sees : [`${ALWAYS}.`, ...sees]} />
      <List title={isNew ? "New: it is also told when" : "It is told when"} lines={told} />
      <List title={isNew ? "New: it also keeps" : "It keeps"} lines={keeps} />
    </>
  );
}

function versions(before: string, now: string): string {
  const which = compared(now, before);
  if (which === 0) return `You have version ${before} already, and this file has the same number. If you load it, it starts anew.`;
  return `You have version ${before}. This file is version ${now}, which is ${which > 0 ? "newer" : "older"}.`;
}

/** Nothing on the page has the focus any more, such as after the button that had it was disabled or went. */
export const isLost = (at: Element | null): boolean => at === null || at === document.body || at.matches(":disabled");

function Question({ stage: { name, looked, loading, why }, asleep, stands, load, leave }: { stage: Extract<Stage, { at: "looked" }>; asleep: boolean; stands: boolean; load(copy: boolean): void; leave(): void }) {
  const { file } = looked, { title, version, before, stands_in_for: own, left_by } = file;
  const [copy, setCopy] = useState(file.copy);
  const heading = useRef<HTMLHeadingElement>(null), button = useRef<HTMLButtonElement>(null), id = useId();
  useEffect(() => heading.current?.focus(), [looked]); // whoever hears the page hears the question, and not the button that is gone
  useEffect(() => {
    if (why !== null && isLost(document.activeElement)) (button.current?.disabled ? heading : button).current?.focus();
  }, [why]);
  const all = <Asks words={allOf(file)} seesNames={file.sees_names} room={file.keeps} />;
  return (
    <section className="lp-card" aria-labelledby={id} aria-busy={loading}>
      <h2 ref={heading} id={id} tabIndex={-1} className="lp-card-title lp-ask-title">{before ? "Load this version?" : "Load this plugin?"}</h2>
      <dl className="lp-facts">
        <dt>Title, as its file says it</dt><dd><Stranger>{title}</Stranger></dd>
        <dt>Version</dt><dd>{version}</dd>
        <dt>File</dt><dd><Stranger>{name}</Stranger></dd>
      </dl>
      {before && <p className="lp-card-text">{versions(before.version, version)} What it has kept stays.</p>}
      {file.new.includes("title") && before && (
        <p className="lp-warned">The one that you have is called <Stranger>{before.title}</Stranger>. This may be the plugin of somebody else, and it gets what that one has kept.</p>
      )}
      {left_by !== null && (
        <p className="lp-warned">This browser still has data of an earlier plugin with the same name, <Stranger>{left_by}</Stranger>. This one gets them. If you do not want that, delete them first, in the list below.</p>
      )}
      {before ? (
        <>
          {file.new.some((word) => word !== "title") ? <Asks words={file.new} seesNames={file.sees_names} room={file.keeps} isNew /> : <p className="lp-card-text">It asks for nothing that you have not agreed to before.</p>}
          <details className="lp-more"><summary>All that it gets</summary><div className="lp-told">{all}</div></details>
        </>
      ) : all}
      {!file.sees_names && <p className="lp-card-text">LeafPeek does not tell it the names of other players.</p>}
      <p className="lp-card-text">It may keep up to {megabytes(file.keeps)} in this browser.</p>
      {own !== null && !stands && (
        <p className="lp-card-text">It takes the place of LeafPeek's own {own}, and is shown under that name with the word "file" before it. LeafPeek's own stops meanwhile and loses nothing. You can go back to it at any time.</p>
      )}
      {file.name === "party_quester" && <p className="lp-card-text">{TO_THE_PARTY}</p>}
      {file.copy && (
        <label className="lp-tick"><input type="checkbox" checked={copy} disabled={loading} onChange={(event) => setCopy(event.target.checked)} /> Give it a copy of what LeafPeek's own {own} has kept, so that it does not begin empty</label>
      )}
      {file.why_no_copy !== null && !before && left_by === null && <p className="lp-card-text">It begins without what LeafPeek's own {own} has kept. {file.why_no_copy}</p>}
      <p className="lp-honest">{HONEST}</p>
      {why !== null && <Refused why={why} />}
      <div className="lp-card-actions">
        <button ref={button} type="button" className="lp-button" disabled={asleep || loading} onClick={() => load(copy)}>Load</button>
        <button type="button" className="lp-button" disabled={loading} onClick={leave}>Do not load</button>
        <span className="lp-refused" role="status">{loading ? "Loading…" : ""}</span>
      </div>
    </section>
  );
}

export function LoadPlugin({ stage, waits, lasts, stands, pick, take, load, leave }: {
  stage: Stage;
  /** Why nothing can be loaded now, or null. */
  waits: string | null;
  /** What is loaded is there at the next visit. */
  lasts: boolean;
  /** Whether a plugin from a file has the place of LeafPeek's own of this name now. */
  stands(name: string): boolean;
  pick(): Promise<boolean>; take(file: File): void; load(copy: boolean): void; leave(): void;
}) {
  const field = useRef<HTMLInputElement>(null), button = useRef<HTMLButtonElement>(null);
  const choose = async () => { if (!await pick()) field.current?.click(); };
  const no = () => {
    leave();
    button.current?.focus();
  };
  return (
    <>
      <section className="lp-card" aria-label="Load a plugin">
        <p className="lp-card-text">A plugin is a file ending in .js that somebody gave you. Choose it, and you see what it wants before it runs.</p>
        {!lasts && waits === null && <p className="lp-card-text">LeafPeek keeps nothing in this browser now, so a plugin that you load is gone when you close this page.</p>}
        <div className="lp-card-actions">
          <button ref={button} type="button" className="lp-button" disabled={waits !== null || (stage.at === "looked" && stage.loading)} onClick={() => void choose()}>Load a plugin from a file</button>
          <input ref={field} type="file" accept=".js,text/javascript" hidden aria-label={`${MANAGE}: the file`} onChange={({ target }) => {
            const file = target.files?.[0];
            if (file) take(file);
            target.value = ""; // so that the same file can be chosen again
          }} />
          <span className="lp-refused" role="status">{waits ?? (stage.at === "looking" ? "Looking at the file…" : "")}</span>
        </div>
      </section>
      {stage.at === "refused" && <Refused why={stage.why}><p><Stranger>{stage.name}</Stranger> was not loaded.</p></Refused>}
      {stage.at === "looked" && <Question key={stage.looked.file.checksum} stage={stage} asleep={waits !== null} stands={stands(stage.looked.file.name)} load={load} leave={no} />}
    </>
  );
}
