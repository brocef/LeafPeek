// The lines of a plugin's log on their way out of its worker: a message for each, beside the drawings. They count among the plugin's messages, and a plugin that sends too many is ended. So that nobody is ended for writing a
// log, the kit keeps to a number of lines that leaves enough room for the drawings.
const [MOST, SECOND, LONGEST] = [100, 1000, 2000]; // the last in letters, as the reader's own log has it

export class Log {
  readonly #send: (line: string) => void;
  readonly #now: () => number;
  /** When each of the last lines was sent. */
  readonly #sent: number[] = [];
  /** What was written before the plugin was ready, when it may not send anything yet. */
  #early: string[] | null = [];
  #left = 0;

  constructor(send: (line: string) => void, now: () => number) {
    [this.#send, this.#now] = [send, now];
  }

  readonly write = (line: string): void => {
    const cut = line.slice(0, LONGEST);
    if (this.#early === null) this.#out(cut);
    else if (this.#early.length < MOST) this.#early.push(cut);
    else this.#left += 1;
  };

  /** The plugin is ready: what waited goes out. */
  begin(): void {
    const early = this.early(), left = this.#left;
    [this.#early, this.#left] = [null, 0];
    early.forEach(this.write);
    this.#left += left; // told after the lines that came before them
  }

  /** What still waits. */
  early(): string[] {
    return this.#early ?? [];
  }

  /** Says how many lines were left out, once there is room for a line again. */
  tellLeft(): void {
    if (this.#left === 0 || this.#early !== null || !this.#hasRoom()) return;
    const left = this.#left;
    this.#left = 0;
    this.#sent.push(this.#now());
    this.#send(`${left} more ${left === 1 ? "line was" : "lines were"} left out: LeafPeek takes ${MOST} in a second`);
  }

  #hasRoom(): boolean {
    const now = this.#now();
    while (this.#sent.length > 0 && this.#sent[0]! <= now - SECOND) this.#sent.shift();
    return this.#sent.length < MOST;
  }

  #out(line: string): void {
    this.tellLeft();
    if (this.#left > 0 || !this.#hasRoom()) {
      this.#left += 1;
      return;
    }
    this.#sent.push(this.#now());
    this.#send(line);
  }
}
