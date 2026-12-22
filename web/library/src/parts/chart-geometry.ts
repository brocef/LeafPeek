// A chart's arithmetic, kept apart from drawing: the chosen range's window, the points in it, scales from time and value to the
// plot, points beyond `clip` placed at the edge, and the nearest, next and previous point.
import type { ReadChart } from "../read/types.js";

/** A plot's height in pixels, at any width, unless the names of its lines need more. */
export const HEIGHT = 240;

export interface Box {
  left: number;
  top: number;
  right: number;
  bottom: number;
}

/** A point of one series, with where it is drawn. `clipped` says which edge it was moved to, or null. */
export interface Placed {
  series: number;
  time: number;
  value: number;
  x: number;
  y: number;
  clipped: "above" | "below" | null;
}

/** The latest time of any series or the band, or null when there is none. */
export function latestTime(chart: ReadChart): number | null {
  const times = [...chart.series.flatMap((s) => s.points.map(([t]) => t)), ...(chart.band?.points.map(([t]) => t) ?? [])];
  return times.length ? Math.max(...times) : null;
}

/** The window of time the chosen range shows: counted back from `end`, or else the latest time. All time without ranges, or
 * for a range with no seconds. */
export function windowOf(chart: ReadChart, chosen: number): { start: number; end: number } {
  const end = chart.end ?? latestTime(chart) ?? 0;
  const seconds = chart.ranges[chosen]?.seconds ?? null;
  return { start: seconds === null ? -Infinity : end - seconds, end: chart.end === null && seconds === null ? Infinity : end };
}

export function inWindow(time: number, window: { start: number; end: number }): boolean {
  return window.start <= time && time <= window.end;
}

/** Maps `value` from [low, high] to [from, to]; the middle when the span is empty. */
export function scale(value: number, low: number, high: number, from: number, to: number): number {
  return high === low ? (from + to) / 2 : from + ((value - low) / (high - low)) * (to - from);
}

/** The values shown on the axis: the points', the references' and the band's, within the clip where one is given. */
export function valueSpan(values: number[], clip: ReadChart["clip"]): { low: number; high: number } {
  let low = values.length ? Math.min(...values) : 0;
  let high = values.length ? Math.max(...values) : 1;
  if (clip?.low != null) low = Math.max(low, clip.low);
  if (clip?.high != null) high = Math.min(high, clip.high);
  if (low > high) [low, high] = [high, low];
  return { low, high };
}

/** Which edge of the clip a value is beyond, or null when it is inside it (or there is no clip). */
export function beyondClip(value: number, clip: ReadChart["clip"]): "above" | "below" | null {
  return clip?.high != null && value > clip.high ? "above" : clip?.low != null && value < clip.low ? "below" : null;
}

/** Where a value is drawn on the value axis: itself, or the edge of the span it passed when it is beyond the clip. */
export function clippedValue(value: number, clip: ReadChart["clip"], values: { low: number; high: number }): number {
  const beyond = beyondClip(value, clip);
  return beyond === "above" ? values.high : beyond === "below" ? values.low : value;
}

/** Every point of every series in the window, placed in the box; a point beyond the clip sits at the edge it passed. */
export function placePoints(chart: ReadChart, window: { start: number; end: number }, box: Box): {
  placed: Placed[]; times: { low: number; high: number }; values: { low: number; high: number };
} {
  const shown = chart.series.map((s) => s.points.filter(([t]) => inWindow(t, window)));
  const band = chart.band?.points.filter(([t]) => inWindow(t, window)) ?? [];
  const allTimes = [...shown.flat().map(([t]) => t), ...band.map(([t]) => t)];
  const times = { low: allTimes.length ? Math.min(...allTimes) : 0, high: allTimes.length ? Math.max(...allTimes) : 1 };
  const values = valueSpan([...shown.flat().map(([, v]) => v), ...chart.references.map((r) => r.value),
    ...band.flatMap(([, low, high]) => [low, high])], chart.clip);
  const placed: Placed[] = shown.flatMap((points, series) => points.map(([time, value]) => {
    const clipped = beyondClip(value, chart.clip);
    const drawnAt = clippedValue(value, chart.clip, values);
    return {
      series, time, value, clipped,
      x: scale(time, times.low, times.high, box.left, box.right),
      y: scale(drawnAt, values.low, values.high, box.bottom, box.top),
    };
  }));
  return { placed, times, values };
}

/** The points in time order (ties kept in series order), as the keyboard steps through them. */
export function inTimeOrder(placed: Placed[]): Placed[] {
  return placed.map((p, place) => ({ p, place })).sort((a, b) => a.p.time - b.p.time || a.place - b.place).map(({ p }) => p);
}

/** The point nearest to `x` across the plot, or null when there is none. */
export function nearest(placed: Placed[], x: number): Placed | null {
  let best: Placed | null = null;
  for (const p of placed) if (best === null || Math.abs(p.x - x) < Math.abs(best.x - x)) best = p;
  return best;
}

/** The place of the next (step 1) or previous (step −1) point in time order, held at the ends. */
export function stepped(place: number, step: number, count: number): number {
  return Math.min(Math.max(place + step, 0), Math.max(count - 1, 0));
}
