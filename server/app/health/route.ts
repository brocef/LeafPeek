import { nextDatabase } from "../../shared/database.ts";
import { log } from "../../shared/log.ts";

export const dynamic = "force-dynamic";

export async function GET(): Promise<Response> {
  try {
    await nextDatabase().query("select 1");
    return new Response("ok");
  } catch (error) {
    log("the database does not answer", { error });
    return new Response(null, { status: 503 });
  }
}
