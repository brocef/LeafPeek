import { Fragment } from "react";

/** Whom to write to (LEAFPEEK_CONTACT): one address, or either of two, or words in their place where none is set. `npm run site -- deploy` looks for the mark on the link (scripts/site/ask.ts). */
export const Contact = ({ contact }: { contact: string | undefined }) => (contact === undefined ? "whoever gave you this address" : contact.split(",").map((one, index) => (
  <Fragment key={one}>{index > 0 && " or "}<a href={one.startsWith("https://") ? one : `mailto:${one}`} data-contact>{one}</a></Fragment>
)));
