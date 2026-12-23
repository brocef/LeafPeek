// A browser of a test, made of plain requests: it keeps cookies, does not follow redirects, and checks what must be true of
// every answer of every route: the cookies' names and marks (the spec's criterion 4), and that nothing is kept (criterion 12).
import { expect } from "vitest";
import { readNews, type News } from "../shared/news.ts";
import { policyFor } from "../shared/policy.ts";
import type { MadeUpDiscord } from "./discord.ts";
import { GOOD } from "./settings.ts";

const PAGE_HEADERS = {
  "permissions-policy": "display-capture=(self), camera=(), microphone=(), geolocation=()",
  "referrer-policy": "same-origin",
  "x-content-type-options": "nosniff",
};

/** The policy of an answer with its random text replaced, which must be another one each time. */
const policies = new Set<string>();
function policyWithoutRandom(response: Response): string {
  const policy = response.headers.get("content-security-policy") ?? "";
  expect(policies.has(policy), `a policy came twice: ${policy}`).toBe(false);
  policies.add(policy);
  return policy.replace(/'nonce-[A-Za-z0-9+/]{24}'/, "'nonce-once'");
}

const ENTITIES: Record<string, string> = { "&#x27;": "'", "&quot;": '"', "&lt;": "<", "&gt;": ">", "&amp;": "&" };

/** `Cookie` headers that no browser would send for a cookie this host set, made of the name and value of a good one. A neighbouring
 * host can set a cookie for the parent domain; a browser refuses it only when its name begins with __Host- exactly. */
export const PLANTED: [string, (cookie: string) => string][] = [
  ["behind the byte A0", (cookie) => `other=1; \xA0${cookie}`],
  ["behind the byte A0, first in the header", (cookie) => `\xA0${cookie}; other=1`],
  ["behind a space and the byte A0", (cookie) => `other=1;  \xA0 ${cookie}`],
  ["behind a tab", (cookie) => `other=1; \t${cookie}`],
  ["behind the mark that begins some texts", (cookie) => `other=1; \xEF\xBB\xBF${cookie}`],
  ["behind an equals sign", (cookie) => `other=1; =${cookie}`],
  ["in small letters", (cookie) => `other=1; ${cookie.replace("__Host-", "__host-")}`],
  ["in capitals", (cookie) => `other=1; ${cookie.replace("__Host-", "__HOST-")}`],
  ["twice", (cookie) => `${cookie}; ${cookie}`],
];

export type Answer = {
  status: number; to: string | null; cookies: string[]; html: string; text: string;
  /** The news that the answer holds in its header; undefined without any. */
  news: News | undefined;
};
/** The mark of the account that this page was drawn for, which it sends along when the player signs out. */
export const markOn = ({ html }: Answer): string | undefined => html.match(/\\"mark\\":\\"([\w-]{22})\\"/)?.[1];
/** The name of the player that LeafPeek's interface on this page says is signed in; undefined without the interface. */
export const nameOn = ({ text }: Answer): string | undefined => text.match(/Signed in as\n+([^\n]+)/)?.[1];

/** The value of a cookie as the server reads it. Some tests set one that is no text. */
function decode(value: string): string {
  try {
    return decodeURIComponent(value);
  } catch {
    return "";
  }
}

type Request = { method?: string; origin?: string | null; headers?: Record<string, string>; body?: string };

/** What a browser with this visitor's cookies sends as its `Cookie`. */
export const cookieOf = ({ cookies }: Visitor) => [...cookies].map(([name, value]) => `${name}=${value}`).join("; ");

export class Visitor {
  /** The value of every cookie that any visitor got, and the token in it: none may be in a log. */
  static readonly secrets = new Set<string>();
  readonly cookies = new Map<string, string>();
  readonly #address: string;
  readonly #origin: string;
  readonly #send: typeof fetch;
  readonly #development: boolean;

  /** @param address where Next.js listens; the server's public address, `origin`, is another
   * @param send sends the requests; fetch, unless they need another way
   * @param development whether `npm run dev` answers, whose pages have a wider policy */
  constructor(address: string, origin: string = GOOD.LEAFPEEK_ADDRESS, send: typeof fetch = fetch, development = false) {
    this.#address = address;
    this.#origin = origin;
    this.#send = send;
    this.#development = development;
  }

  async go(path: string, { method = "GET", origin = method === "GET" ? null : this.#origin, headers = {}, body }: Request = {}): Promise<Answer> {
    const cookie = cookieOf(this);
    const response = await this.#send(this.#address + path, {
      method, body, redirect: "manual",
      headers: { "user-agent": "MARKER-browser", ...(cookie && { cookie }), ...(origin !== null && { origin }), ...headers },
    });
    const cookies = response.headers.getSetCookie();
    for (const line of cookies) this.#keep(line);
    expect(response.headers.get("cache-control"), path).toContain("no-store");
    expect(Object.fromEntries(Object.keys(PAGE_HEADERS).map((name) => [name, response.headers.get(name)])), path).toEqual(PAGE_HEADERS);
    expect(policyWithoutRandom(response), path).toBe(policyFor("once", this.#development));
    const html = await response.text();
    // No answer holds the token of a session but the session's own cookie.
    const told = html + [...response.headers].filter(([name]) => name !== "set-cookie").join("\n");
    const [token] = decode(this.cookies.get("__Host-leafpeek.session_token") ?? "").split(".");
    if (token) expect(told.includes(token), `the answer of ${path} holds the session's token`).toBe(false);
    const text = html.replace(/<(script|style)[\s\S]*?<\/\1>/g, "").replace(/<[^>]*>/g, "\n").replace(/&(#x27|quot|lt|gt|amp);/g, (entity) => ENTITIES[entity]!);
    return { status: response.status, to: response.headers.get("location"), cookies, html, text, news: readNews(response) };
  }

  #keep(line: string): void {
    const [, name, value, marks] = line.match(/^([^=]+)=([^;]*)(.*)$/)!;
    expect(name).toMatch(/^__Host-leafpeek\./);
    expect(marks!.split("; ").slice(1).filter((mark) => !/^Max-Age=\d+$/.test(mark)).sort(), line).toEqual(["HttpOnly", "Path=/", "SameSite=Lax", "Secure"]);
    if (/Max-Age=0\b/.test(marks!)) return void this.cookies.delete(name!);
    this.cookies.set(name!, value!);
    Visitor.secrets.add(value!).add(decodeURIComponent(value!).split(".")[0]!);
  }

  /** Presses a button of the profile, on a page that is open: its form holds the mark of the page's account.
   * @param mark that of another page, or null for a form without one; else that of the page this visitor gets now */
  async signOut(path: "/sign-out" | "/sign-out/everywhere" = "/sign-out", mark?: string | null): Promise<Answer> {
    const sent = mark === undefined ? markOn(await this.go("/")) ?? "" : mark;
    return this.go(path, { method: "POST", headers: { "content-type": "application/x-www-form-urlencoded" }, body: String(new URLSearchParams(sent === null ? {} : { account: sent })) });
  }

  /** Presses the button; gives the address at Discord that the browser is sent to. */
  async start(): Promise<string> {
    const { status, to } = await this.go("/sign-in/start", { method: "POST" });
    expect(status).toBe(303);
    expect(to).toMatch(/^https:\/\/discord\.com\//);
    return to!;
  }

  /** Signs in as the made-up Discord's player of the moment. */
  async signIn(discord: MadeUpDiscord): Promise<void> {
    const { to } = await this.go(discord.agree(await this.start()));
    expect(to).toBe("/");
  }
}
