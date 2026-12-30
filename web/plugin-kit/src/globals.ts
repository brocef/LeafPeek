// What a plugin has besides the language itself and its `LeafPeek`. Nothing else is promised: LeafPeek takes away what a browser's worker has more. These add to what an editor knows already
// where it knows the browser or Node too.

/** Writes lines into the plugin's log, as `leafpeek.log` does. Never write a name or a text of another player there. */
export interface PluginConsole {
  log(...said: unknown[]): void;
  info(...said: unknown[]): void;
  warn(...said: unknown[]): void;
  error(...said: unknown[]): void;
  debug(...said: unknown[]): void;
}

declare global {
  interface Console extends PluginConsole {}
  var console: Console;
  /** Calls the function once, after so many milliseconds. What it changes is seen at the next drawing. */
  function setTimeout(does: (...given: any[]) => void, milliseconds?: number, ...given: any[]): number;
  function clearTimeout(timer: number | undefined): void;
  /** Calls the function again and again, every so many milliseconds. */
  function setInterval(does: (...given: any[]) => void, milliseconds?: number, ...given: any[]): number;
  function clearInterval(timer: number | undefined): void;
  /** A copy of everything in it, such as of a state that you want to keep. */
  function structuredClone<T>(value: T): T;
}
