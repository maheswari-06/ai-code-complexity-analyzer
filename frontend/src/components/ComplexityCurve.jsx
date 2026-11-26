import { growthPoints } from '../utils/complexity';

const WIDTH = 132;
const HEIGHT = 56;

// Tiny chart of how the cost grows as the input grows (x axis = input size, y axis = work).
function ComplexityCurve({ parsed }) {
  return (
    <svg className="curve" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label="Growth curve for this complexity">
      <path d={`M4 4 V${HEIGHT - 4} H${WIDTH - 4}`} className="curve-axis" />
      <polyline points={growthPoints(parsed, WIDTH, HEIGHT)} className="curve-line" />
    </svg>
  );
}

export default ComplexityCurve;
