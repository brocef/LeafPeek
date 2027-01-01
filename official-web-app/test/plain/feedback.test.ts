// What goes along with a reported problem: only fields of the list, and no character's name.
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { detailsOf, EARLIER_PACKAGES, FONT_SETS, JOBS, LIMITS, PACKAGES, PARTS, readDetails, REASONS, readWords, type Source } from "../../shared/feedback.ts";

const REPOSITORY = new URL("../../../", import.meta.url);
const read = (path: string) => readFileSync(new URL(path, REPOSITORY), "utf8");

/** A word that no list of ours has. It looks like a character's name, in small letters as in a file's name too. */
const MARKER = "quarmby7";
const TIME = "2026-12-08 14:03:12.345 -0500";
/** Where version 0.3 lay, which was in Python. Its reports stand in the database, so what they hold must be read as before. */
const PACKAGE = "/lib/python3.13/site-packages/leafpeek";

const SOURCE: Source = {
  official: true, site: "0123456789ab", reader: "0.1.0-a6256a30318b", browser: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/143.0.0.0", stage: "reading", trouble: null,
  view: {
    picture: [1920, 1080], scale: 1, status_bar: 1056, areas: { exp_text: [899, 1044, 106, 12], minimap: [0, 0, 200, 150] }, minimap_right: 200,
    notices: [{ text: `${MARKER} is not read`, tone: "warning" }], notice: MARKER, settings: { log_level: MARKER, font_set: "windows", pictures_per_second: 4, dark: true },
    values: {
      level: { value: 52, age: null }, exp: { value: 1234, age: 3 }, exp_percent: { value: 12.34, age: 3 }, hp: { value: 900, age: null }, hp_max: { value: 1000, age: null },
      character_name: { value: MARKER, age: null }, character_name_folded: { value: MARKER, age: null }, job: { value: "Chief Bandit", age: 7 }, map: { value: "Free Market <1>", age: null }, [MARKER]: { value: 1, age: null },
    },
    reading: { state: "no_picture", reason: "minimized", per_second: 4, [MARKER]: 1 },
    declarations: { core: [MARKER] },
    plugins: [
      { name: "market_analyzer", title: MARKER, short_title: MARKER, on: true, problem: `could not read ${MARKER}'s shop`, started: true, settings: { seller: MARKER, limit: 20 }, groups: [MARKER], cards: [{ text: MARKER }] },
      { name: "exp_tracker", on: false, problem: null, settings: {} },
    ],
    [MARKER]: MARKER,
  },
  look: { width: 1922, height: 1112, took: 41.27, perSecond: 3.98, again: false, slow: "fewer", problem: `no bar in ${MARKER}` },
  lines: [
    `${TIME} INFO engine.loop: hello ${MARKER}`, `${TIME} ERROR engine.loop: ${MARKER} broke`, `${TIME} ERROR engine.loop: again`, `${TIME} WARNING host.driven: the plugin market_analyzer broke at plugin.py:310 plugins/market_analyzer/main.py:88`,
    `${TIME} WARNING host.driven: the plugin x broke at ${MARKER}.py:3 ../${MARKER}.py:4`,
    "Traceback (most recent call last):", `  File "${PACKAGE}/builtin/shop.py", line 120, in read`, `    name = "${MARKER}"`, `  File "/lib/python3.13/json/${MARKER}.py", line 3, in load`, `ValueError: ${MARKER}`,
    // An error's message with several lines, which look like the log's own.
    `${TIME} ERROR ${MARKER}: hello`, `${TIME} ERROR Quarmby7: hello`, `ERROR ${MARKER}: hello`, `  File "${PACKAGE}/${MARKER}.py", line 1, in read`, `  File "${PACKAGE}/builtin/Quarmby7.py", line 1, in read`,
    `x\u2028${TIME} ERROR host.${MARKER}: hello`, `x\u2028  File "${PACKAGE}/builtin/${MARKER}.py", line 1, in read`,
  ],
};

