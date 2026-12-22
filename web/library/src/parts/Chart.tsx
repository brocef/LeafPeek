"use client";
// A line chart in SVG, with no chart library: lines and dots in their tones, the band shaded, references as lines, ranges as
// buttons (choosing one sends nothing, and the choice is kept across views), points and references beyond `clip` at the edge
// with ▲ or ▼, a legend with each series' mark, and the nearest point's time and value on hover and on keyboard focus.
// The chart's own tone is shown on its title, or by its sign alone where it has none.
import { useContext, useState, type KeyboardEvent, type PointerEvent } from "react";
import { LookContext } from "../look/LookContext.js";
import { clockText, numberText, priceText } from "../read/formats.js";
import type { ReadChart } from "../read/types.js";
import { beyondClip, clippedValue, inTimeOrder, inWindow, nearest, placePoints, scale, stepped, windowOf, type Placed } from "./chart-geometry.js";
import { markOf, toneClasses } from "./tone.js";
import { Heading } from "./Toned.js";

const WIDTH = 600;
const HEIGHT = 200;
const BOX = { left: 8, top: 12, right: WIDTH - 8, bottom: HEIGHT - 12 };
const NOTHING = "Nothing in this range";

export function Chart({ part }: { part: ReadChart }) {
  const look = useContext(LookContext);
  const [chosen, setChosen] = useState(part.range);
  const [active, setActive] = useState<number | null>(null);
  const range = chosen < part.ranges.length ? chosen : 0;
  const window = windowOf(part, range);
  const { placed, times, values } = placePoints(part, window, BOX);
  const ordered = inTimeOrder(placed);
  const shownPoint = active !== null ? ordered[Math.min(active, ordered.length - 1)] ?? null : null;

  const figure = (value: number) => {
    const text = part.kind === "price" ? priceText(value) : numberText(value, Number.isInteger(value) ? 0 : 2);
    return part.unit ? `${text} ${part.unit}` : text;
  };
  const describe = (p: Placed) => `${part.series[p.series].name}: ${clockText(p.time)}, ${figure(p.value)}`;
  const y = (value: number) => scale(value, values.low, values.high, BOX.bottom, BOX.top);
  const x = (time: number) => scale(time, times.low, times.high, BOX.left, BOX.right);

  const keys = (event: KeyboardEvent) => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    const now = active ?? ordered.length - 1;
    setActive(stepped(now, event.key === "ArrowRight" ? 1 : -1, ordered.length));
  };
  const pointer = (event: PointerEvent<SVGSVGElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    if (box.width === 0) return;
    const found = nearest(ordered, ((event.clientX - box.left) / box.width) * WIDTH);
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
        <svg className="lp-chart-plot" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" tabIndex={0}
          aria-label={part.title ?? part.series.map((s) => s.name).join(", ")}
          onKeyDown={keys} onFocus={() => setActive((now) => now ?? ordered.length - 1)} onBlur={() => setActive(null)}
          onPointerMove={pointer} onPointerLeave={() => setActive(null)}>
          {bandPath && <path className="lp-chart-band" d={bandPath}><title>{part.band?.name}</title></path>}
          {part.references.map((r, place) => {
            const at = y(clippedValue(r.value, part.clip, values));
            const beyond = beyondClip(r.value, part.clip);
            const arrow = beyond === "above" ? " ▲" : beyond === "below" ? " ▼" : "";
            return (
              <g key={`r${place}`} className={`lp-chart-reference ${toneClasses(r.tone)}`}>
                <title>{`${r.name}: ${figure(r.value)}`}</title>
                <line x1={BOX.left} x2={BOX.right} y1={at} y2={at} />
                <text x={BOX.right} y={at - 3} textAnchor="end">{r.name}{arrow}</text>
              </g>
            );
          })}
          {part.series.map((s, series) => {
            const points = placed.filter((p) => p.series === series);
            const mark = markOf(look, s.tone, s.mark);
            return (
              <g key={`s${series}`} className={`lp-chart-series lp-${s.style} ${toneClasses(s.tone)}`}>
                {s.style === "line" && points.length > 1 && (
                  <polyline points={points.map((p) => `${p.x},${p.y}`).join(" ")} fill="none" />
                )}
                {points.map((p, place) => (
                  <g key={place} className="lp-chart-point">
                    <title>{describe(p)}</title>
                    {p.clipped ? (
                      <text className="lp-clipped" x={p.x} y={p.y} textAnchor="middle" dominantBaseline="middle">
                        {p.clipped === "above" ? "▲" : "▼"}
                      </text>
                    ) : s.style === "dots" && mark ? (
                      <text x={p.x} y={p.y} textAnchor="middle" dominantBaseline="middle">{mark}</text>
                    ) : s.style === "dots" ? <circle cx={p.x} cy={p.y} r={3} /> : null}
                  </g>
                ))}
              </g>
            );
          })}
          {shownPoint && <circle className="lp-chart-focus" cx={shownPoint.x} cy={shownPoint.y} r={5} />}
        </svg>
      )}
      <div className="lp-chart-readout" aria-live="polite">{shownPoint ? describe(shownPoint) : ""}</div>
      <ul className="lp-chart-legend">
        {part.series.map((s, series) => {
          const mark = markOf(look, s.tone, s.mark);
          return (
            <li key={series} className={toneClasses(s.tone)}>
              {mark && <span className="lp-mark">{mark}</span>}
              <span className="lp-legend-name">{s.name}</span>
            </li>
          );
        })}
        {part.band && <li className="lp-legend-band"><span className="lp-legend-name">{part.band.name}</span></li>}
      </ul>
    </figure>
  );
}
