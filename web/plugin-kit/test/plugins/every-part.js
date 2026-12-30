/* leafpeek-plugin
name: every_part
title: Every Part
version: 1.0.0
kit: 1
events: []
reads: []
settings:
  many_rows: {type: boolean, default: false, description: "Fills the drawing to just under every limit at once."}
*/
// Every kind of part, for tests. The paged table answers Earlier and Later, the chips choose which monsters are listed, and the search box filters the paged table.
//
// With `many_rows` on, a table, a chart and data come to it that bring the whole drawing to just under every limit, with ids at their longest and numbers at their widest.

const START = 1765807392; // the charts' first time
const PAGE = 50; // rows of the paged table at a time
const ITEMS = Array.from({ length: 1240 }, (_, at) => `Item ${at + 1}`);
const MONSTERS = [["all", "All"], ["small", "Small"], ["large", "Large"]];
const KILLS = [["Snail", 3, "small"], ["Slime", 10, "small"], ["Mushroom", 5, "small"], ["Stump", 7, "large"]];

const COLUMNS = ["이름", "가격", "범위", "값", "끝"];
const MANY_ROWS = 216;
const WITH_IDS = 187; // of these rows
const HANGUL = "가나다라마바사아자차카타파하"; // letters of the kind that players' names use
const TINY = 1e-300; // numbers at their widest as JSON writes them

/** Text of this length, different for each number. */
const hangul = (number, letters) => (number + HANGUL.repeat(Math.ceil(letters / HANGUL.length))).slice(0, letters);
const wide = (number) => (1 + number / 9973) * TINY;

function many() {
  const cell = (n) => ({ price_range: [wide(n), wide(n) * 2], approx: true, tone: "good", strength: 3, mark: "auto", chip: true });
  const row = (_, n) => ({ cells: COLUMNS.map(() => cell(n)), ...(n < WITH_IDS && { id: hangul(n, 101), action: () => {} }) });
  const time = (n) => START + 60 * n + n / 7;
  return [
    { type: "table", title: "Many rows", columns: COLUMNS, rows: Array.from({ length: MANY_ROWS }, row) },
    {
      type: "chart",
      title: "Many points",
      series: [{ name: "Many points", points: [0, 1].map((n) => [time(n), -wide(n)]) }],
      band: { name: "Many triples", points: Array.from({ length: 3975 }, (_, n) => [time(n), -wide(n), wide(n)]) },
    },
  ];
}

export default (leafpeek) => {
  let [offset, chosen, search] = [PAGE, "all", ""];

  const reset = () => {
    [offset, chosen, search] = [PAGE, "all", ""];
  };

  leafpeek.draw(() => {
    const items = ITEMS.filter((item) => item.toLowerCase().includes(search.toLowerCase()));
    const first = Math.min(offset, Math.floor(Math.max(0, items.length - 1) / PAGE) * PAGE);
    const monsters = KILLS.filter(([, , size]) => chosen === "all" || chosen === size);
    return [
      search && { type: "notice", text: `Searched for ${search}`, tone: "info" },
      { type: "stat", label: "Kills", value: { number: 1240, note: "this session" }, tone: "good" },
      { type: "stat", label: "EXP per hour", value: { number: 52000, unit: "EXP" } },
      { type: "stat", label: "Trend", value: { spark: [3, 5, 4, 8, 6, 9], text: "Rising" } },
      { type: "stat", label: "Mesos", value: { price: 1380000 } },
      { type: "notice", text: "Prices are a week old.", tone: "warning" },
      {
        type: "pairs",
        pairs: [
          { label: "Map", value: "Henesys" },
          { label: "Channel", value: { number: 4 } },
          { label: "Since", value: { time: START, time_form: "age" } },
        ],
      },
      { type: "progress", label: "Level 63", fraction: 0.412, text: "41.2%" },
      { type: "progress", label: "Not known yet", fraction: null },
      {
        type: "table",
        title: "Listings",
        columns: ["Item", "Price"],
        rows: items.slice(first, first + PAGE).map((name, at) => ({ cells: [name, { price: 1000 * (first + at + 1) }] })),
        id: "listings",
        total: items.length,
        offset: first,
        page: (to) => { offset = Math.max(0, to); },
        empty: "Nothing matches",
      },
      {
        type: "table",
        title: "Monsters",
        columns: ["Monster", "Kills"],
        rows: monsters.map(([name, kills]) => ({
          cells: [name, { number: kills }],
          id: name.toLowerCase(),
          action: () => {},
          detail: name === "Mushroom" ? [{ type: "row", pieces: [{ text: "Seen in Henesys and Ellinia" }] }] : [],
          tone: kills > 6 ? "good" : undefined,
        })),
        sort: { column: 1, descending: true },
      },
      {
        type: "chart",
        title: "Prices",
        kind: "price",
        series: [
          { name: "Sold", points: [[START, 900000], [START + 3600, 1380000], [START + 7200, 9000000]], tone: "good" },
          { name: "Listed", points: [[START + 1800, 1200000], [START + 5400, 1500000]], style: "dots", tone: "info" },
        ],
        band: { name: "Usual", points: [[START, 800000, 1000000], [START + 7200, 900000, 1200000]] },
        references: [{ name: "Usual price", value: 1000000 }],
        ranges: [{ text: "1 hour", seconds: 3600 }, { text: "All", seconds: null }],
        range: 1,
        end: START + 7200,
        clip: { high: 2000000 },
      },
      {
        type: "chips",
        choices: MONSTERS.map(([id, text]) => ({ id, text, count: KILLS.filter(([, , size]) => id === "all" || id === size).length })),
        chosen,
        action: (id) => { chosen = id; },
      },
      { type: "input", id: "search", button: "Search", placeholder: "Item name", value: search || undefined, action: (text) => { [search, offset] = [text, 0]; } },
      {
        type: "section",
        title: "More",
        folded: true,
        parts: [
          { type: "table", columns: ["Note"], rows: [{ cells: ["Folded at first"] }] },
          { type: "row", pieces: [{ text: "A row with " }, { button: "Reset", action: reset }] },
        ],
      },
      { type: "row", mono: true, pieces: [{ text: "Kills  12   " }, { button: "Reset all", action: reset }] },
      ...(leafpeek.settings.many_rows ? many() : []),
      { shape: "outline", x: 10, y: 20, width: 30, height: 40, tone: "warning", thickness: 2 },
      { shape: "label", x: 10, y: 20, text: "−8%", tone: "good", strength: 2, mark: "down", style: "chip", anchor: "bottom-right", follows: { panel: "player_shop", row: 0, read_at: 1 } },
      { shape: "line", x1: 1, y1: 2, x2: 3, y2: 4 },
    ];
  });

  leafpeek.data(() => (leafpeek.settings.many_rows ? Array.from({ length: 650 }, (_, n) => hangul(n, 100)) : null));
};
