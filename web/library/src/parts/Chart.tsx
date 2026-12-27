"use client";
// A line chart in SVG, with no chart library: lines and dots in their tones, the band shaded, references as lines, ranges as
// buttons (choosing one sends nothing, and the choice is kept across views), points and references beyond `clip` at the edge
// with ▲ or ▼, a legend with each series' mark or dot, and the nearest point's time and value on hover and on keyboard focus.
// The chart's own tone is shown on its title, or by its sign alone where it has none.
//
// Sizes are pixels at any width of the window: places across are shares of the plot's width (0 to 100, written as %), and only the
// lines between points and the band stretch with it. The names of the references stand in a column of their own on the right.
import { useContext, useState, type KeyboardEvent, type PointerEvent, type ReactNode } from "react";
import { LookContext } from "../look/LookContext.js";
import { clockText, numberText, priceText } from "../read/formats.js";
import type { ReadChart } from "../read/types.js";
import { beyondClip, clippedValue, HEIGHT, inTimeOrder, inWindow, nearest, placePoints, scale, stepped, windowOf, type Placed } from "./chart-geometry.js";
import { byValue, NAME_HEIGHT, piecesOf, placeNames } from "./chart-names.js";
import { markOf, toneClasses } from "./tone.js";
import { Heading } from "./Toned.js";

/** The room above and below the values' span, and beside the plot, so that a mark at an edge is whole. */
const EDGE = 12;
const SIDE = 8;
/** The room between the plot and its names, where a short line joins each to its own. */
const LEADER = 20;
/** The radius of a dot that has no mark, in the plot and in the legend. */
const DOT = 4;
const NOTHING = "Nothing in this range";

/** What is drawn in here stretches to the plot's width; its strokes keep their thickness (styles.css). */
function Stretched({ height, children }: { height: number; children: ReactNode }) {
  return <svg viewBox={`0 0 100 ${height}`} preserveAspectRatio="none" width="100%" height={height}>{children}</svg>;
}

