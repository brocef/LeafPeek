/** Waits for this until a moment, in milliseconds since 1970, and fails then. What goes on afterwards is nobody's any more, also when it fails. */
export function inTime<T>(until: number, work: Promise<T>): Promise<T> {
  work.catch(() => undefined);
  let late: ReturnType<typeof setTimeout> | undefined;
  const over = new Promise<never>((_, fail) => {
    late = setTimeout(() => fail(Object.assign(new Error("it took too long"), { name: "TimeoutError" })), Math.max(0, until - Date.now()));
  });
  return Promise.race([work, over]).finally(() => clearTimeout(late));
}
