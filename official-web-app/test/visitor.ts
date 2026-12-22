// A browser of a test, made of plain requests: it keeps cookies, does not follow redirects, and checks what must be true of
// every answer of every route: the cookies' names and marks (the spec's criterion 4), and that nothing is kept (criterion 12).
import { expect } from "vitest";
import type { MadeUpDiscord } from "./discord.ts";
import { GOOD } from "./settings.ts";

const PAGE_HEADERS = {
  "content-security-policy": "frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self' https://discord.com",
  "referrer-policy": "same-origin",
  "x-content-type-options": "nosniff",
};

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

export type Answer = { status: number; to: string | null; cookies: string[]; html: string; text: string };
/** The name of the player that LeafPeek's interface on this page says is signed in; undefined without the interface. */
export const nameOn = ({ text }: Answer): string | undefined => text.match(/Signed in as\n+([^\n]+)/)?.[1];

type Request = { method?: string; origin?: string | null; headers?: Record<string, string>; body?: string };

export class Visitor {
  /** The value of every cookie that any visitor got, and the token in it: none may be in a log. */
  static readonly secrets = new Set<string>();
  readonly cookies = new Map<string, string>();
  readonly #address: string;
  readonly #origin: string;
  readonly #send: typeof fetch;

  /** @param address where Next.js listens; the server's public address, `origin`, is another
   * @param send sends the requests; fetch, unless they need another way */
  constructor(address: string, origin: string = GOOD.LEAFPEEK_ADDRESS, send: typeof fetch = fetch) {
    this.#address = address;
    this.#origin = origin;
    this.#send = send;
  }

  async go(path: string, { method = "GET", origin = method === "GET" ? null : this.#origin, headers = {}, body }: Request = {}): Promise<Answer> {
    const cookie = [...this.cookies].map(([name, value]) => `${name}=${value}`).join("; ");
    const response = await this.#send(this.#address + path, {
      method, body, redirect: "manual",
      headers: { "user-agent": "MARKER-browser", ...(cookie && { cookie }), ...(origin !== null && { origin }), ...headers },
    });
    const cookies = response.headers.getSetCookie();
    for (const line of cookies) this.#keep(line);
    expect(response.headers.get("cache-control"), path).toContain("no-store");
    expect(Object.fromEntries(Object.keys(PAGE_HEADERS).map((name) => [name, response.headers.get(name)])), path).toEqual(PAGE_HEADERS);
    const html = await response.text();
    const text = html.replace(/<(script|style)[\s\S]*?<\/\1>/g, "").replace(/<[^>]*>/g, "\n").replace(/&(#x27|quot|lt|gt|amp);/g, (entity) => ENTITIES[entity]!);
    return { status: response.status, to: response.headers.get("location"), cookies, html, text };
  }

  #keep(line: string): void {
    const [, name, value, marks] = line.match(/^([^=]+)=([^;]*)(.*)$/)!;
    expect(name).toMatch(/^__Host-leafpeek\./);
    expect(marks!.split("; ").slice(1).filter((mark) => !/^Max-Age=\d+$/.test(mark)).sort(), line).toEqual(["HttpOnly", "Path=/", "SameSite=Lax", "Secure"]);
    if (/Max-Age=0\b/.test(marks!)) return void this.cookies.delete(name!);
    this.cookies.set(name!, value!);
    Visitor.secrets.add(value!).add(decodeURIComponent(value!).split(".")[0]!);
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