export function Chart({ part }: { part: ReadChart }) {
  const look = useContext(LookContext);
  const [chosen, setChosen] = useState(part.range);
  const [active, setActive] = useState<number | null>(null);
  const range = chosen < part.ranges.length ? chosen : 0;
  const window = windowOf(part, range);
  const groups = byValue(part.references);
  const height = Math.max(HEIGHT, groups.length * NAME_HEIGHT);
  const box = { left: 0, top: EDGE, right: 100, bottom: height - EDGE };
  const { placed, times, values } = placePoints(part, window, box);
  const ordered = inTimeOrder(placed);
  const shownPoint = active !== null ? ordered[Math.min(active, ordered.length - 1)] ?? null : null;

  const figure = (value: number) => {
    const text = part.kind === "price" ? priceText(value) : numberText(value, Number.isInteger(value) ? 0 : 2);
    return part.unit ? `${text} ${part.unit}` : text;
  };
  const describe = (p: Placed) => `${part.series[p.series].name}: ${clockText(p.time)}, ${figure(p.value)}`;
  const y = (value: number) => scale(value, values.low, values.high, box.bottom, box.top);
  const x = (time: number) => scale(time, times.low, times.high, box.left, box.right);
  const lineAt = (value: number) => y(clippedValue(value, part.clip, values));
  const nameAt = placeNames(groups.map((group) => lineAt(group[0].value)), height);
  const right = groups.length > 0 ? LEADER : SIDE;

  const keys = (event: KeyboardEvent) => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    const now = active ?? ordered.length - 1;
    setActive(stepped(now, event.key === "ArrowRight" ? 1 : -1, ordered.length));
  };
  const pointer = (event: PointerEvent<SVGSVGElement>) => {
    const drawn = event.currentTarget.getBoundingClientRect();
    if (drawn.width === 0) return;
    const found = nearest(ordered, ((event.clientX - drawn.left) / drawn.width) * 100);
    setActive(found ? ordered.indexOf(found) : null);
  };

  const band = part.band?.points.filter(([t]) => inWindow(t, window)) ?? [];
  const bandPath = band.length > 1
    ? `${band.map(([t, , high], i) => `${i ? "L" : "M"}${x(t)},${y(high)}`).join(" ")} `
      + `${[...band].reverse().map(([t, low]) => `L${x(t)},${y(low)}`).join(" ")} Z` : null;

  return (
    <figure className="lp-chart">
      {(part.title !== null || part.tone !== "neutral") && (
        <figcaption className="lp-chart-title"><Heading tone={part.tone}>{part.title}</Heading></figcaption>
      )}
      {part.ranges.length > 0 && (
        <div className="lp-chart-ranges" role="group" aria-label="Range">
          {part.ranges.map((r, place) => (
            <button key={place} type="button" className={`lp-choice${place === range ? " lp-chosen" : ""}`} aria-pressed={place === range}
              onClick={() => { setChosen(place); setActive(null); }}>{r.text}</button>
          ))}
        </div>
      )}
      {placed.length === 0 ? <div className="lp-empty">{part.empty ?? NOTHING}</div> : (
        <div className="lp-chart-area">
          <svg className="lp-chart-plot" style={{ height, width: `calc(100% - ${SIDE + right}px)`, margin: `0 ${right}px 0 ${SIDE}px` }}
            role="img" tabIndex={0} aria-label={part.title ?? part.series.map((s) => s.name).join(", ")}
            onKeyDown={keys} onFocus={() => setActive((now) => now ?? ordered.length - 1)} onBlur={() => setActive(null)}
            onPointerMove={pointer} onPointerLeave={() => setActive(null)}>
            {bandPath && <Stretched height={height}><path className="lp-chart-band" d={bandPath}><title>{part.band?.name}</title></path></Stretched>}
            {part.references.map((r, place) => {
              const at = lineAt(r.value);
              return (
                <g key={`r${place}`} className={`lp-chart-reference ${toneClasses(r.tone)}`}>
                  <title>{`${r.name}: ${figure(r.value)}`}</title>
                  <line x1="0%" x2="100%" y1={at} y2={at} />
                  <svg x="100%" width={LEADER} height={height}>
                    <line className="lp-chart-leader" x1={0} x2={LEADER - 4} y1={at} y2={nameAt[groups.findIndex(([first]) => first.value === r.value)]} />
                  </svg>
                </g>
              );
            })}
            {part.series.map((s, series) => {
              const points = placed.filter((p) => p.series === series);
              const mark = markOf(look, s.tone, s.mark);
              return (
                <g key={`s${series}`} className={`lp-chart-series lp-${s.style} ${toneClasses(s.tone)}`}>
                  {s.style === "line" && points.length > 1 && (
                    <Stretched height={height}><polyline points={points.map((p) => `${p.x},${p.y}`).join(" ")} fill="none" /></Stretched>
                  )}
                  {points.map((p, place) => (
                    <g key={place} className="lp-chart-point">
                      <title>{describe(p)}</title>
                      {p.clipped ? (
                        <text className="lp-clipped" x={`${p.x}%`} y={p.y} textAnchor="middle" dominantBaseline="middle">
                          {p.clipped === "above" ? "▲" : "▼"}
                        </text>
                      ) : s.style === "dots" && mark ? (
                        <text x={`${p.x}%`} y={p.y} textAnchor="middle" dominantBaseline="middle">{mark}</text>
                      ) : s.style === "dots" ? <circle cx={`${p.x}%`} cy={p.y} r={DOT} /> : null}
                    </g>
                  ))}
                </g>
              );
            })}
            {shownPoint && <circle className="lp-chart-focus" cx={`${shownPoint.x}%`} cy={shownPoint.y} r={7} />}
          </svg>
          {groups.length > 0 && (
            <div className="lp-chart-names">
              {groups.map((group, place) => {
                const beyond = beyondClip(group[0].value, part.clip);
                return (
                  <div key={place} className="lp-chart-name" title={group.map((r) => `${r.name}: ${figure(r.value)}`).join("\n")}
                    style={{ height: NAME_HEIGHT, marginTop: nameAt[place] - NAME_HEIGHT / 2 }}>
                    <span className="lp-chart-name-text">
                      {piecesOf(group).map((piece, at) => <span key={at} className={toneClasses(piece.tone)}>{piece.text}</span>)}
                    </span>
                    {beyond && <span className={toneClasses(group[0].tone)}>{beyond === "above" ? " ▲" : " ▼"}</span>}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
      <div className="lp-chart-readout" aria-live="polite">{shownPoint ? describe(shownPoint) : ""}</div>
      <ul className="lp-chart-legend">
        {part.series.map((s, series) => {
          const mark = markOf(look, s.tone, s.mark);
          return (
            <li key={series} className={toneClasses(s.tone)}>
              {mark ? <span className="lp-mark">{mark}</span> : s.style === "dots" && (
                <svg className="lp-legend-dot" width={2 * DOT} height={2 * DOT} aria-hidden="true"><circle cx={DOT} cy={DOT} r={DOT} /></svg>
              )}
              <span className="lp-legend-name">{s.name}</span>
            </li>
          );
        })}
        {part.band && <li className="lp-legend-band"><span className="lp-legend-name">{part.band.name}</span></li>}
      </ul>
    </figure>
  );
}
