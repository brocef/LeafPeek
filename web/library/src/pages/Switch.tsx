"use client";
// A switch: a button with role="switch", its label as its accessible name. With no `change` it is disabled. A `quiet` switch's
// label is not drawn, for a form that draws it beside the switch already.
export function Switch({ label, on, change, quiet = false }: {
  label: string; on: boolean; change: ((on: boolean) => void) | null; quiet?: boolean;
}) {
  return (
    <button type="button" role="switch" aria-checked={on} className="lp-switch" disabled={!change} onClick={() => change?.(!on)}>
      <span className="lp-switch-track" aria-hidden="true" />
      <span className={quiet ? "lp-unseen" : "lp-switch-label"}>{label}</span>
    </button>
  );
}
