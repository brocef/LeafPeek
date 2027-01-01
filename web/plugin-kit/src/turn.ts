/** Node's: it is called once all that waits for nothing but promises is done. */
declare const setImmediate: (does: () => void) => void;

/** Kept once a plugin in a test is done with all that it began. What waits for a timer counts as done. */
export const turn = (): Promise<void> => new Promise((over) => setImmediate(over));
