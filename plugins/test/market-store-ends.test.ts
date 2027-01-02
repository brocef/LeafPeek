// One evening of the Market Analyzer, in which something goes wrong once: at every call of the database, and before and after every hand-over to LeafPeek. Where the program goes on, the store has in the end what it has without that. Where
// it ends, the file has one of the states between two things that were written, and no sale is there twice after the next start.
import { expect, test } from "vitest";
import { type Fault, Folder, Game, ME, OTHER, type Shown, shop } from "./market-reader.js";

const STARS = { id: 2_070_000, category: "Use", price: 9000 };
const own = (opal: number, sold: boolean, button: Shown["own"]): Shown => shop(ME, [["Opal", opal], ["Subi Throwing-Stars", 700, { ...STARS, sold }]], { own: button });
const other = (opal: number): Shown => shop(OTHER, [["Opal", opal], ["Garnet", 3, { price: 50 }]]), unnamed = shop(null, [["Opal", 3]], { title: "Ores" }), third = shop("Seller C", [["Garnet", 2], ["Topaz", 4]]);

/** The own shop is stocked, opened and sold from; another one is seen, a look at a third, the other one once more with fewer in it, and the own one again. A last one is still open when the plugin ends. Each picture with the seconds after it. */
const EVENING: readonly (readonly [Shown | null, number])[] = [
  [own(9, false, "stocking"), 1], [own(9, false, "stocking"), 1], [own(9, false, "open"), 1], [own(9, false, "open"), 1], [own(7, true, "open"), 1], [own(7, true, "open"), 1], [own(7, true, "open"), 11], [own(7, true, "open"), 1],
  [other(10), 1], [other(10), 1], [null, 3], [null, 11],
  [unnamed, 1], [unnamed, 1], [unnamed, 1], [unnamed, 1], [null, 50],
  [other(6), 1], [other(6), 11], [other(6), 1],
  [own(5, true, "open"), 1], [own(5, true, "open"), 1], [null, 3], [null, 11], [null, 11],
  [third, 1], [third, 1], [third, 1],
];
/** What sold in it, in all: as often as it is played, and whatever goes wrong. */
const SOLD = [["Opal", 2], ["Subi Throwing-Stars", 1], ["Opal", 4], ["Opal", 2]];

interface Played { readonly folder: Folder; readonly game: Game; /** The pictures that were shown. */ readonly shown: number; /** How many calls there were when it ended as it should; 0 if it did not. */ readonly atGoodbye: number }

/** Plays it from one picture on, until its end or until the program is gone. */
async function play(folder: Folder, { from = 0, now, fault = null }: { from?: number; now?: number; fault?: Fault | null } = {}): Promise<Played> {
  const game = await Game.start(folder, now, fault);
  let shown = from;
  for (const [picture, seconds] of EVENING.slice(from)) {
    if (game.isGone) break;
    await game.show(picture, seconds);
    shown += 1;
  }
  const atGoodbye = game.isGone ? 0 : game.calls;
  if (atGoodbye > 0) await game.goodbye();
  return { folder, game, shown, atGoodbye };
}

const whole = await play(new Folder()), asItIs = await whole.folder.tables(), calls = Array.from({ length: whole.game.calls }, (_, at) => at + 1), { afterwards } = whole.game, handed = whole.folder.handed;

test("the evening without anything wrong", async () => {
  expect([await whole.folder.sold(), await whole.folder.visits(), asItIs.unnamed!.length, whole.game.log]).toEqual([SOLD, [[ME, 1], [ME, 1], [OTHER, 1], [OTHER, 1], [ME, 1], ["Seller C", 1]], 1, []]);
  expect([calls.length > 300, handed > 8]).toEqual([true, true]);
});

const same = async ({ folder, game }: Played, what: string): Promise<void> => {
  expect([what, await folder.tables(), game.records.unsaved, game.records.lost]).toEqual([what, asItIs, 0, 0]);
};

test.each([false, true])("the database is over at any call, after that call was done: %s", async (isDone) => {
  for (const at of calls) await same(await play(new Folder(), { fault: { at, what: "over", isDone } }), `call ${at}`);
}, 240_000);

