// A Connection whose snapshot a test sets, and whose send records each message and answers as the test says.
import { act } from "@testing-library/react";
import type { Connection, SendAnswer, Snapshot } from "../../src/connection/connection.js";

export class FakeConnection implements Connection {
  snapshot: Snapshot;
  readonly sent: Record<string, unknown>[] = [];
  /** What `send` answers each message. */
  answer: (message: Record<string, unknown>) => SendAnswer | Promise<SendAnswer> = () => ({ taken: true });
  private readonly listeners = new Set<() => void>();

  constructor(view: unknown = null, state: Snapshot["state"] = view === null ? "connecting" : "connected", failures = 0) {
    this.snapshot = { view, state, failures };
  }

  current(): Snapshot {
    return this.snapshot;
  }

  subscribe(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  send(message: unknown): Promise<SendAnswer> {
    this.sent.push(message as Record<string, unknown>);
    return Promise.resolve(this.answer(message as Record<string, unknown>));
  }

  close(): void {
    this.listeners.clear();
  }

  /** A new snapshot, drawn by React before it returns. */
  set(view: unknown, state: Snapshot["state"] = "connected", failures = 0): void {
    act(() => {
      this.snapshot = { view, state, failures };
      for (const listener of [...this.listeners]) listener();
    });
  }
}
