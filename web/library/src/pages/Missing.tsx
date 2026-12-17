"use client";
// The one line a page shows for a plugin or an owner the view does not have.
import { Link } from "./navigation.js";

export function Missing({ name }: { name: string }) {
  return <p className="lp-missing">There is no plugin {name}. <Link to={{ page: "overview" }}>Go to the Overview</Link></p>;
}
