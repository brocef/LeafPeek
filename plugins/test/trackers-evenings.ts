// Evenings by chance for the Progression Tracker's files: sessions begin and end, the folder answers late or refuses, and LeafPeek ends at any moment. What must hold is looked at after each step, and not only at the end.
import { Disk, Player, type Saved, dateOf } from "./trackers-files.js";

/** Numbers by chance, the same for the same seed. */
export class Chance {
  #state: number;

  constructor(seed: number) {
    this.#state = (seed * 0x9e3779b1) >>> 0;
  }

  /** From 0 to just below 1. */
  next(): number {
    this.#state = (this.#state + 0x6d2b79f5) >>> 0;
    let mixed = this.#state;
    mixed = Math.imul(mixed ^ (mixed >>> 15), mixed | 1);
    mixed ^= mixed + Math.imul(mixed ^ (mixed >>> 7), mixed | 61);
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 2 ** 32;
  }

  percent(so: number): boolean {
    return this.next() * 100 < so;
  }

  of<One>(all: readonly One[]): One {
    return all[Math.floor(this.next() * all.length)]!;
  }
}

/** What the test knows of a session, by its beginning. */
interface Known {
  /** What it must have gained by now. */
  exp: number;
  /** What was told of its time after it had ended: it may have that too. */
  late: number;
  /** What was told of its time since it was paused last. It counts, and is not in current.json until the session goes on or ends. */
  sincePause: number;
  /** Times between which gains count. The last is open while it runs. */
  runs: [from: number, to: number][];
}

/** What can be refused for a while. */
const KINDS = ["write current.json", "write current.json", "remove current.json", "remove current.json", "move current.json", "append sessions.jsonl", "move sessions.jsonl", "read sessions", "list"] as const;
const REASONS = ["failed", "no room", "too many"] as const;
/** What keeps a line from being added. The others never keep a click on Start from working. */
const KEEPS_THE_LINE = ["append sessions.jsonl", "move sessions.jsonl", "read sessions.jsonl", "list"];

/** Which of the evenings met which row of the spec's table, so that a test can say that they were there at all. */
export type Met = Record<"ends" | "goodbyes" | "refused" | "waited" | "back" | "lost" | "twice" | "set aside" | "full", number>;

