// The checksum of a version of an agreement: over the words that a player can read, and nothing of how they look (docs/design.md, "Agreeing to the terms").
import { createHash } from "node:crypto";
import { createElement, Fragment, type ReactNode } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import type { Given, Texts } from "../app/Agreement.tsx";
import type { Entry } from "../shared/agreement.ts";

/** Words that stand in the place of what comes from outside. They are the same for ever, since every checksum holds them. */
const FIXED: Given = { contact: "[whom to write to]", dataHere: createElement("p", null, "[what this browser keeps, and the button that deletes it]") };

/** Each of these is a line of its own, or only holds such ones. */
const BLOCKS = new Set(["h1", "h2", "h3", "h4", "p", "ul", "li", "div", "section", "table", "thead", "tbody", "tr", "th", "td", "noscript"]);
const INLINE = new Set(["b", "strong", "i", "em", "code", "span"]);

const plain = (text: string) => text.replace(/&(amp|lt|gt|quot|#x27);/g, (_, name: string) => ({ amp: "&", lt: "<", gt: ">", quot: '"', "#x27": "'" })[name]!);

/** The text of this page part, a line for each block, in order. It refuses a tag that it does not know: `<ol>` would draw numbers, and `<img>` a picture, of which nothing would be counted. */
export function linesOf(drawn: ReactNode): string[] {
  let text = "";
  const links: string[] = [];
  for (const [, tag, words] of renderToStaticMarkup(createElement(Fragment, null, drawn)).matchAll(/<([^>]*)>|([^<]+)/g)) {
    if (words !== undefined) {
      text += plain(words).replace(/\s+/g, " "); // also spaces that do not break
      continue;
    }
    const [, end, name] = tag!.match(/^(\/?)([a-z0-9]+)/)!;
    if (name === "br") text += " ";
    else if (name === "a" && end) text += ` <${links.pop()}>`;
    else if (name === "a") links.push(plain(tag!.match(/ href="([^"]*)"/)?.[1] ?? ""));
    else if (BLOCKS.has(name!)) text += "\n";
    else if (!INLINE.has(name!)) throw new Error(`An agreement may not hold <${name}>: what it draws would not be in the checksum.`);
  }
  return text.split("\n").map((line) => line.replace(/ +/g, " ").trim()).filter((line) => line !== "");
}

export function checksumOf({ number, box }: Entry, title: string, write: Texts[number]): string {
  const { above, parts } = write(FIXED);
  const lines = [String(number), box, title, ...linesOf([above, ...parts.map(({ title, body }) => [createElement("h2", null, title), body])].map((part, at) => createElement(Fragment, { key: at }, part)))];
  return createHash("sha256").update(lines.join("\n"), "utf8").digest("hex");
}

/** What does not fit between the entries and the texts, each as a sentence. */
export function whatIsWrong(entries: readonly Entry[], title: string, texts: Texts): string[] {
  const numbers = entries.map(({ number }) => number);
  return [
    ...Object.keys(texts).map(Number).filter((number) => !numbers.includes(number)).map((number) => `${title} ${number} has a text and no entry in shared/agreement.ts.`),
    ...numbers.flatMap((number, at) => (at > 0 && number !== numbers[at - 1]! + 1 ? [`${title}: ${number} does not follow ${numbers[at - 1]}.`] : [])),
    ...entries.flatMap((entry): string[] => {
      const { number, box, checksum } = entry;
      const write = texts[number];
      if (!write) return [`${title} ${number} has no text.`];
      if (!box.includes(title)) return [`The box of ${title} ${number} does not hold the title, on which the link stands.`];
      if (number === 0) return checksum === undefined ? [] : [`${title} 0 may change freely, so it has no checksum.`];
      const right = checksumOf(entry, title, write);
      return checksum === right ? [] : [`${title} ${number} has the checksum ${right}, and shared/agreement.ts says ${checksum}. If this number was online with the agreement on, its words may not change: give the new words another number.`];
    }),
  ];
}
