// What a newer page sends to an older overlay. The overlay checks each drawing and refuses one that holds anything it does not know, so what is newer is left out here.
//
// `elements.ts` says since when each thing exists. This file knows no element by name, so a new one needs no change here. Two things nobody can see from that list:
// - Leaving something out can break a rule between two fields that stay, such as "only a chip has a background" after a new `style`. Who adds a word or a field to a shape or a part with such rules has to look at that.
// - The words in the frame of a view (`share`, `reading`) are not in it. The overlay refuses a view with one that it does not know.
import { type Element, ELEMENTS, type Elements, type Field } from "./elements.js";

type Some = Record<string, unknown>;

export function isObject(given: unknown): given is Some {
  return typeof given === "object" && given !== null && !Array.isArray(given);
}

/** Stands for something that is newer and says nothing without what the overlay does not know. */
const NOTHING = Symbol("nothing");
const own = <T>(all: Record<string, T> | undefined, name: unknown): T | undefined => (all && typeof name === "string" && Object.hasOwn(all, name) ? all[name] : undefined);
const versionOf = (given: unknown): number => (typeof given === "number" ? given : 1); // who says none is of 0.4.0, which had what version 1 has

class Older {
  constructor(private readonly known: number, private readonly described: Elements) {}

  /** Also false for what the list does not name: the view then comes from a host that is newer than this page. */
  private knows(thing: { since: number } | undefined): boolean {
    return thing !== undefined && thing.since <= this.known;
  }

  /** A drawing's panel or a list of parts inside another one: the notice stands in the place of each part that is newer. */
  parts(parts: unknown): unknown {
    return Array.isArray(parts) ? parts.map((part) => this.part(part)) : parts;
  }

  /** Those that are newer are not there. */
  shapes(shapes: unknown): unknown {
    return Array.isArray(shapes) ? shapes.map((shape) => this.tagged(shape, "shape", this.described.shapes)).filter((shape) => shape !== NOTHING) : shapes;
  }

  private part(part: unknown): unknown {
    const found = this.tagged(part, "type", this.described.parts);
    if (found !== NOTHING) return found;
    // Its groups stay with the notice, so that it is hidden where the part would be
    const top = Object.entries(part as Some).filter(([name]) => this.knows(own(this.described.top, name)));
    return { ...this.described.instead, ...Object.fromEntries(top) };
  }

  /** A part or a shape, whose `tag` says which. One without it is a row from before there were parts, which the overlay knows. */
  private tagged(given: unknown, tag: string, elements: Record<string, Element>): unknown {
    if (!isObject(given) || !Object.hasOwn(given, tag)) return given;
    const { [tag]: which, ...rest } = given, found = this.element(rest, own(elements, which), this.described.top);
    return isObject(found) ? { [tag]: which, ...found } : found;
  }

  private element(given: Some, element: Element | undefined, besides: Record<string, Field> = {}): unknown {
    if (!element || !this.knows(element)) return NOTHING;
    if (element.either) {
      const form = element.either.map((name) => own(this.described.objects, name)).find((one) => Object.keys(given).every((name) => own(one?.fields, name)));
      return this.element(given, form);
    }
    const found: Some = {};
    let unknown = false; // whether something was left out of which the list says nothing, not even whether it was needed
    for (const [name, value] of Object.entries(given)) {
      const field = own(element.fields, name) ?? own(besides, name), kept = this.knows(field) ? this.held(value, field!) : NOTHING;
      if (kept !== NOTHING) found[name] = kept;
      else if (field?.needed) return NOTHING;
      else unknown ||= !field;
    }
    const needed = Object.entries(element.fields ?? {}).filter(([, field]) => field.needed);
    return unknown && needed.length && !needed.some(([name]) => Object.hasOwn(found, name)) ? NOTHING : found; // as a value whose one figure is new
  }

  private held(value: unknown, { word, of }: Field): unknown {
    if (word) return typeof value !== "string" || (own(this.described.words[word], value) ?? Infinity) <= this.known ? value : NOTHING;
    if (of === "part") return this.parts(value);
    if (!of) return value;
    const one = (given: unknown): unknown => (isObject(given) ? this.element(given, own(this.described.objects, of)) : given);
    if (!Array.isArray(value)) return one(value);
    const all = value.map(one);
    return all.includes(NOTHING) ? NOTHING : all;
  }
}

/** The view as an overlay may get it whose description has the number `known`: the same one unless the view is newer. */
export function older(view: Some, known: number, described: Elements = ELEMENTS): Some {
  if (versionOf(view.elements) <= known) return view;
  const less = new Older(known, described);
  const plugins = Array.isArray(view.plugins)
    ? view.plugins.map((plugin) => (isObject(plugin) ? { ...plugin, ...(plugin.panel === undefined ? {} : { panel: less.parts(plugin.panel) }), ...(plugin.shapes === undefined ? {} : { shapes: less.shapes(plugin.shapes) }) } : plugin))
    : view.plugins;
  return { ...view, elements: known, plugins };
}
