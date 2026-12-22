import { Gate } from "./Gate.tsx";

export default function NotFound() {
  return (
    <Gate>
      <h1>There is no such page</h1>
      <p className="lp-card-text"><a href="/">Go to LeafPeek</a></p>
    </Gate>
  );
}
