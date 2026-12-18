// A small line of a value's numbers, with the value's text as its accessible name.
const WIDTH = 48;
const HEIGHT = 14;

export function Spark({ numbers, label }: { numbers: number[]; label: string }) {
  const low = Math.min(...numbers);
  const high = Math.max(...numbers);
  const span = high - low || 1;
  const step = numbers.length > 1 ? WIDTH / (numbers.length - 1) : 0;
  const points = numbers.map((n, i) => `${(i * step).toFixed(1)},${(HEIGHT - 1 - ((n - low) / span) * (HEIGHT - 2)).toFixed(1)}`);
  return (
    <svg className="lp-spark" role="img" aria-label={label} width={WIDTH} height={HEIGHT} viewBox={`0 0 ${WIDTH} ${HEIGHT}`}>
      <polyline points={points.join(" ")} fill="none" stroke="currentColor" strokeWidth="1.5" />
    </svg>
  );
}
