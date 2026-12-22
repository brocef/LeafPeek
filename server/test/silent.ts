// A stand-in between a program and Postgres. It passes every byte until the test tells it to be silent or to stop.
import { once } from "node:events";
import { connect, createServer, type AddressInfo, type Socket } from "node:net";

export class Silent {
  /** The database's address, through this stand-in. */
  address = "";
  #silent = false;
  #port = 0;
  #pairs = new Set<[Socket, Socket]>();
  readonly #server = createServer((program) => {
    const postgres = connect(this.#port, "127.0.0.1");
    const pair: [Socket, Socket] = [program, postgres];
    this.#pairs.add(pair);
    program.pipe(postgres);
    postgres.pipe(program);
    for (const socket of pair) {
      socket.on("error", () => undefined).on("close", () => {
        this.#pairs.delete(pair);
        for (const other of pair) other.destroy();
      });
    }
    if (this.#silent) this.#hold(pair);
  });

  static async before(address: string): Promise<Silent> {
    const silent = new Silent();
    const url = new URL(address);
    silent.#port = Number(url.port);
    await silent.start();
    url.port = String((silent.#server.address() as AddressInfo).port);
    silent.address = url.href;
    return silent;
  }

  #hold([program, postgres]: [Socket, Socket]): void {
    program.unpipe(postgres).pause();
    postgres.unpipe(program).pause();
  }

  /** From now on no byte passes, on the connections there are and on new ones. All stay open. */
  silence(): void {
    this.#silent = true;
    for (const pair of this.#pairs) this.#hold(pair);
  }

  /** Bytes pass again, those that waited too. With `forget`, the connections there were stay silent for ever. */
  speak({ forget = false } = {}): void {
    this.#silent = false;
    if (forget) return;
    for (const [program, postgres] of this.#pairs) {
      program.pipe(postgres);
      postgres.pipe(program);
    }
  }

  /** Waits for the next bytes from Postgres. While nothing but the look asks, they are its answer. */
  async nextAnswer(): Promise<void> {
    const heard = new AbortController();
    await Promise.race([...this.#pairs].map(([, postgres]) => once(postgres, "data", { signal: heard.signal }))).finally(() => heard.abort());
  }

  /** Throws away the next bytes from Postgres, and passes everything after them. Resolves once it has. */
  async swallow(): Promise<void> {
    const pairs = [...this.#pairs];
    for (const [program, postgres] of pairs) postgres.unpipe(program);
    const swallowed = this.nextAnswer();
    for (const [, postgres] of pairs) postgres.resume();
    await swallowed;
    for (const [program, postgres] of pairs) postgres.pipe(program);
  }

  /** As when Postgres has stopped: every connection is cut, and a new one is refused. */
  async stop(): Promise<void> {
    const closed = once(this.#server, "close");
    this.#server.close();
    for (const pair of this.#pairs) for (const socket of pair) socket.destroy();
    await closed;
  }

  async start(): Promise<void> {
    this.#server.listen(this.address ? Number(new URL(this.address).port) : 0, "127.0.0.1");
    await once(this.#server, "listening");
  }

  async [Symbol.asyncDispose](): Promise<void> {
    if (this.#server.listening) await this.stop();
  }
}
