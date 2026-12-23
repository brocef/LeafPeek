import { connection } from "next/server";
import { Gate } from "./Gate.tsx";

export default async function NotFound() {
  await connection(); // drawn for each request: one that was drawn at the build has scripts without the policy's random text, and the browser runs none
  return (
    <Gate>
      <h1>There is no such page</h1>
      <p className="lp-card-text"><a href="/">Go to LeafPeek</a></p>
    </Gate>
  );
}
