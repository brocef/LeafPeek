// A server page that draws the library's parts as a developer's own Next.js application would. It passes no send: a function cannot pass from
// a server page to a client component, and drawing with no send is supported (controls that send are disabled). It also draws
// the app's shell, from a client component of its own (shell.tsx), since the shell takes a connection.
import { LookProvider, Parts, read, readLook } from "@leafpeek/web";
import look from "@leafpeek/web/look.json";
import { Shell } from "./shell";

const panel = [
  { type: "notice", tone: "good", text: "The library builds under Next.js." },
  { type: "stat", label: "EXP per hour", value: { number: 52000, unit: "EXP" } },
  { type: "table", columns: ["Item", "Price"], rows: [{ cells: ["Maple Hat", { price: 1380000 }] }] },
  { type: "chart", kind: "price", series: [{ name: "Sold", tone: "good", points: [[0, 900000], [3600, 1380000]] }] },
];

export default function Page() {
  return (
    <main>
      <LookProvider look={readLook(look)}>
        <Parts plugin="next_check" parts={read({ panel }).panel} />
      </LookProvider>
      <Shell />
    </main>
  );
}