const DETAILS = {
  format: 1, ai_may_read: true, site: "0123456789ab", reader: "0.1.0-a6256a30318b", browser: SOURCE.browser, stage: "reading",
  picture: [1920, 1080], scale: 1, status_bar: 1056, areas: { exp_text: [899, 1044, 106, 12], minimap: [0, 0, 200, 150] },
  reading: { state: "no_picture", reason: "minimized", per_second: 4 },
  look: { width: 1922, height: 1112, took: 41.27, per_second: 3.98, slow: "fewer", not_read: true },
  values: {
    level: { value: 52, age: null }, exp: { value: 1234, age: 3 }, exp_percent: { value: 12.34, age: 3 }, hp: { value: 900, age: null }, hp_max: { value: 1000, age: null },
    job: { value: "Chief Bandit", age: 7 }, map: { value: "Free Market <1>", age: null },
  },
  name_read: true,
  settings: { core: { font_set: "windows", pictures_per_second: 4, dark: true }, market_analyzer: { limit: 20 } },
  plugins: [{ name: "market_analyzer", on: true, problem: true }, { name: "exp_tracker", on: false, problem: false }],
  errors: [["ERROR", "engine.loop", 2], ["WARNING", "host.driven", 2]],
  places: ["plugin.py:310", "plugins/market_analyzer/main.py:88", "builtin/shop.py:120"],
};
const json = (value: unknown) => JSON.parse(JSON.stringify(value));

