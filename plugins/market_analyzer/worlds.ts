// Which of the game's worlds a visit counts for. Each world has its own market, and a player cannot buy in another one. After rust/market/src/worlds.rs.
//
// A visit can lack its world: all those from before LeafPeek read it do, and those of a day on which LeafPeek was started after the game. Such a visit counts for the only world in which its seller was ever seen. Where the
// seller was seen in none, or in two, it stays unknown.
import { compareTexts } from "./ordered.js";

/** Worlds in the order of their letters' codes, each once. A list is never changed, so who was given one can keep it. */
export type Several = readonly string[];
const NONE: Several = [];

const withOne = (worlds: Several, world: string): Several => (worlds.includes(world) ? worlds : [...worlds, world].sort(compareTexts));

/** The world a visit counts for: its own, `server`, or else the only one of those in which its seller is `known`. null: nobody knows. */
export const countsFor = (server: string | null, known: Several): string | null => server ?? (known.length === 1 ? known[0]! : null);

/** In which worlds each seller was seen, from the visits that have one. */
export class Worlds {
  readonly #known = new Map<string, Several>();
  #last = 0;
  #newest: string | null = null;
  #every = NONE;

  /** @param visits each seller with a world, and the number of a visit of theirs in it, the last one at least */
  constructor(visits: Iterable<readonly [seller: string, server: string, number: number]> = []) {
    for (const [seller, server, number] of visits) this.add(seller, server, number);
  }

  /** The world of the last visit that has one, by its number. */
  get newest(): string | null { return this.#newest; }
  /** All worlds that a visit has. */
  get every(): Several { return this.#every; }

  add(seller: string, server: string, number: number): void {
    this.#known.set(seller, withOne(this.of(seller), server));
    this.#every = withOne(this.#every, server);
    if (number >= this.#last) [this.#last, this.#newest] = [number, server];
  }

  of(seller: string): Several { return this.#known.get(seller) ?? NONE; }

  /** Whether a visit counts for the prices of a world: it does too where its seller was never seen in a known one. No `world`: every visit does. */
  within(world: string | null, seller: string, server: string | null): boolean {
    const known = this.of(seller);
    return world === null || countsFor(server, known) === world || (server === null && known.length === 0);
  }
}
