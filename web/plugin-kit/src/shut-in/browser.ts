// The little of a browser that LeafPeek's own scripts in a plugin's frame use. The kit is checked without the browser's types, so that no plugin rests on them.

export interface Heard {
  data: unknown;
  ports: readonly unknown[];
}

/** An end of a channel, a worker seen from outside, or a worker's own scope. */
export interface Port {
  onmessage: ((event: Heard) => void) | null;
  onmessageerror: ((event: unknown) => void) | null;
  postMessage(message: unknown, handedOver?: readonly unknown[]): void;
}

export interface Mishap {
  preventDefault(): void;
  /** Of an error that nobody caught. */
  error?: unknown;
  message?: string;
  /** Of a promise that nobody caught. */
  reason?: unknown;
}

export interface MadeWorker extends Port {
  onerror: ((event: Mishap) => void) | null;
  terminate(): void;
}

export interface Browser {
  Worker: new (address: string, options?: { name: string }) => MadeWorker;
  Blob: new (parts: (string | ArrayBuffer)[], options?: { type: string }) => object;
  URL: { createObjectURL(blob: object): string; revokeObjectURL(address: string): void };
  performance: { now(): number };
  setTimeout(does: () => void, milliseconds: number): number;
}

/** A script that is there as text or its bytes, as a worker. An ordinary one: Chromium starts no worker of the kind "module" from such text inside the frame. */
export const workerFrom = ({ Worker, Blob, URL }: Browser, script: string | ArrayBuffer, name: string): MadeWorker => new Worker(URL.createObjectURL(new Blob([script], { type: "text/javascript" })), { name });
