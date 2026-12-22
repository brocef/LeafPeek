// One value with every field filled in (leafpeek/host/ui_parts.py, `read_value` and `_read_pieces`).
import { b, BIGGEST, choice, dicts, isDict, n, s, strength, time, whole, type Json } from "./basics.js";
import { MARKS, TONES, type ReadButton, type ReadPiece, type ReadValue } from "./types.js";

const FEWEST_SPARK = 2;
const MOST_SPARK = 200;
const TIME_FORMS = ["clock", "age"] as const;

function filled(): ReadValue {
  return {
    text: null, number: null, decimals: 0, price: null, approx: false, price_range: null, time: null, time_form: "clock",
    button: null, spark: null, unit: null, note: null, tone: "neutral", strength: 3, mark: "auto", chip: false, hint: null,
  };
}

/** A value with every field filled in. One it cannot read is empty text. */
export function readValue(value: Json): ReadValue {
  if (typeof value === "string") return { ...filled(), text: value };
  if (!isDict(value)) return { ...filled(), text: "" };
  const price = n(value.price);
  const lowHigh = value.price_range;
  const priceRange = Array.isArray(lowHigh) && lowHigh.length === 2 && lowHigh.every((x) => n(x) !== null)
    && 0 <= (lowHigh[0] as number) && (lowHigh[0] as number) <= (lowHigh[1] as number)
    ? [lowHigh[0], lowHigh[1]] as [number, number] : null;
  const given = value.button;
  const button: ReadButton | null = isDict(given) && s(given.text) !== null && s(given.id) !== null
    ? { text: given.text as string, id: given.id as string } : null;
  const spark = Array.isArray(value.spark) ? value.spark.filter((x): x is number => n(x) !== null) : [];
  const decimals = value.decimals;
  const main = {
    text: s(value.text), number: n(value.number), price: price !== null && price >= 0 ? price : null, price_range: priceRange,
    time: time(value.time), button,
  };
  if (Object.values(main).filter((v) => v !== null).length > 1) return { ...filled(), text: "" }; // which to show is not known
  const found: ReadValue = {
    ...filled(), ...main,
    decimals: whole(decimals) && decimals >= 0 && decimals <= 3 ? decimals : 0,
    approx: b(value.approx), time_form: choice(value.time_form, TIME_FORMS, "clock"),
    spark: FEWEST_SPARK <= spark.length && spark.length <= MOST_SPARK ? spark : null,
    unit: s(value.unit), note: s(value.note), hint: s(value.hint),
    tone: choice(value.tone, TONES, "neutral"), strength: strength(value.strength),
    mark: choice(value.mark, MARKS, "auto"), chip: b(value.chip),
  };
  if (Object.values(main).every((v) => v === null) && found.spark === null) found.text = "";
  const item = value.item;
  if (whole(item) && 1 <= item && item <= BIGGEST && (main.text !== null || button !== null)) found.item = item;
  return found;
}

/** A row's pieces: a button with its id, or a text; anything else is dropped. */
export function readPieces(value: Json): ReadPiece[] {
  const pieces: ReadPiece[] = [];
  for (const piece of dicts(value)) {
    if (s(piece.button) !== null && s(piece.id) !== null) pieces.push({ button: piece.button as string, id: piece.id as string });
    else if (s(piece.text) !== null) pieces.push({ text: piece.text as string });
  }
  return pieces;
}
