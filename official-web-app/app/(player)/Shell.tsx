"use client";
// LeafPeek's interface, as the library draws it, with the player's name at the side bar's foot.
import { App, readLook } from "@leafpeek/web";
import look from "@leafpeek/web/look.json";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import type { ReactNode } from "react";
import { notShared } from "./not-shared.ts";
import { pathOf, PROFILE, routeOf } from "./routes.ts";

const LOOK = readLook(look);

/** @param children the page of our own, which the library draws where the address is none of its pages */
export function Shell({ name, children }: { name: string; children: ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const foot = (
    <>
      <div>Signed in as</div>
      <Link href={PROFILE} prefetch={false} className="site-player" aria-current={path === PROFILE ? "page" : undefined}>{name}</Link>
    </>
  );
  return (
    <App connection={notShared} look={LOOK} route={routeOf(path)} go={(route) => router.push(pathOf(route))} href={pathOf} foot={foot}
      howToShare={<p className="lp-card-text">Sharing your game here is not possible yet.</p>}>
      {children}
    </App>
  );
}
