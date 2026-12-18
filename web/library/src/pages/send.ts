// The shell's send: what a page sends goes to the connection, and the host's answer goes back to whoever asked (a settings
// field shows it). The parts take a send that answers nothing.
import type { Connection, SendAnswer } from "../connection/connection.js";
import type { Send } from "../parts/context.js";

export type Sender = (message: Record<string, unknown>) => Promise<SendAnswer>;

export function senderOf(connection: Connection): Sender {
  return (message) => connection.send(message);
}

/** The parts' send, which does not wait for the answer. */
export function forParts(sender: Sender | null): Send | null {
  return sender ? (message) => void sender(message) : null;
}
