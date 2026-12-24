import { LookProvider, Notice, readLook } from "@leafpeek/web";
import look from "@leafpeek/web/look.json";
import { PROBLEMS, type Problem as Name } from "../shared/problems.ts";
import { Again } from "./Again.tsx";

/** A sentence about what went wrong, which a screen reader says at once. */
export function Alert({ text }: { text: string }) {
  return (
    <div role="alert">
      <LookProvider look={readLook(look)}><Notice part={{ type: "notice", tone: "warning", text }} /></LookProvider>
    </div>
  );
}

/** A sentence about something that went well. */
export const Good = ({ text }: { text: string }) => (
  <div role="status">
    <LookProvider look={readLook(look)}><Notice part={{ type: "notice", tone: "info", text }} /></LookProvider>
  </div>
);

export const Problem = ({ problem }: { problem: Name }) => <Alert text={PROBLEMS[problem]} />;

/** In the place of a page while nobody can say who is signed in. */
export const Away = ({ problem = "database" }: { problem?: Name }) => <><Problem problem={problem} /><p className="site-again"><Again /></p></>;
