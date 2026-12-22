import type { ReactNode } from "react";
import "@leafpeek/web/look.css";
import "@leafpeek/web/styles.css";

export const metadata = { title: "LeafPeek: Next.js check" };

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
