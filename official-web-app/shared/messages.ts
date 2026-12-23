// What the session program and an open page say to each other over the WebSocket, for both sides. During an update a page is of the version
// before, or the one before that. So a type and its fields never change their meaning, new ones are only added, and a page passes over what
// it does not know. test/plain/messages.test.ts holds each message word for word.

/** The first message after a WebSocket has opened. */
export type Welcome = {
  type: "welcome";
  /** The app's version (version.ts). */
  version: string;
  /** The mark of the account that the WebSocket belongs to (mark.ts). */
  account: string;
};

export type Message = Welcome;

export const writeMessage = (message: Message): string => JSON.stringify(message);

/** The message that this is, or nothing for one that this version does not know, and for what is no message at all. */
export function readMessage(data: unknown): Message | undefined {
  if (typeof data !== "string") return undefined;
  let read: Partial<Record<string, unknown>> | null;
  try {
    read = JSON.parse(data);
  } catch {
    return undefined;
  }
  const { type, version, account } = read ?? {};
  return type === "welcome" && typeof version === "string" && typeof account === "string" ? { type, version, account } : undefined;
}
