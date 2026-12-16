"use client";
// What every part of one plugin shares, so nested parts (a section's, a table row's detail) need no props passed down by hand.
import { createContext, useContext } from "react";

/** Sends a message (click, input, page) to the host. */
export type Send = (message: Record<string, unknown>) => void;

export interface PartsShared {
  /** The plugin whose parts these are; every message names it. */
  plugin: string;
  /** How to send, or null when nothing can be sent (the connection is lost): every control that sends is then disabled. */
  send: Send | null;
}

export const PartsContext = createContext<PartsShared>({ plugin: "", send: null });

/** Sends a message with the plugin's name in it, or null when nothing can be sent. */
export function useSender(): ((message: Record<string, unknown>) => void) | null {
  const { plugin, send } = useContext(PartsContext);
  return send ? (message) => send({ ...message, plugin }) : null;
}
