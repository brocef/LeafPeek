// Reads the YAML of a manifest, for the function for tests: names with values, lists, texts, numbers, true and false, both by lines and in brackets.
//
// LeafPeek alone decides what a manifest says, and reads all of YAML (rust/yaml). What is not known here is an error with its line, and never a guess.

/** A whole number is a bigint, and one with a point is a number: LeafPeek refuses 1.0 where it asks for a whole one. */
type Yaml = string | bigint | number | boolean | null | Yaml[] | { [name: string]: Yaml };

interface Line {
  number: number;
  /** Spaces before its text. */
  indent: number;
  text: string;
  /** As it stands in the manifest. */
  whole: string;
}

class Lines {
  readonly #lines: Line[];
  #at = 0;

  constructor(text: string) {
    // Only spaces count as nothing. A tab does not, and other blank signs are letters like any other
    this.#lines = text.split(/\r?\n/).map((whole, at) => ({ number: at + 1, indent: whole.search(/[^ ]|$/), text: whole.replace(/^ +| +$/g, ""), whole }));
  }

  /** The next line that says something. */
  next(): Line | undefined {
    while (this.#at < this.#lines.length && /^(#|$)/.test(this.#lines[this.#at].text)) this.#at += 1;
    return this.#lines[this.#at];
  }

  take(): void {
    this.#at += 1;
  }

  /** The rest of a value that goes on in lines further to the right, with the empty lines and the comments among them. */
  further(than: number): string {
    const from = this.#at;
    while (this.#at < this.#lines.length && (/^(#|$)/.test(this.#lines[this.#at].text) || this.#lines[this.#at].indent > than)) this.#at += 1;
    return this.#lines.slice(from, this.#at).map(({ text }) => `\n${text}`).join("");
  }

  /** The text below a | or a >, which goes on in lines further to the right. */
  long(than: number, isFolded: boolean, hasEnd: boolean): string {
    const from = this.#at;
    while (this.#at < this.#lines.length && (this.#lines[this.#at].text === "" || this.#lines[this.#at].indent > than)) this.#at += 1;
    const lines = this.#lines.slice(from, this.#at);
    const [first] = lines;
    if (!lines.some(({ text }) => text !== "")) return "";
    const strange = lines.find(({ indent, text }) => indent > first.indent || (text !== "" && indent < first.indent) || (isFolded && text.startsWith("\t"))) ?? (first.text === "" ? first : undefined);
    if (strange) throw fail(strange.number, "the lines of a long text have to begin below each other, without an empty one before them");
    while (lines.at(-1)?.text === "") lines.pop();
    const text = lines.map(({ whole }) => whole.slice(first.indent)).join("\n");
    return (isFolded ? folded(text) : text) + (hasEnd && lines[lines.length - 1].number < this.#lines.length ? "\n" : "");
  }
}

/** One line break is a space, and each empty line is a line break. */
const folded = (text: string): string => text.replace(/\n+/g, (breaks) => (breaks.length === 1 ? " " : breaks.slice(1)));

const fail = (number: number, what: string): Error => new Error(`line ${number} of the manifest: ${what}. The kit's function for tests reads only plain YAML; LeafPeek itself may read it`);

const TAB = "a tab stands there. Write spaces";
/** What nobody sees and LeafPeek refuses, or takes for the end of a line. */
const UNSEEN = /[^\t\n\r\x20-\x7e\xa0-\ud7ff\ue000-\ufffd\u{10000}-\u{10ffff}]|\r(?!\n)|[\u2028\u2029]/u;

/** What YAML 1.1, by which LeafPeek reads, takes for a number in base 2, 8, 16 or 60, one with an exponent or with _, or a date. */
const UNUSUAL = /^[-+]?(0b[01_]+|0x[\da-f_]+|0[\d_]+|\d[\d_]*(:[0-5]?\d)+(\.[\d_]*)?|\d+_[\d_]*(\.[\d_]*)?|(\d[\d_]*\.?[\d_]*|\.\d[\d_]*)e[-+]?\d+|\d+\.\d*_[\d_]*|\.(inf|nan))$|^[-+]\.\d|^\d{4}-\d\d?-\d\d?(t|\s+\d|$)/i;

function plainWord(word: string, number: number): Yaml {
  if (/^(~|null|Null|NULL)?$/.test(word)) return null;
  if (/^(true|True|TRUE|yes|Yes|YES|on|On|ON)$/.test(word)) return true;
  if (/^(false|False|FALSE|no|No|NO|off|Off|OFF)$/.test(word)) return false;
  if (word === "=" || word === "<<") throw fail(number, `${word} has a meaning of its own in YAML. Write it in quotes`);
  if (UNUSUAL.test(word)) throw fail(number, "such a number or date is not known here. Write a text in quotes, and a number with plain digits");
  if (/^[-+]?\d+$/.test(word)) return BigInt(word.replace("+", ""));
  return /^([-+]?\d+\.\d*|\.\d+)$/.test(word) ? Number(word) : word;
}

/** Adds a name with its value. */
function put(fields: Map<string, Yaml>, name: string, its: Yaml, number: number): void {
  if (fields.has(name)) throw fail(number, "its name stands there twice");
  fields.set(name, its);
}

/** What stands in brackets, in quotes, or as a word, from this place of the text on; and where it ends. */
function flow(text: string, from: number, number: number, inside: boolean): [Yaml, number] {
  let at = from;
  const space = (): void => {
    for (;;) {
      if (text[at] === " " || text[at] === "\n") at += 1;
      else if (inside && text[at] === "#") at = text.indexOf("\n", at) + 1 || text.length;
      else return;
    }
  };
  const wrong = (what: string): Error => fail(number, text[at] === "\t" ? TAB : what);
  space();
  const open = text[at];
  if (open === '"' || open === "'") {
    const found = (open === '"' ? /"((?:[^"\\]|\\.)*)"/y : /'((?:[^']|'')*)'/y);
    found.lastIndex = at;
    const quoted = found.exec(text);
    if (!quoted) throw fail(number, "a quote is not closed");
    if (open === "'") return [folded(quoted[1]).replaceAll("''", "'"), found.lastIndex];
    // Half of a sign, which YAML does not put together, and a line that goes on without a space
    if (/\\u[dD][89a-fA-F]|\\\n/.test(quoted[1])) throw fail(number, "a sign after a \\ is not known here");
    try {
      return [JSON.parse(folded(quoted[0]).replaceAll("\n", "\\n")) as string, found.lastIndex];
    } catch {
      throw fail(number, quoted[1].includes("\t") ? TAB : "a sign after a \\ is not known here");
    }
  }
  if (open === "[" || open === "{") {
    const close = open === "[" ? "]" : "}";
    const [entries, fields] = [[] as Yaml[], new Map<string, Yaml>()];
    at += 1;
    for (;;) {
      space();
      if (at >= text.length) throw fail(number, `a ${open} is not closed`);
      if (text[at] === close) return [open === "[" ? entries : Object.fromEntries(fields), at + 1];
      let one: Yaml;
      [one, at] = flow(text, at, number, true);
      space();
      if (open === "{") {
        if (text[at] !== ":" || (typeof one === "object" && one !== null)) throw wrong("a name in { } has no value");
        let its: Yaml;
        [its, at] = flow(text, at + 1, number, true);
        put(fields, String(one), its, number);
        space();
      } else entries.push(one);
      if (text[at] === ",") at += 1;
      else if (text[at] !== close) throw wrong(`a comma or ${close} is missing`);
    }
  }
  if (/[&*!|>%@`]/.test(open ?? "") || (!inside && /[,\]}]/.test(open ?? ""))) throw fail(number, `a value that begins with ${open} is not known here`);
  if (/^[-?:](?=[ \n]|$)/.test(text.slice(at, at + 2)) || (inside && open === "?")) throw fail(number, `a value that begins with ${open} is not known here`);
  const word = (inside ? /(?:[^,[\]{}:#]|:(?![ \n,[\]{}]|$)|(?<![ \n])#)*/y : /(?:[^#]|(?<![ \n])#)*/y);
  word.lastIndex = at;
  const found = word.exec(text)?.[0] ?? "";
  if (found.includes("\t")) throw fail(number, TAB);
  if (!inside && /:([ \n]|$)/.test(found)) throw fail(number, "a second name with a colon stands in its value, or in a line below that begins too far to the right");
  return [plainWord(folded(found.replace(/[ \n]+$/, "")), number), at + found.length];
}

function value(text: string, number: number): Yaml {
  const [found, end] = flow(text, 0, number, false);
  const after = text.slice(end);
  if (!/^(?:[ \n]|#[^\n]*)*$/.test(after)) throw fail(number, /^[ \n]*\t/.test(after) ? TAB : "something stands after the value");
  return found;
}

const NAME = /^("(?:[^"\\]|\\.)*"|'(?:[^']|'')*'|[^\s"'[\]{},#&*!|>%@`?-][^:#]*?) *:(?: +(.*))?$/;

/** `isTop`: these are the manifest's own fields, of which YAML reads the name `on` as true. */
function block(lines: Lines, indent: number, isTop = false): Yaml {
  const [entries, fields] = [[] as Yaml[], new Map<string, Yaml>()];
  const isList = /^-( |$)/.test(lines.next()?.text ?? "");
  for (let line = lines.next(); line && line.indent >= indent; line = lines.next()) {
    const { number, text } = line;
    if (/^[^"'#]*\t/.test(text)) throw fail(number, TAB);
    if (isList && line.indent === indent && !/^-( |$)/.test(text)) break; // the next name, below a list that stands as far left as its own
    if (line.indent !== indent || /^-( |$)/.test(text) !== isList) throw fail(number, "it does not stand under the lines before it");
    lines.take();
    if (isList) {
      if (NAME.test(text.slice(1).trim())) throw fail(number, "a name in an entry of a list is not known here");
      entries.push(value(text.slice(1), number));
      continue;
    }
    const [, name, rest = ""] = NAME.exec(text) ?? [];
    if (name === undefined) throw fail(number, "it has no name with a colon after it");
    const read = value(name, number);
    const long = /^([|>])(-?) *(#.*)?$/.exec(rest);
    let its: Yaml = null;
    if (long) its = lines.long(indent, long[1] === ">", long[2] === "");
    else if (!/^(#.*)?$/.test(rest)) its = value(rest + lines.further(indent), number);
    else {
      const next = lines.next();
      if (next && (next.indent > indent || (next.indent === indent && /^-( |$)/.test(next.text)))) its = block(lines, next.indent);
    }
    put(fields, isTop && read === true ? "on" : String(read), its, number);
  }
  return isList ? entries : Object.fromEntries(fields);
}

/** The names and values of a manifest. */
export function readYaml(text: string): { [name: string]: Yaml } {
  const unseen = UNSEEN.exec(text);
  if (unseen) throw fail(text.slice(0, unseen.index).split("\n").length, `a sign that nobody sees is not known here, U+${(unseen[0].codePointAt(0) ?? 0).toString(16).toUpperCase().padStart(4, "0")}`);
  const lines = new Lines(text);
  const first = lines.next();
  const found = first ? block(lines, first.indent, true) : null;
  if (typeof found !== "object" || found === null || Array.isArray(found)) throw new Error("the manifest: it is no list of names and values");
  return found;
}
