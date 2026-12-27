import type pg from "pg";

/** The pool, whose connections do this before each question: so a test can let something happen between two of them. */
export const stepping = (pool: pg.Pool, step: (question: string) => Promise<unknown> | undefined): Pick<pg.Pool, "connect"> => ({
  connect: (async () => {
    const client = await pool.connect();
    const query = client.query.bind(client) as (...values: unknown[]) => Promise<unknown>;
    return new Proxy(client, {
      get(target, name) {
        if (name === "query") return async (...values: unknown[]) => { await step(String((values[0] as { text?: string }).text ?? values[0])); return query(...values); };
        const value = Reflect.get(target, name);
        return typeof value === "function" ? value.bind(target) : value;
      },
    });
  }) as pg.Pool["connect"],
});
