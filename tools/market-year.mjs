// Shows that no price of the Market Analyzer changes when its old shop visits are summed up (plugins/market_analyzer/store/days.ts), on a made-up year of shops and on a second store with what that year lacks:
//
//     node tools/market-year.mjs <folder> [--keep 40] [--only second:240,year:60] [--fault "<SQL>"] [--at-once 5]
//     node tools/market-year.mjs <folder> --sizes [--years 5]
//
// For each store and each of six days: the store is cut as it was at that moment, its rows go into the new tables (plugins/test/market-new-form.ts), and every day that is older than `--keep` whole days is summed up. Then the code in Rust is
// asked for everything that a player is told at that moment, of the old store and of the new one (`leafpeek-dev market-same`). Some answers may be other ones, as the spec's exceptions say: those are counted apart. It ends with 1 when any
// other answer differs, and says which.
//
// The stores are written into the folder, which has to be there, some 250 MB, and are taken again the next time. `--fault` changes the new store before it is asked, to see that the comparison notices. `--sizes` plays the year day by day, as
// a player lives it, and says how large the file gets and how long a day's work takes.
//
// It needs cargo, `npm run build:kit` and `npm run build:store`. The tests have it with a small store (tests/node/market-records.test.mjs).
import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { once } from "node:events";
import { existsSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { fileURLToPath } from "node:url";
import { isDeepStrictEqual, parseArgs } from "node:util";
import { runnerImport } from "vite";

const ITSELF = fileURLToPath(import.meta.url), TREE = join(import.meta.dirname, ".."), RUST = join(TREE, "rust"); // only there cargo sees which compiler counts
const own = join(homedir(), ".cargo", "bin", process.platform === "win32" ? "cargo.exe" : "cargo"), CARGO = existsSync(own) ? own : "cargo";
const ENV = { ...process.env, CARGO_NET_OFFLINE: "true" };

const DAY = 86_400;
/** When the last of its days ends (rust/market/src/proof/year.rs). */
const END = 1_798_700_000;
/** Bytes that the new store may have here. */
const ROOM = 200_000_000;

/** What is compared: how many days the stores have, and at which moment of which days they are asked. Never at midnight: there a whole day and a part of one are the same. */
export const YEAR = { days: 365, asked: [60, 120, 180, 240, 300, 364], into: 26_286.337766 }; // 14:11 UTC
export const SMALL = { days: 90, asked: [60, 89], into: 18_400 }; // noon in UTC
export const STORES = ["year", "second"];

/** Whether cargo is here, which builds the Rust side. */
export const hasCargo = () => spawnSync(CARGO, ["--version"], { cwd: RUST, stdio: "ignore" }).status === 0;

async function rust(...words) {
  const child = spawn(CARGO, ["dev", ...words], { cwd: RUST, env: ENV, stdio: ["ignore", "pipe", "pipe"] }), said = { stdout: "", stderr: "" };
  for (const name of ["stdout", "stderr"]) child[name].setEncoding("utf8").on("data", (text) => { said[name] += text; });
  const [code] = await once(child, "close");
  if (code !== 0) throw new Error(`leafpeek-dev ${words[0]}: ${said.stderr}`);
  return said.stdout;
}

/** Writes both stores and the names of their items into this folder. Gives their checksums. */
export const makeStores = async (folder, { isSmall = false } = {}) => Object.fromEntries((await rust("market-year", resolve(folder), ...(isSmall ? ["--small"] : []))).trim().split("\n").map((line) => line.split(" ")));

/** The parts that are written in TypeScript, as the tests of the plugins have them. */
async function loaded() {
  const load = async (path) => (await runnerImport(join(TREE, "plugins", path), { configFile: false, root: TREE, logLevel: "error" })).module;
  const [form, days, tables, database, handed] = await Promise.all(["test/market-new-form.ts", "market_analyzer/store/days.ts", "market_analyzer/store/tables.ts", "test/market-database.ts", "test/market-leafpeek.ts"].map(load));
  return { ...form, ...days, ...tables, ...database, items: handed.LEAFPEEK.items };
}
let its;
const parts = () => (its ??= loaded());

/**
 * Writes the store as it was at that moment: visits and shops without a seller that were written later are left out, with all that belongs to them. Their numbers say which these are, since a clock that was behind dates some too early.
 */
function cut(from, into, until) {
  const db = new DatabaseSync(into, { enableForeignKeyConstraints: false });
  try {
    db.exec("pragma journal_mode = off; pragma synchronous = off");
    db.prepare("attach ? as o").run(from);
    const made = (kind) => db.prepare("select sql from o.sqlite_master where type = ? and sql is not null and name not like 'sqlite_%'").all(kind).map(({ sql }) => sql);
    for (const sql of made("table")) db.exec(sql);
    for (const table of ["visits", "unnamed"]) db.prepare(`insert into ${table} select * from o.${table} where id < ifnull((select min(id) from o.${table} where seen > ?), 1e18)`).run(until);
    for (const table of ["listings", "sales", "checks", "slots", "counted", "places"]) db.exec(`insert into ${table} select * from o.${table} where visit in (select id from visits) order by rowid`);
    db.exec("insert into unnamed_rows select * from o.unnamed_rows where unnamed in (select id from unnamed) order by rowid; insert into stocked select * from o.stocked");
    for (const sql of made("index")) db.exec(sql);
  } finally {
    db.close();
  }
}

/** How many visits, offers, rows and sales each store has, in the new one those that were summed up with them. */
function counted(old, db) {
  const one = (sql) => Number(Object.values(old.prepare(sql).get())[0]), now = (what, sql) => Number(Object.values(db.ask(`select many + (${sql}) as many from total where what = '${what}'`)[0])[0]);
  return {
    visits: [one("select count(*) from visits"), now("visits", "select count(*) from visit")],
    offers: [one("select count(*) from listings"), now("offers", "select count(*) from offer")],
    rows: [one("select sum(rows) from listings"), now("rows", "select coalesce(sum(rows), 0) from offer")],
    sales: [one("select count(*) from sales"), now("sales", "select count(*) from sale")],
  };
}

/** Compares one store at one moment. `waits`: whether a day of a clock that was behind waits, which the tests switch off. `kinds`: for each kind of question how many answers there are and how many differ. */
export async function compareAt(folder, store, day, { days, into, keep = 40, fault, waits = true }) {
  const { comeOver, dayOf, daysBefore, items, makeTables, opened, sumUp } = await parts();
  const now = END - (days - day) * DAY + into, temporary = mkdtempSync(join(resolve(folder), `${store}-${day}-`)), [oldFile, newFile] = [join(temporary, "old.sqlite3"), join(temporary, "new.sqlite3")];
  try {
    cut(join(folder, `${store}.sqlite3`), oldFile, now);
    const old = new DatabaseSync(oldFile, { readOnly: true }), { db, bytes } = await opened({ room: ROOM });
    makeTables(db);
    // Counted from this moment alone, and not from the third-newest date with visits as `due` does it: so as few days as possible stay whole
    const first = dayOf(now) - keep;
    comeOver(old, db, { items, placesSince: first * DAY, now });
    const summed = daysBefore(db, first, waits ? now : 0); // up to 1970 no visit was written, so no day waits for one
    for (const one of summed) sumUp(db, one, now);
    for (const sql of fault?.split(";").filter((one) => one.trim()) ?? []) db.change(sql);
    const counts = counted(old, db);
    old.close();
    writeFileSync(newFile, await bytes());
    const kinds = JSON.parse(await rust("market-same", oldFile, newFile, resolve(folder, "names.txt"), String(now), String(first * DAY)));
    return { store, day, summed: summed.length, counts, kinds };
  } finally {
    rmSync(temporary, { recursive: true, force: true, maxRetries: 10 });
  }
}

const differs = ({ price, words, gone, new: added }) => price + words + gone + added;
/** How many answers are other ones as this exception of the spec says. */
const excepted = ({ excepted: its }, number) => its[number]?.[0] ?? 0;
/** The exceptions that show in these stores. The first one, "Newest listings" going no further back than visits are whole, does not: nobody asks for more here. */
const EXCEPTIONS = { 2: "a shop's next visit, more than 40 days after the last one", older: "the same, held against an older visit that a waiting day has kept", 3: "equipment that stood sold for more than 40 days", clock: "sold equipment, or a shop seen again, after an evening with a wrong clock" };

/**
 * Of each exception how many answers differ by it, and a checksum over what they say in both stores. An answer that may be another one may still not be any other.
 *
 * @param all comparisons, in any order
 */
export function excusedOf(all) {
  const found = {};
  for (const { store, day, kinds } of [...all].sort((one, other) => one.store.localeCompare(other.store) || one.day - other.day)) {
    for (const [name, { excepted: its }] of Object.entries(kinds).sort(([one], [other]) => (one < other ? -1 : 1))) for (const [number, [many, sum]] of Object.entries(its)) {
      found[number] ??= { many: 0, sums: [] };
      found[number].many += many;
      found[number].sums.push(`${store} ${day} ${name} ${many} ${sum}`);
    }
  }
  return Object.fromEntries(Object.entries(found).map(([number, { many, sums }]) => [number, [many, createHash("sha256").update(sums.join("\n")).digest("hex").slice(0, 16)]]));
}
/** What these are in the whole comparison, in both stores. They change with the stores, and with each rule that an exception is about. */
const EXCUSED = { 2: [23176, "395cd05e9b8cea36"], older: [397, "e462d2921603be95"], 3: [24, "05ce57cb3c13c305"], clock: [38, "4bc7ec9c1396d43e"] };

/** What is wrong in this comparison, in words: each difference that no exception explains. */
export function faultsOf({ store, day, summed, counts, kinds }) {
  return [
    ...(summed > 0 ? [] : [`${store}, day ${day}: no day was summed up, so nothing was compared`]),
    ...Object.entries(counts).filter(([, [before, now]]) => before !== now).map(([what, [before, now]]) => `${store}, day ${day}: ${before} ${what} before, ${now} now`),
    ...Object.entries(kinds).filter(([, one]) => differs(one) > 0).map(([name, one]) => `${store}, day ${day}: ${name}: ${differs(one)} of ${one.compared} differ\n  ${one.shown.join("\n  ")}`),
  ];
}

/** All comparisons of a store together, as a table. */
function table(all) {
  const kinds = [...new Set(all.flatMap(({ kinds: its }) => Object.keys(its)))].sort(), sum = (name, of) => STORES.map((store) => all.filter((one) => one.store === store).reduce((many, one) => many + (one.kinds[name] ? of(one.kinds[name]) : 0), 0));
  const line = (name, compared, other) => `| ${[name, ...compared.flatMap((many, at) => [many.toLocaleString("en-US"), other[at].toLocaleString("en-US")])].join(" | ")} |`;
  const except = Object.entries(EXCEPTIONS).map(([at, what]) => `| Exception ${{ clock: 9, older: 2 }[at] ?? at}: ${what} | ${STORES.flatMap((_, which) => ["", kinds.reduce((many, name) => many + sum(name, (one) => excepted(one, at))[which], 0).toLocaleString("en-US")]).join(" | ")} |`);
  const isPrice = (name) => /^[124] /.test(name), prices = kinds.filter(isPrice), total = (of) => prices.map((name) => sum(name, of)).reduce((one, other) => one.map((many, at) => many + other[at]), [0, 0]);
  return ["| | Year: compared | differ | Second store: compared | differ |", "|---|---|---|---|---|", ...kinds.map((name) => line(name, sum(name, (one) => one.compared), sum(name, differs))), line("**All prices** (1, 2 and 4)", total((one) => one.compared), total(differs)), ...except].join("\n");
}

/** Plays years day by day: each day's visits come, and whatever is due is summed up. Later years are the first one again with other numbers and dates. */
async function sizes(folder, years) {
  const { comeOver, due, items, makeTables, opened, sumUp } = await parts(), { db, bytes } = await opened({ room: ROOM }), first = Math.floor((END - YEAR.days * DAY) / DAY), took = [];
  makeTables(db);
  for (let year = 0; year < years; year += 1) {
    const file = join(folder, `shifted-${year}.sqlite3`), from = new DatabaseSync(join(folder, "year.sqlite3"), { readOnly: true });
    const many = from.prepare("select max(id) as many from visits").get().many, [ids, time] = [year * many, year * YEAR.days * DAY];
    rmSync(file, { force: true });
    from.prepare("vacuum into ?").run(file);
    from.close();
    const old = new DatabaseSync(file, { enableForeignKeyConstraints: false });
    try {
      old.exec(`pragma journal_mode = off; pragma synchronous = off; begin;
        update visits set id = -id - ${ids}, started = started + ${time}, seen = seen + ${time}; update visits set id = -id;
        update listings set visit = visit + ${ids}; update sales set visit = visit + ${ids}, time = time + ${time}; update checks set visit = visit + ${ids}, read = read + ${time};
        update slots set visit = -visit - ${ids}, seen = seen + ${time}, read = read + ${time}; update slots set visit = -visit; update places set visit = -visit - ${ids}; update places set visit = -visit;
        update counted set visit = -visit - ${ids}, opened = opened + ${time}; update counted set visit = -visit;
        update unnamed set id = -id - ${ids}, started = started + ${time}, seen = seen + ${time}; update unnamed set id = -id; update unnamed_rows set unnamed = unnamed + ${ids}; commit`);
      for (let day = 0; day <= YEAR.days; day += 1) {
        const at = first + year * YEAR.days + day;
        comeOver(old, db, { items, seen: [at * DAY, (at + 1) * DAY] });
        const now = (at + 1) * DAY - 1;
        for (const one of due(db, now, 40)) {
          const began = performance.now();
          sumUp(db, one, now);
          took.push(performance.now() - began);
        }
      }
    } finally {
      old.close();
      rmSync(file, { force: true });
    }
    const { length } = await bytes(), [{ many: visits }] = db.ask("select many from total where what = 'visits'");
    console.log(`after ${year + 1} year${year ? "s" : ""}: ${(length / 1e6).toFixed(1)} MB, of which ${(db.ask("pragma freelist_count")[0].freelist_count * 4096 / 1e6).toFixed(1)} free; ${visits} visits summed up`);
  }
  took.sort((one, other) => one - other);
  console.log(`a day's work, of ${took.length} days: middle ${took[took.length >> 1].toFixed(1)} ms, 95 of 100 ${took[Math.floor(took.length * 0.95)].toFixed(1)}, longest ${took.at(-1).toFixed(1)}`);
}

async function main() {
  const { positionals: [folder], values } = parseArgs({
    allowPositionals: true,
    options: { keep: { type: "string", default: "40" }, only: { type: "string" }, fault: { type: "string" }, "at-once": { type: "string", default: "5" }, sizes: { type: "boolean", default: false }, years: { type: "string", default: "5" }, one: { type: "string" } },
  });
  if (!folder || !existsSync(folder)) throw new Error("node tools/market-year.mjs <folder>, which has to be there");
  const keep = Number(values.keep), options = { ...YEAR, keep, fault: values.fault };
  if (values.one) { // one comparison, for the program that runs several side by side
    const [store, day] = values.one.split(":");
    console.log(JSON.stringify(await compareAt(folder, store, Number(day), options)));
    return;
  }
  if (!["year.sqlite3", "second.sqlite3", "names.txt"].every((name) => existsSync(join(folder, name)))) console.log(await makeStores(folder));
  if (values.sizes) return sizes(resolve(folder), Number(values.years));
  const built = spawnSync(CARGO, ["build", "-q", "--profile", "books", "-p", "leafpeek-dev"], { cwd: RUST, env: ENV, stdio: "inherit" }); // once, before several ask for it
  if (built.status !== 0) throw new Error("leafpeek-dev could not be built");
  const began = performance.now(), left = values.only?.split(",") ?? STORES.flatMap((store) => YEAR.asked.map((day) => `${store}:${day}`)), all = [];
  const runs = async () => {
    for (let one; (one = left.shift());) {
      const from = performance.now(), child = spawn(process.execPath, [ITSELF, resolve(folder), "--one", one, "--keep", String(keep), ...(values.fault ? ["--fault", values.fault] : [])], { stdio: ["ignore", "pipe", "inherit"] });
      let said = "";
      child.stdout.setEncoding("utf8").on("data", (text) => { said += text; });
      const code = await new Promise((settle) => { child.once("close", settle); });
      if (code !== 0) throw new Error(`${one} ended with ${code}`);
      const its = JSON.parse(said);
      all.push(its);
      console.log(`${one}: ${its.summed} days summed up, ${Object.values(its.kinds).reduce((many, kind) => many + kind.compared, 0)} answers compared, ${Object.values(its.kinds).reduce((many, kind) => many + differs(kind), 0)} differ, ${Object.values(its.kinds).reduce((many, kind) => many + Object.values(kind.excepted).reduce((one, [other]) => one + other, 0), 0)} more as an exception says, ${((performance.now() - from) / 1000).toFixed(0)} s`);
    }
  };
  await Promise.all(Array.from({ length: Math.min(Number(values["at-once"]), left.length) }, runs));
  const faults = all.flatMap(faultsOf), excused = excusedOf(all);
  if (!values.only && !values.fault && keep === 40 && !isDeepStrictEqual(excused, EXCUSED)) faults.push(`other answers differ by an exception than are written down: ${JSON.stringify(excused)}\n  written down: ${JSON.stringify(EXCUSED)}`);
  console.log(`\n${table(all)}\n\n${faults.length ? faults.join("\n") : "No answer differs."}\nThose that differ by an exception: ${JSON.stringify(excused)}\nIt took ${((performance.now() - began) / 1000).toFixed(0)} s.`);
  process.exitCode = faults.length ? 1 : 0;
}

if (process.argv[1] && resolve(process.argv[1]) === ITSELF) await main();
