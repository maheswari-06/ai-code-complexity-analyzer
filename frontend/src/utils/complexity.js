/*
 * Helpers that turn a complexity label such as "O(n²)" or "O(n log n)" into
 * something the UI can use: a friendly name, a colour tone and a tiny curve.
 * Colour encodes information here: green = scales well ... red = explodes.
 */

// NOTE: ¹ ² ³ are not next to ⁰ ⁴-⁹ in Unicode, so a range like [⁰-⁹] would miss them.
const SUPERSCRIPTS = { '⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁵': '5', '⁶': '6', '⁷': '7', '⁸': '8', '⁹': '9' };

function fromSuperscript(text) {
  return text.split('').map((c) => SUPERSCRIPTS[c] ?? c).join('');
}

/** "O(n² log n)" -> { kind: 'poly', power: 2, logPower: 1 } */
export function parseComplexity(label) {
  const inner = (label || '').replace(/^O\(/, '').replace(/\)$/, '').trim();
  if (inner.includes('!')) return { kind: 'fact', power: 0, logPower: 0 };

  const exponential = inner.match(/^(\d+)\^n$/);
  if (exponential) return { kind: 'exp', power: Number(exponential[1]), logPower: 0 };

  let rest = inner;
  let logPower = 0;
  const log = rest.match(/log([⁰¹²³⁴⁵⁶⁷⁸⁹]+)?\s*n/);
  if (log) {
    logPower = log[1] ? Number(fromSuperscript(log[1])) : 1;
    rest = rest.replace(log[0], ' ');
  }
  let power = 0;
  const poly = rest.match(/\bn([⁰¹²³⁴⁵⁶⁷⁸⁹]+)?/);
  if (poly) power = poly[1] ? Number(fromSuperscript(poly[1])) : 1;
  return { kind: 'poly', power, logPower };
}

export function complexityName({ kind, power, logPower }) {
  if (kind === 'fact') return 'Factorial';
  if (kind === 'exp') return 'Exponential';
  if (power === 0 && logPower === 0) return 'Constant';
  if (power === 0) return 'Logarithmic';
  if (power === 1 && logPower === 0) return 'Linear';
  if (power === 1 && logPower === 1) return 'Linearithmic';
  if (power === 2 && logPower === 0) return 'Quadratic';
  if (power === 3 && logPower === 0) return 'Cubic';
  return 'Polynomial';
}

/** good | ok | warn | bad | severe  (used as a CSS class suffix) */
export function complexityTone({ kind, power, logPower }) {
  if (kind !== 'poly') return 'severe';
  if (power === 0) return 'good';
  if (power === 1) return logPower >= 2 ? 'warn' : 'ok';
  if (power === 2) return 'warn';
  return 'bad';
}

function growth({ kind, power, logPower }, x) {
  if (kind === 'fact') return Math.sqrt(2 * Math.PI * x) * Math.pow(x / Math.E, x); // Stirling
  if (kind === 'exp') return Math.pow(power, x);
  return Math.pow(x, power) * Math.pow(Math.log2(x + 1), logPower);
}

/** SVG polyline points showing the SHAPE of the curve (each curve is scaled to its own range). */
export function growthPoints(parsed, width, height, padding = 4) {
  const xs = [];
  for (let x = 1; x <= 12; x += 0.5) xs.push(x);
  const ys = xs.map((x) => growth(parsed, x));
  const min = Math.min(...ys);
  const max = Math.max(...ys);
  const flat = (max - min) / max < 0.01;
  return xs
    .map((x, i) => {
      const px = padding + ((x - 1) / 11) * (width - 2 * padding);
      const t = flat ? 0.5 : (ys[i] - min) / (max - min);
      const py = height - padding - t * (height - 2 * padding);
      return `${px.toFixed(1)},${py.toFixed(1)}`;
    })
    .join(' ');
}
