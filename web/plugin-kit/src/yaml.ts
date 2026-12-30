// Reads the YAML of a manifest, for the function for tests: names with values, lists, texts, numbers, true and false, both by lines and in brackets.
//
// LeafPeek alone decides what a manifest says, and reads all of YAML (rust/yaml). What is not known here is an error with its line, and never a guess.

type Yaml = string | number | boolean | null | Yaml[] | { [name: string]: Yaml };

class Lines {
  readonly #lines: { number: number; indent: number; text: string }[];
  #at = 0;

  constructor(text: string) {
    this.#lines = text.split(/\r?\n/).map((line, at) => ({ number: at + 1, indent: line.search(/\S|$/), text: line.trim() }));
  }

  /** The next line that says something. */
  next(): { number: number; indent: number; text: string } | undefined {
    while (this.#at < this.#lines.length && /^(#|$)/.test(this.#lines[this.#at].text)) this.#at += 1;
    return this.#lines[this.#at];
  }

  take(): void {
    this.#at += 1;
  }

  /** The rest of a value that goes on in lines further to the right. `whole`: also lines that begin with # or are empty. */
  *further(than: number, whole = false): Generator<string> {
    for (;;) {
      const line = whole ? this.#lines[this.#at] : this.next();
      if (!line || (line.text !== "" && line.indent <= than)) return;
      this.take();
      yield line.text;
    }
  }
}

const fail = (number: number, what: string): Error => new Error(`line ${number} of the manifest: ${what}. The kit's function for tests reads only plain YAML; LeafPeek itself may read it`);

/** What YAML 1.1, by which LeafPeek reads, takes for a number in base 2, 8, 16 or 60, one with an exponent or with _, or a date. */
const UNUSUAL = /^[-+]?(0b[01_]+|0x[\da-f_]+|0[\d_]+|\d[\d_]*(:[0-5]?\d)+(\.[\d_]*)?|\d+_[\d_]*(\.[\d_]*)?|(\d[\d_]*\.?[\d_]*|\.\d[\d_]*)e[-+]?\d+|\d+\.\d*_[\d_]*|\.(inf|nan))$|^[-+]\.\d|^\d{4}-\d\d?-\d\d?(t|\s+\d|$)/i;

function plainWord(word: string, number: number): Yaml {
  if (/^(~|null)?$/i.test(word)) return null;
  if (/^(true|yes|on)$/i.test(word)) return true;
  if (/^(false|no|off)$/i.test(word)) return false;
  if (UNUSUAL.test(word)) throw fail(number, "such a number or date is not known here. Write a text in quotes, and a number with plain digits");
  return /^([-+]?\d+\.?\d*|\.\d+)$/.test(word) ? Number(word) : word;
}

/** What stands in brackets, in quotes, or as a word, from this place of the text on; and where it ends. */
function flow(text: string, from: number, number: number, inside: boolean): [Yaml, number] {
  let at = from;
  const space = (): void => { while (text[at] === " " || text[at] === "\t") at += 1; };
  space();
  const open = text[at];
  if (open === '"' || open === "'") {
    const found = (open === '"' ? /"((?:[^"\\]|\\.)*)"/y : /'((?:[^']|'')*)'/y);
    found.lastIndex = at;
    const quoted = found.exec(text);
    if (!quoted) throw fail(number, "a quote is not closed");
    if (open === "'") return [quoted[1].replaceAll("''", "'"), found.lastIndex];
    try {
      return [JSON.parse(quoted[0]) as string, found.lastIndex];
    } catch {
      throw fail(number, "a sign after a \\ is not known here");
    }
  }
  if (open === "[" || open === "{") {
    const close = open === "[" ? "]" : "}";
    const [entries, fields]: [Yaml[], Record<string, Yaml>] = [[], {}];
    at += 1;
    for (;;) {
      space();
      if (at >= text.length) throw fail(number, `a ${open} is not closed`);
      if (text[at] === close) return [open === "[" ? entries : fields, at + 1];
      let one: Yaml;
      [one, at] = flow(text, at, number, true);
      space();
      if (open === "{") {
        if (text[at] !== ":") throw fail(number, "a name in { } has no value");
        [fields[String(one)], at] = flow(text, at + 1, number, true);
        space();
      } else entries.push(one);
      if (text[at] === ",") at += 1;
      else if (text[at] !== close) throw fail(number, `a comma or ${close} is missing`);
    }
  }
  if (/[&*!|>%@`]/.test(open ?? "")) throw fail(number, `a value that begins with ${open} is not known here`);
  const word = (inside ? /(?:[^,[\]{}:#]|:(?![\s,\]}]|$)|(?<!\s)#)*/y : /(?:[^#]|(?<!\s)#)*/y);
  word.lastIndex = at;
  const found = word.exec(text)?.[0] ?? "";
  if (!inside && /:(\s|$)/.test(found)) throw fail(number, "a second name with a colon stands in its value, or in a line below that begins too far to the right");
  return [plainWord(found.trim(), number), at + found.length];
}

function value(text: string, number: number): Yaml {
  const [found, end] = flow(text, 0, number, false);
  if (!/^\s*(#.*)?$/.test(text.slice(end))) throw fail(number, "something stands after the value");
  return found;
}

const NAME = /^("(?:[^"\\]|\\.)*"|'(?:[^']|'')*'|[^\s"'[\]{},#&*!|>%@`-][^:#]*?)\s*:(?:\s+(.*))?$/;

function block(lines: Lines, indent: number): Yaml {
  const [entries, fields]: [Yaml[], Record<string, Yaml>] = [[], {}];
  const isList = /^-(\s|$)/.test(lines.next()?.text ?? "");
  for (let line = lines.next(); line && line.indent >= indent; line = lines.next()) {
    const { number, text } = line;
    if (isList && line.indent === indent && !/^-(\s|$)/.test(text)) break; // the next name, below a list that stands as far left as its own
    if (line.indent !== indent || /^-(\s|$)/.test(text) !== isList) throw fail(number, "it does not stand under the lines before it");
    lines.take();
    if (isList) {
      if (NAME.test(text.slice(1).trim())) throw fail(number, "a name in an entry of a list is not known here");
      entries.push(value(text.slice(1), number));
      continue;
    }
    const [, name, rest = ""] = NAME.exec(text) ?? [];
    if (name === undefined) throw fail(number, "it has no name with a colon after it");
    const key = String(value(name, number));
    if (Object.hasOwn(fields, key)) throw fail(number, "its name stands there twice");
    const long = /^[|>][-+]?\s*(#.*)?$/.test(rest);
    const next = lines.next();
    if (long) fields[key] = [...lines.further(indent, true)].join(rest[0] === "|" ? "\n" : " ").trimEnd();
    else if (/^(#.*)?$/.test(rest)) fields[key] = next && (next.indent > indent || (next.indent === indent && /^-(\s|$)/.test(next.text))) ? block(lines, next.indent) : null;
    else fields[key] = value([rest, ...lines.further(indent)].join(" "), number);
  }
  return isList ? entries : fields;
}

/** The names and values of a manifest. */
export function readYaml(text: string): { [name: string]: Yaml } {
  const lines = new Lines(text);
  const first = lines.next();
  const found = first ? block(lines, first.indent) : null;
  if (typeof found !== "object" || found === null || Array.isArray(found)) throw new Error("the manifest: it is no list of names and values");
  return found;
}
