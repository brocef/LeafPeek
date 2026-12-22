"use client";
// How a page goes to another: a link whose address the shell's caller writes (the local app's # part, or another app's own way), and
// whose click the caller handles, so the library assumes no router.
import { createContext, useContext, type MouseEvent, type ReactNode } from "react";
import { hashFromRoute, type Route } from "./routes.js";

export interface Navigation {
  go(route: Route): void;
  href(route: Route): string;
}

export const NavigationContext = createContext<Navigation>({ go: () => undefined, href: hashFromRoute });

export function Link({ to, children, className, current, label, title }: {
  to: Route; children: ReactNode; className?: string; current?: boolean; label?: string; title?: string;
}) {
  const { go, href } = useContext(NavigationContext);
  const click = (event: MouseEvent<HTMLAnchorElement>) => {
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return; // a new tab, say
    event.preventDefault();
    go(to);
  };
  return (
    <a href={href(to)} className={className} onClick={click} aria-current={current ? "page" : undefined} aria-label={label}
      title={title}>{children}</a>
  );
}