describe("the details of a problem", () => {
  it("hold what helps to find it, and nothing else of what the page has", () => {
    expect(json(detailsOf(SOURCE))).toEqual(DETAILS);
    expect(JSON.stringify(detailsOf(SOURCE)).toLowerCase()).not.toContain(MARKER);
  });

  it("hold a name nowhere, whichever text is put into whichever field", () => {
    /** The same source with this in the place of every text but the few that are free by design. */
    const replaced = (value: unknown, name = ""): unknown => {
      if (typeof value === "string") return ["map", "browser", "site", "reader"].includes(name) ? value : MARKER;
      if (Array.isArray(value)) return value.map((one) => replaced(one, name));
      return typeof value === "object" && value !== null ? Object.fromEntries(Object.entries(value).map(([key, one]) => [key, replaced(one, key === "value" ? name : key)])) : value;
    };
    const { settings, plugins, ...rest } = SOURCE.view as Record<string, any>;
    const view = { ...replaced(rest) as object, settings: replaced(settings), plugins: plugins.map((plugin: any) => ({ ...replaced(plugin) as object, name: plugin.name })) };
    const details = detailsOf({ ...SOURCE, stage: MARKER, trouble: MARKER, view, look: replaced(SOURCE.look), lines: SOURCE.lines.map(() => MARKER) });
    expect(JSON.stringify(details)).not.toContain(MARKER);
    for (const name of ["stage", "trouble", "errors", "places"]) expect(details).not.toHaveProperty(name);
    expect(details.name_read).toBe(true);
  });

  it("hold nothing of a party, whose names and numbers stand in Party Quester's parts, its data and its settings", () => {
    const party = { members: [{ name: MARKER, you: false, counts: [{ item: 4001024, count: 7654321, age: 3, how: "read", at_least: false }] }], ends_in: 3600 };
    const table = [{ type: "table", heads: ["Member", "Glowing Dust"], rows: [[MARKER, "7654321, 3 s ago"]] }];
    const plugin = { name: "party_quester", title: "Party Quester", on: true, problem: null, settings: { started: true }, panel: table, web_panel: table, overview: table, data: { party_quest: { asked: [4001024], counts: [] }, party }, party };
    const details = detailsOf({ ...SOURCE, view: { ...(SOURCE.view as object), plugins: [plugin] } });
    expect(json(details).plugins).toEqual([{ name: "party_quester", on: true, problem: false }]);
    expect(JSON.stringify(details)).not.toMatch(new RegExp(`${MARKER}|7654321|4001024`, "i"));
  });

  it("hold a value of more than a billion, and that a name was read by either of its two readers", () => {
    const values = { exp: { value: 1_500_000_000, age: null }, character_name_folded: { value: MARKER, age: null } };
    expect(json(detailsOf({ ...SOURCE, view: { values } }))).toMatchObject({ name_read: true, values: { exp: { value: 1_500_000_000 } } });
    expect(detailsOf({ ...SOURCE, view: { values: {} } }).name_read).toBe(false);
  });

  it("are there before the reader has said anything", () => {
    const { site, browser } = SOURCE;
    expect(json(detailsOf({ ...SOURCE, reader: null, stage: "before", trouble: "no window", view: null, look: null, lines: [] }))).toEqual({ format: 1, ai_may_read: true, site, browser, stage: "before", trouble: "no window" });
  });

  it("say that an AI assistant may read it only from a page of the official site, whose form says so", () => {
    expect(detailsOf({ ...SOURCE, official: false })).not.toHaveProperty("ai_may_read");
    for (const other of [undefined, false, "true", 1, {}]) expect(readDetails({ ai_may_read: other }), String(other)).toEqual({ format: 1 });
  });

  it("come out of the server's check as they were made", () => {
    const details = detailsOf(SOURCE);
    expect(readDetails(details)).toEqual(details);
    expect(readDetails(json(details))).toEqual(details);
  });

  it.each([null, undefined, 7, "x", [], {}, { format: 2 }, { areas: [], values: 3, plugins: {}, errors: "x", places: {}, settings: null, picture: "12", reading: [], look: 1 }])("are nothing but their format for %j", (value) => {
    expect(json(readDetails(value))).toEqual({ format: 1 });
  });

  it.each<[string, object]>([
    ["a name in the place of a job", { values: { job: { value: MARKER, age: 1 } } }], ["one of a stage", { stage: MARKER }], ["one of a trouble", { trouble: MARKER }], ["one of a reason", { reading: { reason: MARKER, state: MARKER } }],
    ["one of a part of the log", { errors: [["ERROR", MARKER, 1], ["ERROR", `${MARKER}.engine`, 1], ["INFO", "engine", 1]] }], ["one of a file", { places: [`${MARKER}.py:1`, `../${MARKER}.py:1`, "builtin/shop.py"] }],
    ["one of a set of letters", { settings: { core: { font_set: MARKER, other: "windows" } } }], ["numbers that are none", { scale: "1", status_bar: 1.5, look: { took: null, width: 1e9 }, values: { hp: { value: "9" }, mp: { value: 1e13 } } }],
    ["a version with other letters", { site: "1.0 beta", reader: "a".repeat(41) }], ["an area with another name", { areas: { "Quarmby 7": [1, 2, 3, 4], __proto__: [1, 2, 3, 4], ["a".repeat(41)]: [1, 2, 3, 4], good: [1, 2, 3], better: [1, 2, 3, 4.5] } }],
    ["a browser's or map's name too long, or with odd characters", { browser: "x".repeat(301), values: { map: { value: "a\u202eb" } } }], ["half a letter", { browser: "a\ud83d", values: { map: { value: "\udc00" } } }], ["an escape", { browser: "\u001b[2J" }], ["fields nobody knows", { notices: MARKER, character_name: MARKER }],
  ])("leave out %s", (_, given) => {
    expect(json(readDetails(given))).toEqual({ format: 1 });
  });

  it("have at most 40 areas, 11 owners with 30 settings, 10 plugins, 20 kinds of errors and 10 places", () => {
    const many = <T>(count: number, make: (index: number) => T) => Array.from({ length: count }, (_, index) => make(index));
    const details = readDetails({
      areas: Object.fromEntries(many(41, (index) => [`a${index}`, [1, 2, 3, 4]])), settings: Object.fromEntries(many(12, (index) => [`s${index}`, index ? { a: 1 } : Object.fromEntries(many(31, (one) => [`x${one}`, true]))])),
      plugins: many(11, (index) => ({ name: `p${index}` })), errors: many(21, (index) => ["ERROR", `engine.e${index}`, 1]), places: many(11, (index) => `cli.py:${index}`),
    });
    expect([Object.keys(details.areas!).length, Object.keys(details.settings!).length, Object.keys(details.settings!.s0!).length, details.plugins!.length, details.errors!.length, details.places!.length]).toEqual([40, 11, 30, 10, 20, 10]);
    expect(details.places!.at(-1)).toBe("cli.py:10"); // the last ones, where it broke
  });

  it("stay below the limit even when everything is as large as it may be, and the errors stay", () => {
    const long = (index: number) => `engine.${String(index).padStart(33, "x")}`;
    const all = (count: number, value: unknown) => Object.fromEntries(Array.from({ length: count }, (_, index) => [long(index), value]));
    const largest = {
      ai_may_read: true, site: "a".repeat(40), reader: "a".repeat(40), browser: "\u{1F341}".repeat(300), stage: "checking", trouble: "ended before Start", picture: [-9999999, -9999999], scale: -99999999.123, status_bar: -9999999,
      areas: all(40, [-9999999, -9999999, -9999999, -9999999]), reading: { state: "no_picture", reason: "permission_missing", per_second: -99999999.123 },
      look: { width: -9999999, height: -9999999, took: -99999999.123, per_second: -99999999.123, slow: "too slow", not_read: false },
      values: { ...Object.fromEntries(["level", "exp", "exp_percent", "hp", "hp_max", "mp", "mp_max"].map((name) => [name, { value: -99999999.123, age: -9999999 }])), job: { value: "Dragon Knight", age: -9999999 }, map: { value: "\u{1F341}".repeat(80), age: -9999999 } },
      name_read: false, settings: Object.fromEntries(Array.from({ length: 11 }, (_, index) => [long(index), all(30, -99999999.123)])),
      plugins: Array.from({ length: 10 }, (_, index) => ({ name: long(index), on: false, problem: false })), errors: Array.from({ length: 20 }, (_, index) => ["CRITICAL", long(index), 9999999]),
      places: Array.from({ length: 10 }, (_, index) => `engine/${String(index).padStart(70, "x")}.py:9999999`),
    };
    const details = readDetails(largest);
    expect(new TextEncoder().encode(JSON.stringify(details)).length).toBeLessThanOrEqual(LIMITS.details);
    expect(Object.keys(largest).filter((name) => !(name in details)).sort()).toEqual(["areas", "settings"]);
    expect([details.errors!.length, details.places!.length]).toEqual([20, 10]);
    expect(readDetails(details)).toEqual(details);
  });
});

