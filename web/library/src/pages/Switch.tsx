"use client";
// A switch: a button with role="switch", its label as its accessible name. With no `change` it is disabled.
export function Switch({ label, on, change }: { label: string; on: boolean; change: ((on: boolean) => void) | null }) {
  return (
    <button type="button" role="switch" aria-checked={on} className="lp-switch" disabled={!change} onClick={() => change?.(!on)}>
      <span className="lp-switch-track" aria-hidden="true" />
      <span className="lp-switch-label">{label}</span>
    </button>
  );
}
