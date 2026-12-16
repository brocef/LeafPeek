// Numbers as decimals, so rounding works on the number's shortest decimal text (as JSON writes it), never on the binary float:
// 2.675 rounds to 2.68 here, though the float just below 2.675 is what toFixed sees. Whole numbers are held in a BigInt.

/** A number as `sign × digits × 10^power`, read from its shortest decimal text. */
export interface Decimal {
  negative: boolean;
  digits: bigint;
  power: number;
}

const TEN = 10n;

function tens(power: number): bigint {
  return TEN ** BigInt(power);
}

/** The finite number `n` as a decimal, from `String(n)` in both its plain ("1.005") and its exponent ("1.5e-7") forms. */
export function decimalOf(n: number): Decimal {
  const text = String(n);
  const match = /^(-?)(\d+)(?:\.(\d+))?(?:e([+-]\d+))?$/.exec(text);
  if (!match) throw new RangeError(`not a finite number: ${text}`);
  const [, sign, whole, fraction = "", exponent = "0"] = match;
  return { negative: sign === "-", digits: BigInt(whole + fraction), power: Number(exponent) - fraction.length };
}

/** The number times 10^decimals, rounded half away from zero to a whole number. Never −0: a result of 0 has no sign. */
export function scaled(n: number, decimals: number): bigint {
  const { negative, digits, power } = decimalOf(n);
  const shift = power + decimals;
  let found: bigint;
  if (shift >= 0) {
    found = digits * tens(shift);
  } else {
    const divisor = tens(-shift);
    found = digits / divisor;
    if ((digits % divisor) * 2n >= divisor) found += 1n;
  }
  return negative ? -found : found;
}

/** The number rounded down to a whole number (towards minus infinity), on its decimal text. */
export function floorOf(n: number): bigint {
  const { negative, digits, power } = decimalOf(n);
  if (power >= 0) return (negative ? -1n : 1n) * digits * tens(power);
  const divisor = tens(-power);
  const whole = digits / divisor;
  if (!negative) return whole;
  return digits % divisor === 0n ? -whole : -whole - 1n;
}

function grouped(whole: bigint): string {
  return whole.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}

/** A whole number of units of 10^−places written with `,` between thousands and `places` decimals: (123450n, 2) is "1,234.50". */
export function written(units: bigint, places: number): string {
  const negative = units < 0n;
  const size = negative ? -units : units;
  if (places <= 0) return (negative ? "-" : "") + grouped(size);
  const divisor = tens(places);
  const fraction = (size % divisor).toString().padStart(places, "0");
  return `${negative ? "-" : ""}${grouped(size / divisor)}.${fraction}`;
}