describe("the places of the reader in Rust", () => {
  const placesOf = (...lines: string[]) => detailsOf({ ...SOURCE, lines }).places;
  /** An error as the worker writes it into its console: its first line, and then where in the worker's own file it came from. */
  const broke = (place: string) => [`Error: LeafPeek broke at ${place}.`, "    at Running.asked (https://leafpeek.app/reader/0.4.0-a6256a30318b/worker.js:12:3456)"];

  it("a break of the program and one of a plugin give file and line, and no column", () => {
    expect(placesOf(...broke("market/src/store.rs:184:9"))).toEqual(["market/src/store.rs:184"]);
    const line = `${TIME} WARNING host.driven: the plugin market_analyzer broke at plugin/src/runner.rs:63 market/src/analyzer/mod.rs:88`;
    expect(detailsOf({ ...SOURCE, lines: [line, ...broke("reader/src/descriptions/learning.rs:7:1")] })).toMatchObject({
      errors: [["WARNING", "host.driven", 1]], places: ["plugin/src/runner.rs:63", "market/src/analyzer/mod.rs:88", "reader/src/descriptions/learning.rs:7"],
    });
  });

  it("the sentence of the library's own error is the one that is known here", () => {
    const [, sentence] = read("web/library/src/reader/broke.ts").match(/super\(place \? `([^`]+)` :/)!;
    expect(placesOf(`Error: ${sentence!.replace("${place}", "host/src/core/mod.rs:408:17")}`)).toEqual(["host/src/core/mod.rs:408"]);
  });

  it.each([
    // Other words in the place of the place, or beside it.
    `Error: LeafPeek broke at ${MARKER}.`, `Error: LeafPeek broke at ${MARKER}.rs:1:2.`, `Error: LeafPeek broke at ${MARKER}/src/store.rs:1:2.`, `Error: LeafPeek broke at market/${MARKER}.rs:1:2.`, `Error: LeafPeek broke at market/${MARKER}/store.rs:1:2.`,
    `Error: LeafPeek broke at market/src/store.rs:1:2. ${MARKER}`, `Error: LeafPeek broke at market/src/store.rs:1:2.${MARKER}`, `Error: LeafPeek broke at market/src/store.rs:1:2: ${MARKER}.`, `${MARKER} Error: LeafPeek broke at market/src/store.rs:1:2.`,
    `Error: LeafPeek broke at market/src/store.rs:1:2 ${MARKER}/src/a.rs:1:2.`, `Error: LeafPeek broke at market/src/Quarmby7.rs:1:2.`, `Error: LeafPeek broke at market/src/quarmby 7.rs:1:2.`, `Error: LeafPeek broke at market/src/quarmby-7.rs:1:2.`,
    `Error: LeafPeek broke (${MARKER}).`, "Error: LeafPeek broke (unreachable).", `LeafPeek's reader has failed. Error: LeafPeek broke at market/src/store.rs:1:2.`,
    // Lines that only look like one: another beginning, an end of a line that is none for the page, a letter that looks like another, digits of another script.
    " Error: LeafPeek broke at market/src/store.rs:1:2.", "error: LeafPeek broke at market/src/store.rs:1:2.", `x\u2028Error: LeafPeek broke at market/src/store.rs:1:2.`, "Error: LeafPeek broke at market/src/store.rs:1:2.\u2028x", "Error: LeafPeek broke at m\u0430rket/src/store.rs:1:2.",
    "Error: LeafPeek broke at market/src/store.rs:\u0661:2.", "Error: LeafPeek broke at market/src/store.rs:12345678:2.", "Error: LeafPeek broke at market/src/store.rs:1.", "Error: LeafPeek broke at market/src/store.py:1:2.",
    // Files that are not LeafPeek's, and ways out of its folders.
    "Error: LeafPeek broke at packages/index.crates.io-1949cf8c6b5b557f/png-0.18.1/src/lib.rs:1:2.", "Error: LeafPeek broke at /rustc/0123/library/core/src/option.rs:1:2.", "Error: LeafPeek broke at home/src/a.rs:1:2.", "Error: LeafPeek broke at books/src/a.rs:1:2.",
    "Error: LeafPeek broke at market/../src/store.rs:1:2.", "Error: LeafPeek broke at /market/src/store.rs:1:2.", "Error: LeafPeek broke at market\\src\\store.rs:1:2.", "Error: LeafPeek broke at market/src.rs:1:2.", `Error: LeafPeek broke at market/src/${"a".repeat(80)}.rs:1:2.`,
    `${TIME} WARNING host.driven: the plugin x broke at ${MARKER}/src/store.rs:3 ../${MARKER}.rs:4 market/${MARKER}.rs:5 market/src:6`,
  ])("nothing of %j", (line) => {
    const details = detailsOf({ ...SOURCE, lines: [line] });
    expect(details).not.toHaveProperty("places");
    expect(JSON.stringify(details).toLowerCase()).not.toContain(MARKER);
  });

  it("the server takes none that the page would not have sent", () => {
    const good = ["market/src/store.rs:184", "web/src/page_exports.rs:9999999"];
    const bad = [`${MARKER}/src/a.rs:1`, `market/${MARKER}.rs:1`, `${MARKER}.rs:1`, "market.rs:1", "market/src/.rs:x", "market/src/store.rs", "market/src/store.rs:1:2", "market/src/store.rs:1\n", "builtin/shop.rs:1", "market/src/store.py:1", "Market/src/store.rs:1", "books/src/a.rs:1", { place: MARKER }, 7];
    expect(json(readDetails({ places: [...bad, ...good] }))).toEqual({ format: 1, places: good });
  });
});

