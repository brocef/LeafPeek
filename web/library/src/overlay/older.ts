// What a newer page sends to an older overlay. The overlay checks each drawing and refuses one that holds anything it does not know, so what is newer is left out here.
//
// **Leaving out never changes the meaning of what stays.** `elements.ts` says what may be left out alone (`harmless`). Without any other newer thing its part would say something wrong, as "744K" in the
// place of "about 744K". Then the notice stands in the part's place, and a shape is left out whole. So it is, too, with what `elements.ts` does not name: the view then comes from a host that is newer than this page.
//
// This file knows no element by name, so a new one needs no change here. Two things it does not do, and `cargo dev elements` refuses a description that needs them:
// - The words in the frame of a view (`share`, `reading`, a plugin's `from`). The overlay refuses a view with one that it does not know.
// - Numbers. An overlay with a smaller limit refuses a drawing beyond it whole.
import { type Element, ELEMENTS, type Elements, type Field } from "./elements.js";

type Some = Record<string, unknown>;

export function isObject(given: unknown): given is Some {
  return typeof given === "object" && given !== null && !Array.isArray(given);
}

/** Stands for something that cannot be kept, nor left out alone: what it stands in goes with it, up to the part or the shape. */
const GOES = Symbol("goes");
/** Stands for something that is left out alone. */
const LEFT = Symbol("left out");
const own = <T>(all: Record<string, T> | undefined, name: unknown): T | undefined => (all && typeof name === "string" && Object.hasOwn(all, name) ? all[name] : undefined);
const versionOf = (given: unknown): number => (typeof given === "number" ? given : 1); // who says none is of 0.4.0, which had what version 1 has
/** The object with each entry of its list `name` changed. Anything else stays as it is. */
const each = (given: unknown, name: string, change: (entry: unknown) => unknown): unknown => (isObject(given) && Array.isArray(given[name]) ? { ...given, [name]: given[name].map(change) } : given);

/** The notices in one panel, those inside its sections and tables too. Many newer parts whose groups differ in turn would each have one, and an overlay refuses a whole drawing with too many letters. */
const MOST_NOTICES = 20;

class Older {
  private notices = 0; // in the panel so far

  constructor(private readonly known: number, private readonly described: Elements) {}

  /** The parts of a panel, or of a list inside another part, and for each given one its new place, or none where the notice stands for it. Newer parts beside each other have one notice together: with
   * one for each, the notices alone could be more than an overlay takes. After `MOST_NOTICES` a newer part is left out without one. */
  private parts(parts: unknown[]): { parts: unknown[]; places: (number | undefined)[] } {
    const found: unknown[] = [], places: (number | undefined)[] = [];
    let before: string | null = null; // the groups of the notice that `found` ends with
    for (const part of parts) {
      const noticed = this.notices, kept = this.tagged(part, "type", this.described.parts);
      if (kept !== GOES) {
        places.push(found.push(kept) - 1);
        before = null;
        continue;
      }
      this.notices = noticed; // those inside it went with it
      // Its groups stay with the notice, so that it is hidden where the part would be
      const top = Object.fromEntries(Object.entries(part as Some).filter(([name]) => (own(this.described.top, name)?.since ?? Infinity) <= this.known)), groups = JSON.stringify(top);
      places.push(undefined);
      if (groups === before || this.notices === MOST_NOTICES) continue;
      found.push({ ...this.described.instead, ...top });
      this.notices += 1;
      before = groups;
    }
    return { parts: found, places };
  }

  panel(parts: unknown[]): ReturnType<Older["parts"]> {
    this.notices = 0;
    return this.parts(parts);
  }

  shapes(shapes: unknown[]): unknown[] {
    return shapes.map((shape) => this.tagged(shape, "shape", this.described.shapes)).filter((shape) => shape !== GOES);
  }

  /** A part or a shape, whose `tag` says which. One without it is a row from before there were parts, which the overlay knows. */
  private tagged(given: unknown, tag: string, elements: Record<string, Element>): unknown {
    if (!isObject(given) || !Object.hasOwn(given, tag)) return given;
    const { [tag]: which, ...rest } = given, found = this.element(rest, own(elements, which), this.described.top);
    return isObject(found) ? { [tag]: which, ...found } : found;
  }

  private element(given: Some, element: Element | undefined, besides: Record<string, Field> = {}): unknown {
    if (!element || element.since > this.known) return GOES;
    if (element.either) {
      const form = element.either.map((name) => own(this.described.objects, name)).find((one) => Object.keys(given).every((name) => own(one?.fields, name)));
      return this.element(given, form);
    }
    const found: Some = {}, left = new Set<string>(), field = (name: string) => own(element.fields, name) ?? own(besides, name);
    for (const [name, value] of Object.entries(given)) {
      const kept = this.held(value, field(name));
      if (kept === GOES) return GOES;
      if (kept === LEFT) left.add(name);
      else found[name] = kept;
    }
    return Object.fromEntries(Object.entries(found).filter(([name]) => !left.has(field(name)?.beside ?? "")));
  }

  private held(value: unknown, field: Field | undefined): unknown {
    if (!field) return GOES;
    if (field.since > this.known) return field.harmless ? LEFT : GOES;
    const { word: list, of } = field;
    if (list) {
      const word = own(this.described.words[list], value);
      if (typeof value !== "string" || (word && word.since <= this.known)) return value;
      return word?.harmless ? LEFT : GOES;
    }
    if (of === "part") return Array.isArray(value) ? this.parts(value).parts : value;
    if (!of) return value;
    const one = (given: unknown): unknown => (isObject(given) ? this.element(given, own(this.described.objects, of)) : given);
    if (!Array.isArray(value)) return one(value);
    const all = value.map(one);
    return all.includes(GOES) ? GOES : all;
  }
}

/** The view as an overlay may get it whose description has the number `known`: the same one unless the view is newer. */
export function older(view: Some, known: number, described: Elements = ELEMENTS): Some {
  if (versionOf(view.elements) <= known) return view;
  const less = new Older(known, described), places = new Map<unknown, (number | undefined)[]>();
  const fewer = each(view, "plugins", (plugin) => {
    if (!isObject(plugin)) return plugin;
    const found = { ...plugin };
    if (Array.isArray(plugin.panel)) {
      const panel = less.panel(plugin.panel);
      found.panel = panel.parts;
      places.set(plugin.name, panel.places);
    }
    if (Array.isArray(plugin.shapes)) found.shapes = less.shapes(plugin.shapes);
    return found;
  });
  // The view also names parts by their places in a panel: those in which a plugin says itself what does not read, so that the overlay need not. The notice does not say it, so its place is none of them
  const moved = (teller: unknown): unknown => {
    const now = isObject(teller) ? places.get(teller.plugin) : undefined;
    return now ? each(teller, "at", (told) => (Array.isArray(told) ? told.flatMap((at) => (typeof at === "number" ? now[at] ?? [] : at)) : told)) : teller;
  };
  const told = each(fewer, "now", (panel) => each(panel, "unread", (one) => each(one, "told_by", moved)));
  return { ...(told as Some), elements: known };
}
