import { Fragment } from "react";

/** Whom to write to (LEAFPEEK_CONTACT): one address, or either of two, or words in their place where none is set. */
export const Contact = ({ contact }: { contact: string | undefined }) => (contact === undefined ? "whoever gave you this address" : contact.split(",").map((one, index) => (
  <Fragment key={one}>{index > 0 && " or "}<a href={one.startsWith("https://") ? one : `mailto:${one}`}>{one}</a></Fragment>
)));