describe("the lists are those of LeafPeek", () => {
  const words = (text: string | undefined) => [...(text ?? "").matchAll(/"([^"]+)"/g)].map(([, word]) => word);
  it("the jobs", () => expect(words(read("rust/reader/src/status_bar.rs").match(/^const JOBS: [^=]+= \[([^\]]*)\]/m)?.[1])).toEqual([...JOBS]));
  it("the line that says where a plugin broke", () => {
    const [, form] = read("rust/host/src/driven/direct.rs").match(/Level::Warning, "host\.driven", format!\("(the plugin \{\} broke at \{\})", self\.name, places\.join\(" "\)\)/)!;
    const line = `${TIME} WARNING host.driven: ${form!.replace("{}", "market_analyzer").replace("{}", "plugin/src/lib.rs:310 market/src/store.rs:120")}`;
    expect(detailsOf({ ...SOURCE, lines: [line] }).places).toEqual(["plugin/src/lib.rs:310", "market/src/store.rs:120"]);
  });
  it("the reasons without a picture", () => expect(words(read("rust/system/src/windows.rs").match(/pub fn word\(self\)[\s\S]*?\n {4}\}/)?.[0])).toEqual([...REASONS]));
  it("the sets of letters", () => expect(words(read("rust/host/src/core/mod.rs").match(/^pub const FONT_SETS: [^=]+= \[(.*)\];/m)?.[1])).toEqual([...FONT_SETS]));
  it("the reading's states", () => expect(words(read("rust/engine/src/reading_status.rs").match(/pub fn state\(self\)[\s\S]*?\n {4}\}/)?.[0])).toEqual(["waiting", "reading", "no_picture"]));
  it("the packages in Rust", () => {
    const packages = readdirSync(new URL("rust/", REPOSITORY), { withFileTypes: true }).filter((entry) => entry.isDirectory() && existsSync(new URL(`rust/${entry.name}/Cargo.toml`, REPOSITORY)));
    expect(packages.map(({ name }) => name).sort()).toEqual([...PACKAGES].sort());
  });
  it("a report from a version that had other packages keeps its places", () => {
    expect(EARLIER_PACKAGES.filter((name) => (PACKAGES as readonly string[]).includes(name))).toEqual([]);
    const places = EARLIER_PACKAGES.map((name) => `${name}/src/lib.rs:12`);
    expect(readDetails({ places })).toEqual({ format: 1, places });
  });
  it("each file in Rust can be named as a place", () => {
    const files = PACKAGES.flatMap((name) => readdirSync(new URL(`rust/${name}/src/`, REPOSITORY), { recursive: true, encoding: "utf8" }).filter((file) => file.endsWith(".rs")).map((file) => `${name}/src/${file.replaceAll("\\", "/")}`));
    expect(files.length).toBeGreaterThan(100);
    expect(files.filter((file) => readDetails({ places: [`${file}:1`] }).places?.length !== 1)).toEqual([]);
  });
  it("the parts of the log", () => {
    const code = PACKAGES.filter((name) => name !== "dev").flatMap((name) => readdirSync(new URL(`rust/${name}/src/`, REPOSITORY), { recursive: true, encoding: "utf8" }).filter((file) => file.endsWith(".rs")).map((file) => read(`rust/${name}/src/${file}`)));
    const found = new Set(code.flatMap((text) => [...text.matchAll(/Level::\w+, "([a-z_]+)(?:\.[a-z_]+)*",/g)].map(([, part]) => part!)));
    expect([...found]).toEqual(expect.arrayContaining(["host", "overlay", "tools"]));
    expect([...found].filter((part) => !(PARTS as readonly string[]).includes(part))).toEqual([]);
  });
});

describe("a player's words", () => {
  it.each([["  hello\r\n\tthere\r ", "hello\n there"], ["<script>\"'", "<script>\"'"], ["\u{1F341}".repeat(2000), "\u{1F341}".repeat(2000)], ["\u200bx\u202e", "\u200bx\u202e"]])("%j", (text, words) => {
    expect(readWords(text)).toBe(words);
  });
  it.each(["", " \n ", "x".repeat(2001), "a\0b", "a\u001b[2J", "a\u0085b", "a\ud83d"])("%j are refused", (text) => {
    expect(readWords(text)).toBeUndefined();
  });
});