/** Plays one evening. An error says what does not hold. */
export async function evening(seed: number, met: Met): Promise<void> {
  const chance = new Chance(seed), steps: string[] = [], disk = new Disk(), known = new Map<string, Known>();
  const refused = new Set<string>();
  /** Sessions that the spec lets be there twice. */
  const twice = new Set<string>();
  const fails = (why: string): never => { throw new Error(`evening ${seed}: ${why}\n${steps.join("\n")}\ncurrent.json: ${disk.text("current.json")}\nthe lists: ${JSON.stringify(disk.sessions.slice(-6).map(({ started, exp, seconds }) => [started, exp, seconds]))}`); };
  const holds = (right: boolean, why: string): void => { if (!right) fails(why); };
  const line = (started: string): Saved[] => disk.sessions.filter((one) => one.started === started);

  if (chance.percent(3)) {
    met.full += 1;
    disk.lay("sessions.jsonl", `{"filled": "${"x".repeat(chance.of([999_500, 999_750, 1_200_000]))}"}\n`);
  }

  /** What holds whenever something has changed on the disk. */
  let [before, kept]: [string[], Saved | null] = [[], null];
  function looksAtTheDisk(): void {
    const sessions = disk.sessions, now = sessions.map((one) => JSON.stringify(one)), current = disk.current;
    holds(before.every((one, at) => now[at] === one), "a line of the list was changed or went");
    for (const { started } of sessions.slice(before.length)) if (started !== undefined) holds(twice.has(started) || line(started).length === 1, `${started} is in the list twice`);
    if (kept && kept.started !== current?.started) {
      const copies = disk.names.filter((name) => name.startsWith("current-in-the-list")).map((name) => JSON.parse(disk.text(name)!) as Saved);
      holds(line(kept.started).length > 0, `current.json lost ${kept.started}, which is in no list`);
      if (copies.some((one) => JSON.stringify(one) === JSON.stringify(kept))) met["set aside"] += 1;
    }
    for (const one of [...sessions.slice(before.length), ...(current ? [current] : [])]) {
      const its = known.get(one.started);
      if (its && one.ended) holds(one.exp >= its.exp && one.exp <= its.exp + its.late, `${one.started} is saved with ${one.exp} EXP, and it gained ${its.exp}, or up to ${its.late} more that were told late`);
    }
    [before, kept] = [now, current];
  }

  let [time, pictureAt, lateness, lastSave]: [number, number, number, number] = [100, 100, 0, -Infinity];
  let player!: Player;
  const refusedNow = (use: string): boolean => [...refused].some((kind) => use.startsWith(kind));

  /** Of 100 uses so many are refused, each by itself. */
  let flaky = 0;
  /** Whether the last answer to a save of current.json was no, and the same of the last try to add a line. A refusal excuses only what the spec's table names for that use: nothing is excused by a copy that cannot be removed. */
  let [saveRefused, lineMissing] = [false, false];
  /** What lay in current.json when LeafPeek started, if its session is in the list too. */
  let found: Saved | null = null;
  /** A session that was shown again although it was in the list, and how many lines it had there. */
  let cameBack: { started: string; lines: number } | null = null;

  /** Answers the use that waits. */
  async function answers(): Promise<void> {
    const use = player.waitsFor!;
    if (refusedNow(use) || (use !== "read current.json" && chance.percent(flaky))) {
      met.refused += 1;
      if (use === "write current.json") saveRefused = true;
      // A session without an end is shown when sessions.jsonl cannot be read, and a list that became full is passed over
      if (found && (/^read sessions-\d/.test(use) || (!found.ended && /^(read sessions|list$)/.test(use)))) twice.add(found.started);
      steps.push(`  ${use}: refused`);
      await player.settle(chance.of(REASONS));
      if (KEEPS_THE_LINE.includes(use)) lineRefused = lineMissing = true;
    } else {
      steps.push(`  ${use}`);
      if (use === "write current.json") [lastSave, saveRefused] = [time, false];
      if (use === "append sessions.jsonl") lineMissing = false;
      await player.settle("done");
    }
    looksAtTheDisk();
  }
  const settles = async (): Promise<void> => { while (player.waitsFor) await answers(); };

  /** The click that waits or has just taken effect, by the date that the new session must have. */
  let [clicked, lineRefused]: [{ does: "Start session" | "Clear"; at: string; time: number; told: number; on: string | null } | null, boolean] = [null, false];
  /** The session that was shown last. */
  let shown: string | null = null;

  /** What holds after each drawing. */
  function looksAtThePanel(): void {
    const now = player.shown;
    if (shown !== null && now?.started !== shown) {
      holds(line(shown).length > 0, `${shown} left the screen and is in no list`);
      if (now) holds(clicked?.at === now.started, `${now.started} began, and no click did that`);
    }
    if (now && !known.has(now.started)) known.set(now.started, { exp: gained.slice(clicked!.told).filter((one) => one.time >= clicked!.time).reduce((sum, { amount }) => sum + amount, 0), late: 0, sincePause: 0, runs: [[clicked!.time, Infinity]] });
    shown = now?.started ?? null;
  }
  /** All that was told since the plugin started. */
  let gained: { time: number; amount: number }[] = [];

  async function starts(): Promise<void> {
    const left = disk.current, its = left ? line(left.started) : [];
    // What the spec's table says of it
    const isThere = left !== null && (left.ended ? its.some((one) => one.ended === left.ended) : its.some((one) => one.seconds >= left.seconds));
    if (left && its.length > 0 && !isThere) {
      twice.add(left.started);
      met.twice += 1;
    }
    found = isThere ? left : null;
    cameBack = left && !left.ended ? { started: left.started, lines: its.length } : null;
    steps.push("LeafPeek starts");
    [gained, shown, clicked, lineRefused, saveRefused, lineMissing] = [[], null, null, false, false, false];
    player = await Player.starts(disk, { time, answers: null });
    await settles();
    if (!player.drawing) await player.after(0);
    pictureAt = time;
    const now = player.shown;
    if (left && !isThere) {
      holds(now?.started === left.started || (left.ended !== undefined && line(left.started).length > its.length), `${left.started} was in current.json, and is neither shown nor in a list`);
      met.back += 1;
    }
    if (now) {
      // Where sessions.jsonl cannot be read, a session with its end waits on the panel
      holds(now.started === left?.started && now.exp === left.exp && (!isThere || twice.has(now.started) || (left.ended !== undefined && lineRefused)), `what is shown is not what was kept: ${JSON.stringify(now)}`);
      // The line of an ended session can have more in it than its copy, which was told late before that could be saved
      known.set(now.started, { exp: now.exp, late: left?.ended ? Math.max(0, ...its.map(({ exp }) => exp - now.exp)) : 0, sincePause: 0, runs: [] });
    }
    shown = now?.started ?? null;
  }

  /** Something is done, and the folder answers all, some or none of what comes of it. */
  async function then(): Promise<void> {
    if (player.waitsFor && lateness > 0) met.waited += 1;
    while (player.waitsFor && !chance.percent(lateness)) await answers();
    looksAtThePanel();
  }

  async function after(seconds: number): Promise<void> {
    time += seconds;
    steps.push(`${seconds} s later`);
    await player.after(seconds);
    time = pictureAt = player.time;
    await then();
  }

  /** Each amount is there once, so that the sum tells what is missing. */
  let amount = 1;
  async function gains(): Promise<void> {
    amount += 1 + Math.floor(chance.next() * 5);
    const isLate = chance.percent(player.shown?.status === "ended" ? 60 : 15), over = known.get(player.shown?.started ?? "")?.runs.at(-1)?.[1] ?? Infinity;
    const at = !isLate ? time + 0.01 : Math.min(time, over) - 0.25;
    steps.push(`${amount} EXP, gained at ${at.toFixed(2)}`);
    gained.push({ time: at, amount });
    for (const [started, one] of known) {
      const [from, to] = one.runs.at(-1) ?? [Infinity, -Infinity];
      if (at < from || at > to) continue;
      if (to === Infinity) one.exp += amount;
      else if (player.shown?.started !== started) continue;
      else if (player.shown.status === "paused") {
        one.exp += amount;
        one.sincePause += amount;
      } else one.late += amount; // perhaps its line is there by now
    }
    await player.gains(amount, at);
    await then();
  }

  async function clicks(button: string): Promise<void> {
    steps.push(`click on ${button}`);
    const now = player.shown, its = now && known.get(now.started);
    if (button === "Start session" || button === "Clear") {
      // A session is known by its beginning here, so no two may have the same. The plugin counts from the last picture on
      time = player.time += 0.01;
      // One on a drawing from before the last click has begun a session does nothing: that click was made on the same session, its line is there, and nothing of it is waited for any more
      const isTooLate = now !== null && clicked?.does === "Start session" && clicked.on === now.started && !lineRefused && line(now.started).length > (now.started === cameBack?.started ? cameBack.lines : 0) && [null, "write current.json"].includes(player.waitsFor);
      if (isTooLate) steps.push("  which is too late");
      else [clicked, lineRefused] = [{ does: button, at: dateOf(time), time: pictureAt, told: gained.length, on: now?.started ?? null }, false];
    }
    if (button === "Resume") its!.runs.push([pictureAt, Infinity]);
    if (button === "Pause" || (button === "End" && now!.status === "running")) its!.runs.at(-1)![1] = pictureAt;
    if (its && (button === "Resume" || button === "End")) its.sincePause = 0;
    await player.clicks(button);
    await then();
  }

  /** Nothing waits any more. Then a click has taken effect, unless the line was refused. */
  async function calm(): Promise<void> {
    await settles();
    steps.push("calm");
    await player.after(0);
    pictureAt = time;
    await settles();
    await player.after(0);
    pictureAt = time;
    looksAtThePanel();
    const now = player.shown, its = now && known.get(now.started);
    if (now && its) holds(now.exp >= its.exp && now.exp <= its.exp + its.late, `${now.started} is shown with ${now.exp} EXP, and it gained ${its.exp}, or up to ${its.late} more that were told late`);
    if (!clicked || lineRefused) return;
    holds((player.shown?.started ?? null) === (clicked.does === "Clear" ? null : clicked.at) || (clicked.does === "Start session" && known.has(clicked.at)), `the click on ${clicked.does} has no effect`);
  }

  /** LeafPeek ends without a goodbye. */
  async function ends(): Promise<void> {
    met.ends += 1;
    const use = player.waitsFor, done = use !== null && !refusedNow(use) && chance.percent(50), now = player.shown;
    // One thing is done after the other: the first save of a new session waits while the copy of the one before is still being taken away
    const saves = use === "write current.json" || (use !== null && disk.current !== null);
    steps.push(`LeafPeek ends${use ? ` at ${use}, which is ${done ? "" : "not "}done` : ""}`);
    await player.killed({ done });
    looksAtTheDisk();
    if (now && disk.current?.started !== now.started && line(now.started).length === 0) {
      met.lost += 1;
      // Only where the last save was refused or is still under way, or within 10 seconds of the click that began it
      holds(saves || saveRefused || time - (known.get(now.started)?.runs[0]?.[0] ?? -Infinity) <= 10, `${now.started} is lost, and every save had worked`);
    }
    if (now?.status === "running" && use === null && !saveRefused) holds(time - Math.max(lastSave, known.get(now.started)?.runs.at(-1)?.[0] ?? 0) <= 10 + 12, "the last save is too long ago");
  }

  async function saysGoodbye(): Promise<void> {
    met.goodbyes += 1;
    const now = player.shown, isCut = chance.percent(20);
    steps.push("goodbye");
    const { over } = await player.goodbye();
    while (player.waitsFor && !(isCut && chance.percent(40))) await answers();
    if (player.waitsFor) {
      steps.push("  which takes too long");
      await player.killed();
      looksAtTheDisk();
      return;
    }
    await over;
    looksAtTheDisk();
    // Lost is only what was neither saved nor added: of a session that goes on, since the last save, and of an ended one only where both were refused. A click on Start that had taken effect has begun another one
    if (!now || (saveRefused && (now.status !== "ended" || lineMissing))) return;
    const its = known.get(now.started)!, saved = [...line(now.started), ...(disk.current?.started === now.started ? [disk.current] : [])].map(({ exp }) => exp);
    holds(saved.some((exp) => exp >= its.exp - its.sincePause && exp <= its.exp + its.late), `after the goodbye ${now.started} is there with ${saved.join(" and ") || "no"} EXP, and it gained ${its.exp}`);
  }

  await starts();
  for (let step = 0; step < 60; step += 1) {
    if (chance.percent(8)) lateness = chance.of([0, 0, 30, 60, 90, 100]);
    if (chance.percent(8)) flaky = chance.of([0, 0, 10, 30]);
    if (chance.percent(8)) {
      refused.clear();
      if (chance.percent(60)) refused.add(chance.of(KINDS));
      if (chance.percent(20)) refused.add(chance.of(KINDS));
    }
    // A moment that else is rare: the line is there, and current.json still is
    const does = player.waitsFor === "remove current.json" && chance.percent(25) ? 95 : chance.next() * 100;
    if (does < 30) await after(chance.of([0.5, 1, 2.5, 5, 11]));
    else if (does < 50) await gains();
    else if (does < 82) await clicks(chance.of(player.buttons.filter((button) => button !== "Not now" && button !== "Finish")));
    else if (does < 92) await calm();
    else {
      await (does < 96 ? ends() : saysGoodbye());
      time += chance.of([1, 20]);
      await starts();
    }
  }
  // And then everything works again
  refused.clear();
  [lateness, flaky] = [0, 0];
  steps.push("everything works again");
  await calm();
  await after(11);
  await calm();
  if (player.buttons.includes("End")) await clicks("End");
  await after(11);
  await calm();
  const last = player.shown;
  holds(disk.current === null && player.notice === "", `current.json is still there, and the notice is "${player.notice}"`);
  if (last) holds(last.status === "ended" && line(last.started).length >= 1, `${last.started} is not in the list`);
  for (const { started } of disk.sessions) if (started !== undefined) holds(line(started).length === 1 || twice.has(started), `${started} is in the list twice`);
  holds(player.log.length === 0, `the log says ${player.log.join(", ")}`);
}
