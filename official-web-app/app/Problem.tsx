import { LookProvider, Notice, readLook } from "@leafpeek/web";
import look from "@leafpeek/web/look.json";
import { PROBLEMS, type Problem as Name } from "../shared/problems.ts";

/** A sentence about what went wrong, which a screen reader says at once. */
export function Alert({ text }: { text: string }) {
  return (
    <div role="alert">
      <LookProvider look={readLook(look)}><Notice part={{ type: "notice", tone: "warning", text }} /></LookProvider>
    </div>
  );
}

export const Problem = ({ problem }: { problem: Name }) => <Alert text={PROBLEMS[problem]} />;

/** In the place of a page while the database is away. The link leads to the same page, without what follows the `?`. */
export const Away = ({ problem = "database" }: { problem?: Name }) => <><Problem problem={problem} /><p className="site-again"><a href="?">Try again</a></p></>;
