// A browser of a test, made of plain requests: it keeps cookies, does not follow redirects, and checks what must be true of
// every answer of every route: the cookies' names and marks, that nothing is kept, and that no token is anywhere but in the cookies.
import { createChunks, stringFromBase64URL, stringToBase64URL } from "@supabase/ssr";
import { expect } from "vitest";
import { readNews, type News } from "../shared/news.ts";
import { policyFor } from "../shared/policy.ts";
import type { MadeUpDiscord } from "./discord.ts";
import { GOOD } from "./settings.ts";

const PAGE_HEADERS = {
  "permissions-policy": "display-capture=(self), camera=(), microphone=(), geolocation=(), loopback-network=(self), local-network=()",
  "cross-origin-opener-policy": "same-origin",
  "referrer-policy": "same-origin",
  "x-content-type-options": "nosniff",
};

/** The policy of an answer with its random text replaced, which must be another one each time, and without the address of a
 * sign-in program on this computer: in Docker there is none in it (test/plain/policy.test.ts). Nor with the frame for plugins, which only a site with a reader has: the one file, and nothing else. */
const policies = new Set<string>();
function policyWithoutRandom(response: Response): string {
  const policy = response.headers.get("content-security-policy") ?? "";
  expect(policies.has(policy), `a policy came twice: ${policy}`).toBe(false);
  policies.add(policy);
  return policy.replace(/'nonce-[A-Za-z0-9+/]{24}'/, "'nonce-once'").replace(/ http:\/\/localhost:\d+$/, "")
    .replace(/ frame-src [\w.:-]+\/reader\/[\w.-]+\/plugin-frame\.html;/, "");
}

const ENTITIES: Record<string, string> = { "&#x27;": "'", "&quot;": '"', "&lt;": "<", "&gt;": ">", "&amp;": "&" };

export type Answer = {
  status: number; to: string | null; cookies: string[]; html: string; text: string;
  /** The news that the answer holds in its header; undefined without any. */
  news: News | undefined;
};
/** The id of the account that this page was drawn for, which it sends along when the player signs out. */
export const accountOn = ({ html }: Answer): string | undefined => html.match(/\\"account\\":\\"([0-9a-f-]{36})\\"/)?.[1];
/** The part of a browser's storage that this page was given for its account. */
export const partOn = ({ html }: Answer): string | undefined => html.match(/\\"part\\":\\"([\w-]{22})\\"/)?.[1];
/** The name of the player that LeafPeek's interface on this page says is signed in; undefined without the interface. */
export const nameOn = ({ text }: Answer): string | undefined => text.match(/Signed in as\n+([^\n]+)/)?.[1];

/** Every name that a cookie of ours may have: the sign-in, which a long one holds in several, whose names end in .0, .1 and so on; which one counts; and an attempt that is under way. */
const NAMES = /^__Host-leafpeek(-in1-[0-9a-f]{32}(\.\d)?|-now1|(-flow-[\w-]+|-flows)?-code-verifier|(\.\d)?)$/;
type Session = { access_token: string; refresh_token: string; expires_at: number; user: { id: string } };

type Request = { method?: string; origin?: string | null; headers?: Record<string, string>; body?: string };

/** What is left in a browser after a sign-out: the text of a sign-in that is gone. */
export const ONLY_NOW = ["__Host-leafpeek-now1"];

/** What a browser with this visitor's cookies sends as its `Cookie`. */
export const cookieOf = ({ cookies }: Visitor) => [...cookies].map(([name, value]) => `${name}=${value}`).join("; ");

export class Visitor {
  /** The value of every cookie that any visitor got, and what it holds of the player: none may be in a log. */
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
    const told = html + [...response.headers].filter(([name]) => name !== "set-cookie").join("\n");
    const { session } = this;
    if (session) {
      for (const secret of [session.access_token, session.refresh_token]) expect(told.includes(secret), `the answer of ${path} holds a token`).toBe(false);
      for (const secret of [session.access_token, session.refresh_token, session.user.id]) Visitor.secrets.add(secret);
    }
    const text = html.replace(/<(script|style)[\s\S]*?<\/\1>/g, "").replace(/<[^>]*>/g, "\n").replace(/&(#x27|quot|lt|gt|amp);/g, (entity) => ENTITIES[entity]!);
    return { status: response.status, to: response.headers.get("location"), cookies, html, text, news: readNews(response) };
  }

  #keep(line: string): void {
    const [, name, value, marks] = line.match(/^([^=]+)=([^;]*)(.*)$/)!;
    const isCleared = /Max-Age=0\b/.test(marks!);
    expect(isCleared ? name!.replace(/-(now|in)\d+/, "-$11") : name).toMatch(NAMES); // those of another number are only ever cleared
    expect(marks!.split("; ").slice(1).filter((mark) => !/^Max-Age=\d+$/.test(mark)).sort(), line).toEqual(["HttpOnly", "Path=/", "SameSite=Lax", "Secure"]);
    if (isCleared) return void this.cookies.delete(name!);
    this.cookies.set(name!, value!);
    Visitor.secrets.add(value!);
  }

  /** The name of the cookies of the sign-in that counts. */
  get sessionName(): string {
    const now = this.cookies.get("__Host-leafpeek-now1");
    return now === undefined ? "__Host-leafpeek" : `__Host-leafpeek-in1-${now}`;
  }
  /** The names of all of them that are there. */
  get sessionNames(): string[] {
    const { sessionName } = this;
    return [...this.cookies.keys()].filter((name) => name === sessionName || /^\.\d$/.test(name.replace(sessionName, "")));
  }

  /** The names of all cookies that are there. */
  get names(): string[] {
    return [...this.cookies.keys()].sort();
  }

  /** What the sign-in's cookie holds; undefined without one, or when it is none. */
  get session(): Session | undefined {
    const value = this.sessionNames.sort().map((name) => this.cookies.get(name)).join("");
    try {
      return JSON.parse(stringFromBase64URL(value.replace(/^base64-/, "")));
    } catch {
      return undefined;
    }
  }

  /** Puts another in its place, or none. */
  set session(session: Session | undefined) {
    for (const name of this.sessionNames) this.cookies.delete(name);
    if (session) for (const { name, value } of createChunks(this.sessionName, `base64-${stringToBase64URL(JSON.stringify(session))}`)) this.cookies.set(name, value);
  }

  /** As when an hour has passed: the pass counts no more, and has to be renewed. */
  expire(): void {
    this.session = { ...this.session!, expires_at: 1000 };
  }

  /** Presses a button of the profile, on a page that is open: its form names the page's account.
   * @param account that of another page, or null for a form without one; else that of the page this visitor gets now */
  async signOut(path: "/sign-out" | "/sign-out/everywhere" = "/sign-out", account?: string | null): Promise<Answer> {
    const sent = account === undefined ? accountOn(await this.go("/")) ?? "" : account;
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
    const { to } = await this.go(await discord.agree(await this.start()));
    expect(to).toBe("/");
  }
}