test("no room at any call", async () => {
  for (const at of calls.filter((one) => !afterwards.has(one))) {
    const one = await play(new Folder(), { fault: { at, what: "full" } });
    if (at <= whole.atGoodbye) await same(one, `call ${at}`);
    else {
      // There is no later try. What was written of the shop that is still open stays, and the player is told
      const { folder, game } = one;
      await (await Game.start(folder, game.now + 60)).goodbye();
      await isSound(folder, `call ${at}`);
      const isAll = JSON.stringify(await folder.tables()) === JSON.stringify(asItIs);
      expect([at, (await folder.visits()).length, game.log.length > 0 || isAll]).toEqual([at, 6, true]);
    }
  }
}, 240_000);

test.each([false, true])("somebody else writes the file at any hand-over, after LeafPeek took it: %s", async (after) => {
  for (let at = 1; at <= handed; at += 1) {
    const folder = new Folder();
    let many = 0;
    folder.onHandOver = (isTaken) => { if (isTaken === after && (many += 1) === at) folder.touch(); };
    await same(await play(folder), `hand-over ${at}`);
  }
}, 120_000);

/** What holds after every end, whatever was lost by it: each visit whole with its items, and nothing twice. Of the own shop only what two pictures show counts, so a visit of one picture has no row and knows no place. */
async function isSound(folder: Folder, what: string): Promise<void> {
  const none = (question: string): Promise<unknown[][]> => folder.asked(`select count(*) from ${question}`);
  for (const table of ["offer", "sale", "looked", "slot", "place", "counted"]) expect([what, table, await none(`${table} where visit not in (select id from visit)`)]).toEqual([what, table, [[0]]]);
  for (const table of ["offer", "sale", "unnamed_offer"]) expect([what, table, await none(`${table} where item not in (select id from item)`)]).toEqual([what, table, [[0]]]);
  expect([what, await none("visit v left join place p on p.visit = v.id where p.visit is null or v.finished = 0 or (p.shown <> '[]' and not exists (select 1 from offer where visit = v.id))")]).toEqual([what, [[0]]]);
  const sold = new Map<unknown, number>(), most = new Map([["Opal", 8], ["Subi Throwing-Stars", 1]]);
  for (const [name, pieces] of await folder.sold()) sold.set(name, (sold.get(name) ?? 0) + Number(pieces));
  for (const [name, pieces] of sold) expect([what, name, pieces <= most.get(name as string)!]).toEqual([what, name, true]);
}

/** The states that the file has between two hand-overs of the evening. */
async function states(): Promise<Set<string>> {
  const folder = new Folder(), found = new Set<string>(["nothing"]), files: Uint8Array[] = [];
  folder.onHandOver = (isTaken) => { if (isTaken) files.push(...folder.files.values()); };
  await play(folder);
  for (const file of files) found.add(JSON.stringify(await Object.assign(new Folder(), { files: new Map([["market.sqlite3", file]]) }).tables()));
  return found;
}

/** The program is gone, and is started again a minute later. The evening goes on with its next picture. */
async function goesOn({ folder, game, shown }: Played, between: ReadonlySet<string>, what: string): Promise<void> {
  const state = folder.files.size === 0 ? "nothing" : JSON.stringify(await folder.tables());
  expect([what, between.has(state)]).toEqual([what, true]);
  await play(folder, { from: shown, now: game.now + 60 });
  await isSound(folder, what);
}

test("the program ends at any call", async () => {
  const between = await states();
  for (const at of calls) await goesOn(await play(new Folder(), { fault: { at, what: "end" } }), between, `call ${at}`);
}, 240_000);

test.each([false, true])("the program ends at any hand-over, after LeafPeek took it: %s", async (after) => {
  const between = await states();
  for (let at = 1; at <= handed; at += 1) {
    const folder = new Folder();
    let many = 0, game: Game | undefined;
    folder.onHandOver = (isTaken) => { if (isTaken === after && (many += 1) === at) game!.isGone = true; };
    game = await Game.start(folder);
    let shown = 0;
    for (const [picture, seconds] of EVENING) { if (game.isGone) break; await game.show(picture, seconds); shown += 1; }
    if (!game.isGone) await game.goodbye();
    await goesOn({ folder, game, shown, atGoodbye: 0 }, between, `hand-over ${at}`);
  }
}, 120_000);
