// The Progression Tracker's files: what is there after each moment at which LeafPeek can end, and after each refusal (sections 5 and 6 of the spec, docs/work/2026-12-29-the-progression-tracker-is-written-with-the-plugin-kit/).
// The evenings by chance are in progression-tracker-chance.test.ts.
import { chmodSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import * as fs from "node:fs";
import { tmpdir } from "node:os";
import * as path from "node:path";
import { describe, expect, onTestFinished, test } from "vitest";
import { onDisk } from "../../web/plugin-kit/src/files-on-disk.js";
import { Saving } from "../progression_tracker/saving.js";
import { Disk, Player, type Saved, dateOf, lineOf, session } from "./trackers-files.js";

const [WRITE, READ, ADD, REMOVE] = ["write current.json", "read sessions.jsonl", "append sessions.jsonl", "remove current.json"];
/** What an ended session waits for, one after the other. */
const PUT_AWAY = [WRITE, READ, ADD, REMOVE];
const COPY = "the last session is saved, but its copy (current.json) could not be removed yet";
const NO_ROOM = "could not save the session: there is no room", NOT_WRITTEN = "could not save the session: LeafPeek could not write the file";
const KEPT = "kept from before; click Resume to go on";
/** Seconds after which it saves again, and tries again what was refused. */
const AGAIN = 11;

/** A plugin whose session has ended and is in its current.json, with its end. Each use of a file waits for the test from now on. */
async function ended(disk: Disk, exp = 10, time = 100): Promise<Player> {
  const player = await Player.starts(disk, { time });
  await player.plays(exp);
  await player.clicks("End");
  player.answers = null;
  return player;
}
/** Starts on what lies there, and everything works. */
const starts = (disk: Disk, time = 1000): Promise<Player> => Player.starts(disk, { time });
/** All that a next start makes of what lies there: the EXP of each line, of the session that is shown, and the names of the files. */
async function next(disk: Disk): Promise<{ lines: number[]; shown: number | null; files: string[] }> {
  const player = await starts(disk);
  expect(player.log).toEqual([]);
  return { lines: disk.exps, shown: player.shown?.exp ?? null, files: disk.names };
}
const inTheList = (...lines: number[]) => ({ lines, shown: null, files: ["sessions.jsonl"] });

describe("what rust/tracker/tests/files.rs says", () => {
  test("a kept session that is no text is set aside and not written over", async () => {
    const damaged = new Uint8Array([...new TextEncoder().encode('{"started": "'), 0xff, ...new TextEncoder().encode('"}')]), disk = new Disk({ "current.json": damaged });
    const player = await starts(disk);
    expect(player.notice).toBe("the kept session could not be read; it is kept as current-damaged.json");
    expect(disk.names).toEqual(["current-damaged.json"]);
    await player.plays(10);
    await player.clicks("Pause");
    await player.after(1);
    expect([disk.current?.exp, disk.files.get("current-damaged.json")]).toEqual([10, damaged]);
    expect(player.notice).toBe("the kept session could not be read; it is kept as current-damaged.json"); // it is not about saving, and stays
  });

  test("a session after an editor's mark is not written a second time", async () => {
    const one = session({ ended: "2026-12-10T11:00:00+00:00" }), list = `\ufeff${JSON.stringify(one)}\r\n`, disk = new Disk({ "current.json": JSON.stringify(one), "sessions.jsonl": list });
    await starts(disk);
    expect([disk.names, disk.text("sessions.jsonl")]).toEqual([["sessions.jsonl"], list]);
  });

  test("a crash keeps the session and pauses it", async () => {
    const disk = new Disk(), player = await starts(disk, 100);
    await player.plays(70);
    await player.after(AGAIN);
    await player.killed();
    const again = await starts(disk);
    expect([again.notice, again.shown]).toEqual([KEPT, expect.objectContaining({ status: "paused", exp: 70 })]);
    await again.clicks("Resume");
    await again.after(30);
    await again.gains(30);
    await again.clicks("Pause");
    expect(disk.current?.exp).toBe(100);
  });

  test("a crash while it waits for a fight keeps the time until the last EXP", async () => {
    const disk = new Disk(), player = await starts(disk, 100);
    await player.hand({ type: "settings", settings: { only_while_fighting: true } });
    await player.clicks("Start session");
    for (let times = 0; times < 6; times += 1) {
      await player.after(10);
      await player.gains(10);
    }
    for (let times = 0; times < 300; times += 1) await player.after(1);
    await player.killed();
    const again = await starts(disk);
    expect([again.notice, again.shown?.seconds, again.shown?.exp]).toEqual([KEPT, 50, 60]); // from the first gain on
  });

  test("a session that cannot be saved is not lost", async () => {
    const disk = new Disk(), player = await starts(disk, 100);
    await player.clicks("Start session");
    disk.folders.add("sessions.jsonl").add("current.json");
    await player.after(30);
    await player.gains(5000);
    await player.after(AGAIN);
    await player.after(0.5);
    expect(player.notice).toBe(NOT_WRITTEN);
    await player.clicks("Pause");
    await player.clicks("End");
    await player.after(5);
    await player.clicks("Start session");
    await player.after(0.5);
    expect([player.notice, player.shown]).toEqual([NOT_WRITTEN, expect.objectContaining({ exp: 5000, status: "ended" })]);
    disk.folders.clear();
    await player.clicks("Start session");
    await player.after(0.5);
    await player.after(0.5);
    expect([disk.exps, player.notice, player.shown]).toEqual([[5000], "", expect.objectContaining({ exp: 0, status: "running" })]);
  });

  test("a session that cannot be saved after the wait is tried again", async () => {
    const disk = new Disk();
    disk.folders.add("sessions.jsonl");
    const player = await ended(disk);
    player.answers = () => "done";
    await player.after(3);
    await player.after(1);
    expect([player.notice, disk.current?.exp]).toEqual([NOT_WRITTEN, 10]);
    disk.folders.clear();
    await player.after(5);
    expect(disk.exps).toEqual([]);
    await player.after(5);
    await player.after(0.5);
    expect([player.notice, disk.exps, disk.names]).toEqual(["", [10], ["sessions.jsonl"]]);
  });

  test("a crash after the end and before the list leaves an ended session, which the next start writes once", async () => {
    const disk = new Disk();
    for (const [at, lines] of [[10], [10, 20]].entries()) {
      await (await ended(disk, 10 * (at + 1), 100 + 1000 * at)).killed();
      expect(disk.current?.ended).toBeTruthy();
      for (const _ of ["the first start", "the second"]) expect(await next(disk)).toEqual(inTheList(...lines));
    }
  });

  test("a crash between the list and current.json writes no second line", async () => {
    const disk = new Disk(), player = await ended(disk);
    await player.after(3);
    await player.lets(WRITE, READ, ADD);
    await player.killed();
    expect([disk.exps, disk.current?.exp]).toEqual([[10], 10]);
    expect(await next(disk)).toEqual(inTheList(10));
  });

  const HALF = '{"started": "2026-12-24T20:00:00+00:00", "seconds": 60, "exp';
  test("after a line that was written by half the next sessions have their own", async () => {
    const before = `{"exp": 1}\n${HALF}`, disk = new Disk({ "sessions.jsonl": before });
    const player = await starts(disk, 100);
    for (const exp of [10, 20]) {
      await player.plays(exp);
      await player.clicks("End");
      await player.after(3);
    }
    expect([disk.text("sessions.jsonl")!.startsWith(`${before}\n{`), disk.exps]).toEqual([true, [1, 10, 20]]);
  });

  test("the session whose line was written by half is written again", async () => {
    const disk = new Disk();
    await (await ended(disk)).killed();
    disk.lay("sessions.jsonl", HALF);
    expect(await next(disk)).toEqual(inTheList(10));
    expect(disk.text("sessions.jsonl")!.startsWith(`${HALF}\n{`)).toBe(true);
  });

  test("an ended session that cannot be written at the start is not lost", async () => {
    const disk = new Disk();
    await (await ended(disk)).killed();
    disk.folders.add("sessions.jsonl");
    const player = await starts(disk);
    expect([player.notice, player.buttons]).toEqual([NOT_WRITTEN, ["Start session", "Clear"]]);
    disk.folders.clear();
    await player.after(AGAIN);
    await player.after(0.5);
    expect([disk.exps, player.notice, disk.names]).toEqual([[10], "", ["sessions.jsonl"]]);
  });

  test("a second damaged kept session does not replace the first", async () => {
    const disk = new Disk({ "current-damaged.json": "first", "current.json": '{"mesos": "x"}' });
    expect((await starts(disk)).notice).toBe("the kept session could not be read; it is kept as current-damaged-2.json");
    expect([disk.names, disk.text("current-damaged.json"), disk.text("current-damaged-2.json")]).toEqual([["current-damaged-2.json", "current-damaged.json"], "first", '{"mesos": "x"}']);
  });

  describe("on a real folder", () => {
    /** The Tracker with the kit's files of the disk. `looks` says whether this user may do what was just taken from them, as on Windows: then there is nothing to look at. */
    async function there(rights: (folder: string) => void, mayStill: (folder: string) => void, skip: (why: string) => never): Promise<{ folder: string; player: Player }> {
      const folder = mkdtempSync(path.join(tmpdir(), "leafpeek-tracker-"));
      onTestFinished(() => {
        chmodSync(folder, 0o700);
        rmSync(folder, { recursive: true, force: true });
      });
      rights(folder);
      let may = true;
      try {
        mayStill(folder);
      } catch {
        may = false;
      }
      if (may) skip("nothing was looked at: this user may open and move everything here");
      const disk = new Disk();
      Object.assign(disk, { does: onDisk({ fs, path, windows: process.platform === "win32", run: { number: 1, name: "ours", isThere: () => false } }, folder, setTimeout) });
      return { folder, player: await settled(Player.starts(disk, { time: 100 })) };
    }
    /** The disk answers at its own time. */
    const settled = async (player: Promise<Player>): Promise<Player> => player;
    const expOf = (folder: string): number[] => readFileSync(path.join(folder, "sessions.jsonl"), "utf8").trim().split("\n").filter(Boolean).map((line) => (JSON.parse(line) as Saved).exp);

    test("a kept session that cannot be opened is not written over", async ({ skip }) => {
      const at = (folder: string): string => path.join(folder, "current.json");
      const { folder, player } = await there((folder) => { writeFileSync(at(folder), "what it holds"); chmodSync(at(folder), 0); }, (folder) => void readFileSync(at(folder)), skip);
      expect(player.notice).toBe("the kept session could not be opened (LeafPeek could not read the file); it is not written over this run");
      await player.plays(10);
      await player.clicks("End");
      await player.after(3);
      expect(expOf(folder)).toEqual([10]);
      chmodSync(at(folder), 0o600);
      expect(readFileSync(at(folder), "utf8")).toBe("what it holds");
    });

    test("a kept session that cannot be moved aside is not written over", async ({ skip }) => {
      const { folder, player } = await there((folder) => {
        writeFileSync(path.join(folder, "current.json"), '{"mesos": "x"}');
        writeFileSync(path.join(folder, "sessions.jsonl"), "");
        chmodSync(folder, 0o500);
      }, (folder) => writeFileSync(path.join(folder, "new"), ""), skip);
      expect(player.notice).toBe("the kept session could not be read or moved aside (LeafPeek could not move the file); it is not written over this run");
      chmodSync(folder, 0o700);
      await player.plays(10);
      await player.clicks("End");
      await player.after(3);
      expect([readFileSync(path.join(folder, "current.json"), "utf8"), expOf(folder)]).toEqual(['{"mesos": "x"}', [10]]);
    });
  });
});

describe("a click on Start or Clear waits until the ended session is put away", () => {
  test("until then the ended one is shown, and the new one counts from the click", async () => {
    const disk = new Disk(), player = await ended(disk), clicked = player.time;
    await player.clicks("Start session");
    for (const use of PUT_AWAY) {
      await player.after(1);
      expect(player.shown).toMatchObject({ exp: 10, status: "ended" });
      await player.lets(use);
    }
    await player.after(1);
    await player.after(0);
    expect([player.shown, player.waitsFor]).toEqual([expect.objectContaining({ started: dateOf(clicked), seconds: 5, exp: 0, status: "running" }), null]);
    expect([disk.exps, disk.names]).toEqual([[10], ["sessions.jsonl"]]);
  });

  test("with nothing to put away it takes effect at once", async () => {
    const player = await starts(new Disk());
    await player.clicks("Start session");
    expect(player.buttons).toEqual(["Pause", "End", "Not now"]);
    await player.clicks("End");
    await player.after(3);
    await player.clicks("Clear");
    expect(player.buttons).toEqual(["Start session"]);
  });

  test.each([
    [["Start session", "Clear"], null],
    [["Clear", "Start session"], 2],
    [["Start session", "Start session"], 2],
    [["Start session", "Clear", "Start session", "Clear"], null],
  ] as const)("of %j the last one holds", async (clicks, seconds) => {
    const disk = new Disk(), player = await ended(disk);
    for (const button of clicks) {
      await player.after(0.5);
      await player.clicks(button);
      await player.after(0.5);
      await player.gains(7);
    }
    await player.letsAll();
    player.answers = () => "done";
    await player.after(1.5);
    await player.after(0);
    expect([player.shown && { seconds: player.shown.seconds, exp: player.shown.exp }, disk.exps]).toEqual([seconds === null ? null : { seconds, exp: 7 }, [10]]); // what came before the last click is not the new one's
  });

  test("a second click that was made on the old drawing takes nothing away from the session that has begun", async () => {
    for (const button of ["Start session", "Clear"]) {
      const disk = new Disk(), player = await ended(disk);
      await player.clicks("Start session");
      await player.gains(7);
      await player.letsAll();
      const { started } = { started: dateOf(player.time) };
      await player.clicks(button); // nothing was drawn since
      await player.after(1);
      expect(player.shown).toMatchObject({ started, exp: 7, status: "running" });
    }
  });

  test("what comes between the click and its effect belongs to the new session, in its order, and to no session twice", async () => {
    const disk = new Disk(), player = await ended(disk);
    await player.after(1);
    await player.clicks("Start session");
    await player.gains(100, player.time - 0.5); // told late, and from before the click
    await player.after(1);
    await player.gains(1);
    await player.lets(WRITE, READ);
    await player.after(1);
    await player.gains(2);
    await player.lets(ADD, REMOVE);
    await player.gains(4);
    await player.after(0);
    expect([player.shown, disk.exps]).toEqual([expect.objectContaining({ exp: 7, seconds: 2 }), [10]]);
  });

  test("when it is refused the click is forgotten, and what came meanwhile belongs to the old session", async () => {
    const disk = new Disk(), player = await ended(disk), end = player.time;
    await player.after(1);
    await player.clicks("Start session");
    await player.gains(5, end - 0.1); // gained before the click on End
    await player.after(1);
    await player.gains(1000);
    await player.lets(WRITE, READ);
    await player.refuses(ADD);
    await player.after(1);
    await player.after(0);
    expect([player.notice, player.shown]).toEqual([NOT_WRITTEN, expect.objectContaining({ exp: 15, status: "ended" })]);
    player.answers = () => "done";
    await player.after(AGAIN);
    expect([disk.exps, disk.names]).toEqual([[15], ["sessions.jsonl"]]);
    await player.after(1);
    expect([player.notice, player.shown]).toEqual(["", expect.objectContaining({ exp: 15, status: "ended" })]);
  });

  test("Pause and End of the new session while its own file is being written", async () => {
    const disk = new Disk(), player = await ended(disk);
    await player.clicks("Start session");
    await player.letsAll();
    await player.after(AGAIN);
    expect(player.waitsFor).toBe(WRITE);
    await player.gains(1);
    await player.clicks("Pause");
    await player.clicks("End");
    await player.clicks("Start session");
    await player.gains(3);
    await player.after(1);
    await player.letsAll();
    await player.after(0);
    expect([disk.exps, player.shown?.exp, player.shown?.status]).toEqual([[10, 1], 3, "running"]);
  });
});

describe("the file of the session that goes on", () => {
  test("a newer one takes the place of any that waits, and after the end nothing of the old session is written", async () => {
    const disk = new Disk(), player = await starts(disk, 100);
    player.answers = null;
    await player.plays(10);
    for (let times = 0; times < 4; times += 1) await player.after(AGAIN); // four saves are due, and the first is not done yet
    await player.clicks("End");
    expect([player.uses, player.waitsFor]).toEqual([["read current.json", WRITE], WRITE]);
    await player.clicks("Start session");
    await player.lets(...[WRITE, ...PUT_AWAY]);
    expect([player.waitsFor, disk.names, disk.exps]).toEqual([null, ["sessions.jsonl"], [10]]);
  });

  test("the save that waits is the newest", async () => {
    const disk = new Disk(), player = await starts(disk, 100);
    player.answers = null;
    await player.plays(10);
    for (const exp of [1, 2]) {
      await player.gains(exp);
      await player.after(AGAIN);
    }
    await player.lets(WRITE);
    expect(disk.current?.exp).toBe(0); // from the first picture after the click
    await player.lets(WRITE);
    expect([disk.current?.exp, player.waitsFor]).toEqual([13, null]);
  });

  test("a paused session whose save was refused is saved as soon as that works", async () => {
    const disk = new Disk(), player = await starts(disk, 100);
    disk.folders.add("current.json");
    await player.plays(10);
    await player.clicks("Pause");
    await player.after(1);
    expect(player.notice).toBe(NOT_WRITTEN);
    disk.folders.clear();
    await player.after(AGAIN);
    await player.after(1);
    expect([disk.current?.exp, player.notice]).toEqual([10, ""]);
    const uses = player.uses.length;
    for (let times = 0; times < 3; times += 1) await player.after(AGAIN);
    expect(player.uses).toHaveLength(uses); // it is saved, and nothing changes it
  });

  test("and at the goodbye, also when the refusal comes only then", async () => {
    const disk = new Disk(), player = await starts(disk, 100);
    player.answers = null;
    await player.plays(10);
    await player.clicks("Pause");
    const { over } = await player.goodbye();
    await player.refuses(WRITE);
    await player.refuses(WRITE);
    await player.lets(WRITE);
    await over;
    expect(disk.current?.exp).toBe(10);
  });
});

describe("step 1 is refused", () => {
  test("the line is added all the same, and the next start knows the session by its length", async () => {
    const disk = new Disk(), player = await starts(disk, 100);
    await player.plays(10); // and it was saved without an end
    const kept = disk.text("current.json");
    player.answers = null;
    await player.clicks("End");
    await player.refuses(WRITE);
    await player.after(3);
    await player.refuses(WRITE);
    await player.lets(READ, ADD);
    await player.killed();
    expect([disk.current?.ended, disk.exps]).toEqual([undefined, [10]]);
    const again = await starts(disk);
    expect([again.shown, again.notice, disk.names, disk.text("current-in-the-list.json")]).toEqual([null, "", ["current-in-the-list.json", "sessions.jsonl"], kept]);
    disk.lay("current.json", kept!);
    await starts(disk);
    expect(disk.names).toEqual(["current-in-the-list-2.json", "current-in-the-list.json", "sessions.jsonl"]);
  });

  test("both are refused, and then it is tried from the beginning", async () => {
    const disk = new Disk(), player = await ended(disk);
    await player.after(3);
    await player.refuses(WRITE, "no room");
    await player.lets(READ);
    await player.refuses(ADD, "no room");
    await player.after(1);
    expect(player.notice).toBe(NO_ROOM);
    await player.after(AGAIN);
    await player.lets(...PUT_AWAY);
    expect([disk.exps, disk.names]).toEqual([[10], ["sessions.jsonl"]]);
  });
});

describe("step 3 is refused", () => {
  test.each(["Start session", "Clear"])("once: %s takes effect, no second line is added, and the notice is its own", async (button) => {
    const disk = new Disk(), player = await ended(disk);
    await player.clicks(button);
    await player.lets(WRITE, READ, ADD);
    await player.refuses(REMOVE);
    const begins = button === "Start session";
    expect(player.waitsFor).toBe(begins ? WRITE : null); // the new session is written over the copy at once
    await player.after(1);
    expect([player.notice, player.shown?.exp ?? null]).toEqual([COPY, begins ? 0 : null]);
    if (!begins) {
      await player.after(AGAIN);
      expect(player.waitsFor).toBe(REMOVE);
    }
    await player.letsAll();
    await player.after(1);
    expect([player.notice, disk.exps, disk.names]).toEqual(["", [10], begins ? ["current.json", "sessions.jsonl"] : ["sessions.jsonl"]]);
    if (!begins) return;
    expect(disk.current).toMatchObject({ exp: 0 });
    await player.after(AGAIN);
    await player.letsAll();
    await player.clicks("Pause");
    await player.letsAll();
    await player.after(100);
    expect(player.uses.slice(player.uses.lastIndexOf(REMOVE) + 1)).toEqual([WRITE, WRITE, WRITE]); // nothing is removed any more
  });

  test("for good: sessions go on beginning and ending, each is in the list once, and it is tried every 10 seconds and at each click", async () => {
    const disk = new Disk(), player = await starts(disk, 100);
    player.answers = (use) => (use === REMOVE ? "failed" : "done");
    for (const exp of [1, 2, 3]) {
      await player.plays(exp);
      await player.clicks("End");
      await player.after(3);
    }
    await player.after(1);
    expect([disk.exps, player.notice, player.shown?.exp]).toEqual([[1, 2, 3], COPY, 3]);
    const removals = (): number => player.uses.filter((use) => use === REMOVE).length, before = removals();
    await player.after(5);
    expect(removals()).toBe(before);
    await player.after(5);
    expect(removals()).toBe(before + 1);
    await player.clicks("Clear");
    await player.after(1);
    expect([removals(), player.shown, player.notice]).toEqual([before + 2, null, COPY]);
    const { over } = await player.goodbye();
    await over;
    expect(removals()).toBe(before + 3);
    expect(await next(disk)).toEqual(inTheList(1, 2, 3));
  });

  test.each(["while it runs", "at its end"])("a later session that was written over such a copy %s, and not at the other, is removed from there as any other", async (written) => {
    const disk = new Disk({ "current.json": JSON.stringify(session()), "sessions.jsonl": lineOf(session()) });
    let runs = true;
    const player = await Player.starts(disk, { answers: (use) => ((use === "move current.json" && runs) || (use === WRITE && runs !== (written === "while it runs")) ? "failed" : "done") });
    await player.plays(10);
    await player.after(AGAIN);
    if (written === "while it runs") runs = false;
    await player.clicks("End");
    runs = false; // and else only the first of the two writes of its end is refused
    await player.after(3);
    expect([disk.exps, disk.names]).toEqual([[5, 10], ["sessions.jsonl"]]);
  });

  test("once a later session is in current.json, it is no copy any more, and is not removed before its line is there", async () => {
    for (const isWrittenWhileItRuns of [true, false]) {
      const disk = new Disk(), player = await ended(disk);
      await player.clicks("Start session");
      await player.lets(WRITE, READ, ADD);
      await player.refuses(REMOVE);
      await player.gains(20);
      player.answers = (use) => (use === ADD || (use === WRITE && !isWrittenWhileItRuns) ? "failed" : "done");
      await player.settle(isWrittenWhileItRuns ? "done" : "failed");
      await player.after(1);
      await player.clicks("End");
      player.answers = (use) => (use === ADD ? "failed" : "done");
      const uses = player.uses.length;
      for (let times = 0; times < 4; times += 1) await player.after(AGAIN);
      expect([player.uses.slice(uses).includes(REMOVE), disk.current?.exp, disk.exps], `written while it runs: ${isWrittenWhileItRuns}`).toEqual([false, 20, [10]]);
    }
  });

  test("a copy that was taken for the same by its length is moved and never removed, also after a later session", async () => {
    const one = session(), disk = new Disk({ "current.json": JSON.stringify(one), "sessions.jsonl": lineOf(session({ seconds: 61, exp: 6 })) });
    let works = false;
    const player = await Player.starts(disk, { answers: (use) => (works || !/^(write|move) /.test(use) ? "done" : "failed") });
    expect([player.notice, player.shown]).toEqual([COPY, null]);
    await player.plays(10); // it cannot be written over the copy
    await player.clicks("End");
    await player.after(3);
    expect([disk.exps, disk.current?.exp, player.uses.includes(REMOVE)]).toEqual([[6, 10], 5, false]);
    works = true;
    await player.after(AGAIN);
    await player.after(1);
    expect([disk.names, JSON.parse(disk.text("current-in-the-list.json")!), player.notice]).toEqual([["current-in-the-list.json", "sessions.jsonl"], one, ""]);
  });
});

/** Plays the same again and again, and ends the plugin at each use of a file: before it is done, and once it is done and the plugin has not heard of it. Which is also right after the use before. */
async function endedAtEachUse(files: () => Disk, plays: (player: Player) => Promise<void>, looks: (disk: Disk, where: string) => Promise<void>, refuses: (use: string) => boolean = () => false): Promise<number> {
  for (let at = 1; ; at += 1) {
    for (const done of [false, true]) {
      const disk = files();
      let [uses, where] = [0, ""];
      const player = await Player.starts(disk, { answers: (use) => {
        uses += 1;
        const answer = refuses(use) ? "failed" : "done";
        if (uses < at) return answer;
        where = `ended at ${use}, the use number ${at}, ${done ? "done" : "not done"}`;
        return done && answer === "done" ? "ends after" : "ends before";
      } });
      await plays(player);
      await player.killed();
      if (!where) return at - 1;
      await looks(disk, where);
    }
  }
}

describe("LeafPeek ends at each use of a file", () => {
  const PLAYS: Record<string, (player: Player) => Promise<void>> = {
    "End": async (player) => {
      await player.plays(10);
      await player.clicks("End");
      await player.after(3);
      await player.after(AGAIN);
    },
    "End and then Start": async (player) => {
      await player.plays(10);
      await player.clicks("End");
      await player.clicks("Start session");
      await player.after(1);
    },
    "End and then Clear": async (player) => {
      await player.plays(10);
      await player.clicks("End");
      await player.clicks("Clear");
      await player.after(1);
    },
    "End and then the goodbye": async (player) => {
      await player.plays(10);
      await player.clicks("End");
      await player.goodbye();
    },
    "the goodbye while it runs": async (player) => {
      await player.plays(10);
      await player.goodbye();
    },
  };

  /** The first save is at the first picture after the click on Start, so from the second use on something is kept. */
  async function isThereOnce(disk: Disk, where: string): Promise<void> {
    const before = disk.current ?? disk.sessions[0];
    const { lines, shown, files } = await next(disk), found = [...lines, ...(shown === null ? [] : [shown])];
    expect(found, where).toHaveLength(before ? 1 : 0);
    expect(files, where).toEqual(before ? [lines.length > 0 ? "sessions.jsonl" : "current.json"] : []);
    expect(shown !== null, where).toBe(before !== undefined && !before.ended);
  }

  test.each(Object.entries(PLAYS))("%s: the next start has the session once", async (name, plays) => {
    expect(await endedAtEachUse(() => new Disk(), plays, isThereOnce)).toBeGreaterThan(name.startsWith("the goodbye") ? 2 : 5);
  });

  test("the start that writes an ended session, and the one that moves a copy aside", async () => {
    const one = session({ ended: "2026-12-10T11:00:00+00:00" }), plays = async (): Promise<void> => undefined;
    expect(await endedAtEachUse(() => new Disk({ "current.json": JSON.stringify(one), "sessions.jsonl": lineOf({ exp: 1 }) }), plays, async (disk, where) => {
      expect(await next(disk), where).toEqual(inTheList(1, 5));
    })).toBe(6);
    expect(await endedAtEachUse(() => new Disk({ "current.json": JSON.stringify(session()), "sessions.jsonl": lineOf(one) }), plays, async (disk, where) => {
      expect(await next(disk), where).toEqual({ lines: [5], shown: null, files: ["current-in-the-list.json", "sessions.jsonl"] });
    })).toBe(4);
  });

  test("the list that is moved", async () => {
    const full = listOf(999_900);
    const uses = await endedAtEachUse(() => new Disk({ "sessions.jsonl": full }), PLAYS["End and then Start"]!, async (disk, where) => {
      const isIt = (one: Saved | null): boolean => one?.started === dateOf(100), before = [disk.current, ...disk.sessions].some(isIt), player = await starts(disk);
      expect([...disk.sessions, player.shown].filter(isIt), where).toHaveLength(before ? 1 : 0);
      expect([disk.text("sessions-1.jsonl"), disk.text("sessions.jsonl")], where).toContain(full);
    });
    expect(uses).toBe(10); // the kept session, a save, the end, the three steps with the list's names and its move, and the first save of the new one
  });

  test("a try again, after the line was refused", async () => {
    let refused = 0;
    await endedAtEachUse(() => { refused = 0; return new Disk(); }, PLAYS.End!, isThereOnce, (use) => use === ADD && (refused += 1) === 1);
  });

  test("with current.json that can never be written once it is there, each session is there once, or as the spec's table says", async () => {
    let written = 0;
    await endedAtEachUse(() => { written = 0; return new Disk(); }, PLAYS.End!, async (disk, where) => {
      const before = disk.current, { lines, shown } = await next(disk);
      expect([...lines, ...(shown === null ? [] : [shown])], where).toHaveLength(before || lines.length > 0 ? 1 : 0);
    }, (use) => use === WRITE && (written += 1) > 1);
  });
});

describe("the plugin's goodbye in the middle of each step", () => {
  test.each([0, 1, 2, 3, 4])("after %i steps of a click on Start that waits: the old session is put away, and the new one had not begun", async (steps) => {
    const disk = new Disk(), player = await ended(disk);
    await player.clicks("Start session");
    await player.lets(...PUT_AWAY.slice(0, steps));
    await player.gains(7);
    const { over } = await player.goodbye();
    await player.letsAll();
    await over;
    expect([disk.exps, disk.names]).toEqual(steps < 4 ? [[10], ["sessions.jsonl"]] : [[10], ["current.json", "sessions.jsonl"]]);
    if (steps === 4) expect(disk.current).toMatchObject({ exp: 7 }); // there it had
  });

  test("what is refused is tried once more, from the beginning", async () => {
    const disk = new Disk(), player = await ended(disk);
    await player.after(3);
    const { over } = await player.goodbye();
    await player.lets(WRITE, READ);
    await player.refuses(ADD);
    await player.lets(...PUT_AWAY);
    await over;
    expect([disk.exps, disk.names]).toEqual([[10], ["sessions.jsonl"]]);
  });

  test("a session that runs is kept, paused, after a save that is under way", async () => {
    const disk = new Disk(), player = await starts(disk, 100);
    player.answers = null;
    await player.plays(10);
    await player.gains(5);
    const { over } = await player.goodbye();
    await player.lets(WRITE, WRITE);
    await over;
    expect(await next(disk)).toMatchObject({ lines: [], shown: 15 });
  });

  test("while the plugin still starts", async () => {
    const disk = new Disk({ "current.json": JSON.stringify(session({ ended: "2026-12-10T11:00:00+00:00" })) });
    for (const steps of [0, 1, 2, 3]) {
      const copy = new Disk(Object.fromEntries(disk.files)), player = await Player.starts(copy, { answers: null });
      for (let step = 0; step < steps; step += 1) await player.settle("done");
      const { over } = await player.goodbye();
      await player.letsAll();
      await over;
      expect([copy.exps, copy.names], `after ${steps}`).toEqual([[5], ["sessions.jsonl"]]);
    }
  });
});

describe("the spec's table of what is lost or there twice", () => {
  test("ended without a goodbye while a session runs: what came since the last save is lost", async () => {
    const disk = new Disk(), player = await starts(disk, 100);
    await player.plays(10);
    await player.after(AGAIN);
    await player.gains(5);
    await player.after(9);
    await player.killed();
    expect(await next(disk)).toMatchObject({ shown: 10 });
  });

  test("and while saves are refused, all since the last one that worked", async () => {
    const disk = new Disk(), player = await starts(disk, 100);
    await player.plays(10);
    await player.after(AGAIN);
    disk.folders.add("current.json");
    for (let times = 0; times < 5; times += 1) {
      await player.gains(5);
      await player.after(AGAIN);
    }
    await player.killed();
    disk.folders.clear();
    expect(await next(disk)).toMatchObject({ shown: 10 });
  });

  /** Saved at 10 EXP, and 5 came since. The next save waits for the test. */
  async function withMore(disk: Disk): Promise<Player> {
    const player = await starts(disk, 100);
    await player.plays(10);
    await player.after(AGAIN);
    player.answers = null;
    await player.gains(5);
    return player;
  }

  test("after the click on End, before step 1 is done: the session comes back paused, without what came since", async () => {
    const disk = new Disk(), player = await withMore(disk);
    await player.clicks("End");
    await player.clicks("Start session");
    await player.killed();
    expect(await next(disk)).toEqual({ lines: [], shown: 10, files: ["current.json"] });
  });

  test("while step 1 is refused, before step 2 is done: the same", async () => {
    for (const refused of [false, true]) {
      const disk = new Disk(), player = await withMore(disk);
      await player.clicks("End");
      await player.refuses(WRITE);
      await player.after(3);
      await player.refuses(WRITE);
      await player.lets(READ);
      if (refused) await player.refuses(ADD);
      await player.killed();
      expect(await next(disk)).toEqual({ lines: [], shown: 10, files: ["current.json"] });
    }
  });

  test("step 1 is refused, the line is added, and something was told after the last current.json with an end: once, and the older one is set aside", async () => {
    const left = async (told: boolean): Promise<unknown> => {
      const disk = new Disk(), player = await withMore(disk), end = player.time;
      await player.clicks("End");
      await player.lets(WRITE);
      if (told) await player.gains(1, end);
      await player.after(3);
      await player.refuses(WRITE);
      await player.lets(READ, ADD);
      await player.killed();
      return next(disk);
    };
    expect([await left(true), await left(false)]).toEqual([{ lines: [16], shown: null, files: ["current-in-the-list.json", "sessions.jsonl"] }, inTheList(15)]);
  });

  test("the same where time was taken back: shown, although it is in the list", async () => {
    const disk = new Disk({ "current.json": JSON.stringify(session({ seconds: 181 })), "sessions.jsonl": lineOf(session({ seconds: 60, ended: "2026-12-10T10:03:01+00:00" })) });
    expect(await next(disk)).toMatchObject({ lines: [5], shown: 5 });
  });

  test("current.json may not be touched: a session that runs is lost at the end, with a goodbye too, and so is an ended one whose line was refused", async () => {
    for (const end of [false, true]) {
      const disk = new Disk();
      disk.folders.add("current.json").add("sessions.jsonl");
      const player = await starts(disk, 100);
      expect(player.notice).toBe("the kept session could not be opened (LeafPeek could not read the file); it is not written over this run");
      await player.plays(10);
      if (end) await player.clicks("End");
      await player.after(AGAIN);
      await (await player.goodbye()).over;
      expect([disk.names, player.uses.filter((use) => / current\.json$/.test(use))]).toEqual([[], ["read current.json"]]);
    }
  });

  test("there an ended one whose line can be added is saved all the same", async () => {
    const disk = new Disk();
    disk.folders.add("current.json");
    const player = await starts(disk, 100);
    await player.plays(10);
    await player.clicks("End");
    await player.clicks("Start session");
    await player.after(1);
    await player.after(0);
    expect([disk.exps, player.shown?.exp, player.notice]).toEqual([[10], 0, ""]);
  });

  test("two sessions that are the same in every value, and the end between step 1 and step 2 of the second: the second is lost", async () => {
    const disk = new Disk(), player = await starts(disk, 100);
    await player.clicks("Start session");
    await player.clicks("End");
    await player.clicks("Start session");
    await player.after(0);
    player.answers = null;
    await player.clicks("End");
    await player.clicks("Clear");
    await player.lets(WRITE, WRITE);
    await player.killed();
    expect(await next(disk)).toEqual(inTheList(0));
  });

  test("without that end both are in the list", async () => {
    const disk = new Disk(), player = await starts(disk, 100);
    for (let times = 0; times < 2; times += 1) {
      await player.clicks("Start session");
      await player.after(0);
      await player.clicks("End");
    }
    await player.after(3);
    expect(disk.sessions).toEqual([disk.sessions[0], disk.sessions[0]]);
  });

  test("the clock was set back to the second in which an earlier, longer session began: not shown, and kept", async () => {
    const disk = new Disk({ "sessions.jsonl": lineOf(session({ started: dateOf(100), seconds: 3600, exp: 999, ended: dateOf(3700) })) }), player = await starts(disk, 100);
    await player.plays(10);
    await player.gains(5);
    await player.after(AGAIN);
    await player.killed();
    expect(await next(disk)).toEqual({ lines: [999], shown: null, files: ["current-in-the-list.json", "sessions.jsonl"] });
    expect(JSON.parse(disk.text("current-in-the-list.json")!)).toMatchObject({ exp: 15 });
  });

  test("the list was changed by a person, or a full one cannot be read, while current.json still has the ended session: twice", async () => {
    const one = session({ ended: "2026-12-10T11:00:00+00:00" });
    const changed = new Disk({ "current.json": JSON.stringify(one), "sessions.jsonl": lineOf({ ...one, ended: "2026-12-10T11:00:01+00:00" }) });
    expect((await next(changed)).lines).toEqual([5, 5]);
    const unread = new Disk({ "current.json": JSON.stringify(one), "sessions-1.jsonl": lineOf(one), "sessions-2.jsonl": lineOf(session({ exp: 1 })) });
    const player = await Player.starts(unread, { answers: (use) => (use === "read sessions-1.jsonl" ? "failed" : "done") });
    expect([unread.exps, unread.names, player.shown, player.notice]).toEqual([[5, 1, 5], ["sessions-1.jsonl", "sessions-2.jsonl", "sessions.jsonl"], null, ""]);
  });

  test("a new session while the old current.json can neither be removed nor written over: the new one is lost, and the old one is found", async () => {
    const disk = new Disk(), player = await ended(disk);
    await player.clicks("Start session");
    await player.lets(WRITE, READ, ADD);
    player.answers = (use) => (use === REMOVE || use === WRITE ? "failed" : "done");
    await player.refuses(REMOVE);
    await player.gains(7);
    await player.after(AGAIN);
    await player.after(1);
    expect([player.notice, player.uses.filter((use) => use === REMOVE)]).toEqual([NOT_WRITTEN, [REMOVE]]); // none is begun once the new session runs
    await player.killed();
    expect(await next(disk)).toEqual(inTheList(10));
  });

  test("a click on Start waits, and the plugin is ended: what was gained since the click is lost", async () => {
    const disk = new Disk(), player = await ended(disk);
    await player.clicks("Start session");
    await player.gains(7);
    await player.lets(WRITE);
    await player.killed();
    expect(await next(disk)).toEqual(inTheList(10));
  });
});

describe("what the plugin finds at its start", () => {
  const END = "2026-12-10T11:00:00+00:00", one = session({ ended: END, items: [{ name: "Leaf", game_id: 4_000_011, count: 2, tab: "etc", used: 0, by_messages: 2 }] }), other = session({ started: "2026-12-09T10:00:00+00:00", exp: 1, ended: "2026-12-09T11:00:00+00:00" });
  const spaced = (value: object): string => JSON.stringify(value, null, 1).replaceAll(/\n */g, " ");

  test.each([
    ["in the middle of the list", { "sessions.jsonl": lineOf(other, one, other) }, [1, 5, 1]],
    ["before empty lines", { "sessions.jsonl": `${lineOf(one)}\n\r\n\r` }, [5]],
    ["written with blanks and in another order", { "sessions.jsonl": `${spaced(Object.fromEntries(Object.entries(one).reverse()))}\n` }, [5]],
    ["in a list that became full", { "sessions-1.jsonl": lineOf(one), "sessions.jsonl": lineOf(other) }, [5, 1]],
    ["in the older of two, and no other list is there", { "sessions-1.jsonl": lineOf(one), "sessions-2.jsonl": lineOf(other) }, [5, 1]],
  ] as const)("with an end, and its line %s: it is removed, and the lists stay as they are", async (_, lists, exps) => {
    const disk = new Disk({ ...lists, "current.json": spaced(one) }), player = await starts(disk);
    expect([player.shown, player.notice, disk.exps, disk.names]).toEqual([null, "", exps, Object.keys(lists).sort()]);
    for (const [name, text] of Object.entries(lists)) expect(disk.text(name)).toBe(text);
  });

  test("with an end, and its line in a full list: that is not moved", async () => {
    const full = lineOf(one) + listOf(999_990 - lineOf(one).length), disk = new Disk({ "current.json": JSON.stringify(one), "sessions.jsonl": full });
    await starts(disk);
    expect([disk.names, disk.text("sessions.jsonl") === full]).toEqual([["sessions.jsonl"], true]);
  });

  test.each(Object.entries({ started: "2026-12-10T10:00:01+00:00", ended: "2026-12-10T11:00:01+00:00" }))("with an end, and a line with another value of %s is another session", async (name, value) => {
    const disk = new Disk({ "current.json": JSON.stringify(one), "sessions.jsonl": lineOf({ ...one, [name]: value }) });
    await starts(disk);
    expect([disk.sessions.length, disk.sessions[1], disk.names]).toEqual([2, one, ["sessions.jsonl"]]);
  });

  test.each(Object.entries({ seconds: 61, exp: 6, exp_lost: 1, mesos: 1, items: [] }))("with an end, and a line with the same beginning and end and another value of %s is the same session, told later: it stays, and the copy is set aside", async (name, value) => {
    const current = JSON.stringify(one), line = lineOf({ ...one, [name]: value }), disk = new Disk({ "current.json": current, "sessions.jsonl": line }), player = await starts(disk);
    expect([disk.names, disk.text("sessions.jsonl"), disk.text("current-in-the-list.json"), player.shown, player.notice]).toEqual([["current-in-the-list.json", "sessions.jsonl"], line, current, null, ""]);
  });

  test("with an end, and two such lines, of which one is the same in every value, is removed", async () => {
    const disk = new Disk({ "current.json": JSON.stringify(one), "sessions.jsonl": lineOf({ ...one, exp: 6 }) + lineOf(one) });
    await starts(disk);
    expect([disk.exps, disk.names]).toEqual([[6, 5], ["sessions.jsonl"]]);
  });

  test("an item that an old version kept without its tab is found again as it was kept, and as it is written now", async () => {
    const old = session({ ended: END, items: [{ name: "Red Potion", count: 3 }] }), disk = new Disk({ "current.json": JSON.stringify(old) });
    await starts(disk);
    const written = disk.sessions[0]!;
    expect(written).not.toEqual(old);
    for (const line of [old, written]) {
      const again = new Disk({ "current.json": JSON.stringify(old), "sessions.jsonl": lineOf(line) });
      await starts(again);
      expect(again.sessions).toEqual([line]);
    }
  });

  const MOVED = ["current-in-the-list.json", "sessions.jsonl"], SHOWN = ["current.json", "sessions.jsonl"];
  test.each([
    ["longer", {}, { seconds: 61 }, MOVED],
    ["as long", {}, {}, MOVED],
    ["shorter", {}, { seconds: 59 }, SHOWN],
    ["without a length", {}, { seconds: "60" }, SHOWN],
    ["of another beginning", {}, { started: "2026-12-10T10:00:00+01:00", seconds: 100 }, SHOWN],
    ["as long, where both are below 0", { seconds: -5 }, { seconds: -9 }, MOVED],
    ["with a beginning that is no date, the same", { started: "yesterday" }, { started: "yesterday" }, MOVED],
    ["with a beginning that is no date, another", { started: "yesterday" }, { started: "today", seconds: 100 }, SHOWN],
  ] as const)("without an end, and a line that is %s", async (_, kept, line, files) => {
    const current = JSON.stringify(session(kept)), disk = new Disk({ "current.json": current, "sessions.jsonl": lineOf({ ...one, ...line }) }), player = await starts(disk);
    const isShown = files === SHOWN;
    expect([disk.names, disk.text(files[0]), disk.sessions.length, player.shown?.status ?? null, player.notice]).toEqual([files, current, 1, isShown ? "paused" : null, isShown ? KEPT : ""]);
  });

  test("a session that came back although it was in the list, and was played on, is shown", async () => {
    const disk = new Disk({ "current.json": JSON.stringify(session({ seconds: 70, exp: 8 })), "sessions.jsonl": lineOf(one) });
    expect(await next(disk)).toEqual({ lines: [5], shown: 8, files: SHOWN });
  });

  const bytes = (...parts: (string | number[])[]): Uint8Array => new Uint8Array(parts.flatMap((part) => (typeof part === "string" ? [...new TextEncoder().encode(part)] : part)));
  test.each([true, false])("a list with bytes that are no text keeps nothing from working (the session has an end: %s)", async (hasEnd) => {
    const named = { ...one, items: [{ ...(one.items as object[])[0], name: "Łeaf – 叶" }] }, { ended: _, ...going } = named, current = JSON.stringify(hasEnd ? named : going);
    const before = bytes('{"x": "', [0xff], '"}\r', lineOf(named), "\r\n"), inIt = bytes(JSON.stringify(named).replace("叶", ""), [0xe5, 0x8f], "\n");
    const found = new Disk({ "current.json": current, "sessions.jsonl": before });
    const player = await starts(found);
    expect([player.shown, found.files.get("sessions.jsonl"), found.names]).toEqual([null, before, hasEnd ? ["sessions.jsonl"] : MOVED]);
    await player.plays(10);
    await player.clicks("End");
    await player.clicks("Start session");
    await player.after(1);
    await player.after(0);
    expect([player.shown?.exp, found.exps.at(-1)]).toEqual([0, 10]);
    const broken = new Disk({ "current.json": current, "sessions.jsonl": inIt });
    expect((await starts(broken)).shown === null).toBe(hasEnd); // the line is none, so it is added, or the session is shown
    expect(broken.sessions.at(-1)).toEqual(hasEnd ? named : undefined);
  });

  test("a full list that cannot be read is passed over, for a session without an end too", async () => {
    const disk = new Disk({ "current.json": JSON.stringify(session()), "sessions-1.jsonl": "", "sessions-2.jsonl": lineOf(one) });
    const player = await Player.starts(disk, { answers: (use) => (use === "read sessions-1.jsonl" ? "failed" : "done") });
    expect([player.shown, disk.names.includes("current-in-the-list.json")]).toEqual([null, true]);
  });

  test("a folder in the place of sessions.jsonl: Start waits for it to go, and then looks whether the session is there already", async () => {
    const disk = new Disk({ "current.json": JSON.stringify(one) });
    disk.folders.add("sessions.jsonl");
    const player = await starts(disk);
    await player.clicks("Start session");
    await player.after(1);
    expect([player.shown, player.notice, disk.current]).toEqual([expect.objectContaining({ status: "ended", exp: 5 }), NOT_WRITTEN, one]);
    disk.folders.clear();
    disk.lay("sessions.jsonl", lineOf(one));
    await player.clicks("Start session");
    await player.after(1);
    await player.after(0);
    expect([player.shown?.status, player.notice, disk.exps]).toEqual(["running", "", [5]]);
  });

  test("the list cannot be read while a session without an end is there: it is shown", async () => {
    const disk = new Disk({ "current.json": JSON.stringify(session()) });
    disk.folders.add("sessions.jsonl");
    expect((await starts(disk)).shown).toMatchObject({ status: "paused", exp: 5 });
  });
});

/** A list of so many bytes, whose lines are sessions. */
function listOf(size: number): string {
  const line = lineOf(session({ started: "2026-01-01T00:00:00+00:00", exp: 0 })), times = Math.floor(size / line.length) - 1, rest = size - times * line.length;
  return line.repeat(times) + `${JSON.stringify({ filled: "" }).replace('""', `"${"x".repeat(rest - 14)}"`)}\n`;
}

describe("the list of sessions at 1 MB", () => {
  const LINE = lineOf(session({ started: dateOf(100), seconds: 20, exp: 10, ended: dateOf(120.5) })).length;

  test.each([999_900, 1_300_000])("%i bytes: the old list is moved to the last byte, a new one has the session, and the next session starts", async (size) => {
    const full = listOf(size), disk = new Disk({ "sessions.jsonl": full }), player = await starts(disk, 100);
    expect(full.length).toBe(size);
    await player.plays(10);
    await player.clicks("End");
    await player.clicks("Start session");
    await player.after(1);
    await player.after(0);
    expect([disk.text("sessions-1.jsonl") === full, disk.text("sessions.jsonl")!.length, player.shown?.status, player.notice]).toEqual([true, LINE, "running", ""]);
    expect(disk.exps.at(-1)).toBe(10);
  });

  test.each([[0, ["sessions.jsonl"]], [1, ["sessions-1.jsonl", "sessions.jsonl"]]] as const)("with %i byte more than 1,000,000 together", async (more, files) => {
    const disk = new Disk({ "sessions.jsonl": listOf(1_000_000 - LINE + more) }), player = await starts(disk, 100);
    await player.plays(10);
    await player.clicks("End");
    await player.after(3);
    expect([disk.names, disk.exps.at(-1)]).toEqual([files, 10]);
  });

  test("the bytes count, and not the letters", async () => {
    const line = (name: string): string => JSON.stringify(session({ ended: "x", items: [{ name, game_id: null, count: 1, tab: "etc", used: 0, by_messages: 1 }] }));
    const disk = new Disk({ "current.json": line("叶Ł👍"), "sessions.jsonl": listOf(1_000_000 - line("").length - 9) }); // the name has 9 bytes, and the line's end one
    await starts(disk);
    expect([disk.names, disk.text("sessions.jsonl")]).toEqual([["sessions-1.jsonl", "sessions.jsonl"], `${line("叶Ł👍")}\n`]);
  });

  test("a full list whose last line was cut off is moved as it is, and the new one begins with its session", async () => {
    const full = listOf(999_900).slice(0, -1), disk = new Disk({ "sessions.jsonl": full }), player = await starts(disk, 100);
    await player.plays(10);
    await player.clicks("End");
    await player.after(3);
    expect([disk.text("sessions-1.jsonl") === full, disk.text("sessions.jsonl")![0]]).toEqual([true, "{"]);
  });

  test.each([
    [["sessions-1.jsonl"], "sessions-2.jsonl"],
    [["sessions-2.jsonl"], "sessions-3.jsonl"], // where a person has removed the first
    [["sessions-9.jsonl", "sessions-10.jsonl", "sessions-x.jsonl", "old-sessions-77.jsonl"], "sessions-11.jsonl"],
  ])("beside %j it becomes %s", async (there, name) => {
    const full = listOf(999_900), disk = new Disk({ "sessions.jsonl": full, ...Object.fromEntries(there.map((one) => [one, "{}\n"])) }), player = await starts(disk, 100);
    await player.plays(10);
    await player.clicks("End");
    await player.after(3);
    expect([disk.text(name) === full, disk.names]).toEqual([true, [...there, name, "sessions.jsonl"].sort()]);
  });

  test("with all 5 MB used nothing goes, the session stays with its words, and it is saved once there is room", async () => {
    const disk = new Disk({ "sessions.jsonl": listOf(999_990) });
    for (const number of [1, 2, 3, 4]) disk.lay(`sessions-${number}.jsonl`, listOf(1_000_000));
    const player = await starts(disk, 100);
    await player.plays(10);
    await player.clicks("End");
    for (let times = 0; times < 3; times += 1) {
      await player.clicks("Start session");
      await player.after(1);
    }
    expect([player.notice, player.shown?.exp, player.shown?.status, disk.exps.includes(10)]).toEqual([NO_ROOM, 10, "ended", false]);
    expect(disk.names).toEqual([1, 2, 3, 4, 5].map((number) => `sessions-${number}.jsonl`)); // moved once, and not again and again
    disk.files.delete("sessions-1.jsonl");
    await player.clicks("Start session");
    await player.after(1);
    await player.after(0);
    expect([player.notice, player.shown?.status, disk.exps.at(-1)]).toEqual(["", "running", 10]);
  });

  test("a move that is refused is as a line that is refused", async () => {
    const full = listOf(999_900), disk = new Disk({ "sessions.jsonl": full }), player = await starts(disk, 100);
    disk.folders.add("sessions-1.jsonl");
    await player.plays(10);
    await player.clicks("End");
    await player.clicks("Start session");
    await player.after(1);
    expect([player.notice, player.shown?.exp, disk.text("sessions.jsonl") === full]).toEqual([NOT_WRITTEN, 10, true]);
  });
});

test("the folder that LeafPeek 0.4.0 wrote: the session goes on, and after its end the old line is unchanged", async () => {
  const from = (name: string): string => readFileSync(new URL(`../../tests/from_0_4_0/folder/plugin-data/progression_tracker/${name}`, import.meta.url), "utf8");
  const [current, list] = [from("current.json"), from("sessions.jsonl")], disk = new Disk({ "current.json": current, "sessions.jsonl": list }), player = await starts(disk, 100);
  const kept = JSON.parse(current) as Saved;
  expect([player.notice, player.buttons, player.shown]).toEqual([KEPT, ["Resume", "End"], { ...kept, status: "paused" }]);
  await player.clicks("Resume");
  await player.after(20);
  await player.gains(5);
  await player.clicks("End");
  await player.after(3);
  const text = disk.text("sessions.jsonl")!;
  expect([text.startsWith(list), disk.sessions.length, disk.names]).toEqual([true, 2, ["sessions.jsonl"]]);
  expect(disk.sessions[1]).toEqual({ ...kept, seconds: kept.seconds + 20, exp: kept.exp + 5, ended: dateOf(120) });
});

describe("the notices", () => {
  const cards = (JSON.parse(readFileSync(new URL("../../tests/data/overview-cards.json", import.meta.url), "utf8")) as { progression_tracker: Record<string, { pieces?: { text?: string }[]; tone?: string }[]> }).progression_tracker;
  const shownThere = Object.values(cards).map((card) => card.at(-1)!).filter(({ tone }) => tone === "bad").map(({ pieces }) => pieces![0]!.text!);

  /** tests/browser/overview.test.mjs looks in a real browser that no card becomes higher in any state of that file, in four widths. */
  test("each is one line, stands on the panel and on the card alike, and is among the cards whose look is measured", async () => {
    const found = new Set<string>();
    const looks = async (disk: Disk, answers: Player["answers"] = () => "done"): Promise<void> => {
      const player = await Player.starts(disk, { answers });
      if (player.buttons[0] === "Start session") {
        if (player.notice) tells(player);
        await player.plays(10);
        await player.clicks("End");
        await player.after(3);
        await player.after(1);
      }
      tells(player);
    };
    const tells = (player: Player): void => {
      const card = (player.drawing!.overview as { pieces?: { text?: string }[]; tone?: string; wrap?: boolean }[]).at(-1)!;
      expect(player.notice).toMatch(/^[^\n]+$/);
      expect(card).toMatchObject({ tone: "bad", wrap: true, pieces: [{ text: player.notice }] });
      found.add(player.notice);
    };
    await looks(new Disk({ "current.json": JSON.stringify(session()) }));
    await looks(new Disk(), (use) => (use === REMOVE ? "failed" : "done"));
    for (const why of ["no room", "failed", "too many", "at the end"] as const) await looks(new Disk(), (use) => (use === ADD ? why : "done"));
    for (const use of ["read current.json", "move current.json"]) await looks(new Disk({ "current.json": "{}" }), (one) => (one === use || one === ADD ? "failed" : "done"));
    await looks(new Disk({ "current.json": "{}" }), (use) => (use === ADD ? "failed" : "done"));
    expect([...found].sort()).toEqual([
      NOT_WRITTEN, NO_ROOM, KEPT,
      "the kept session could not be opened (LeafPeek could not read the file); it is not written over this run",
      "the kept session could not be read or moved aside (LeafPeek could not move the file); it is not written over this run",
      "the kept session could not be read; it is kept as current-damaged.json",
      COPY,
    ].sort());
    expect(shownThere).toEqual(expect.arrayContaining([...found]));
  });

  test("a reason that the plugin does not know is one of the others, also an error without one", async () => {
    const said: string[] = [], refuses = (error: unknown) => new Proxy({}, { get: () => () => Promise.reject(error) }) as ConstructorParameters<typeof Saving>[0];
    for (const error of [Object.assign(new Error(""), { reason: "of a newer LeafPeek" }), new Error("x"), null, "no room"]) {
      const saving = new Saving(refuses(error), (notice) => said.push(notice));
      saving.keep(session() as never);
      await saving.done();
    }
    expect(said).toEqual([NOT_WRITTEN, NOT_WRITTEN, NOT_WRITTEN, NOT_WRITTEN]);
  });
});
