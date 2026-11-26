import ComplexityCurve from './ComplexityCurve';
import { complexityName, complexityTone, parseComplexity } from '../utils/complexity';

// Shows one complexity value (time OR space). The colour tone encodes how fast the cost grows.
function ComplexityCard({ title, value }) {
  const parsed = parseComplexity(value);
  return (
    <section className={`card complexity-card tone-${complexityTone(parsed)}`}>
      <div>
        <h3>{title}</h3>
        <p className="complexity-value">{value}</p>
        <p className="complexity-name">{complexityName(parsed)} growth</p>
      </div>
      <ComplexityCurve parsed={parsed} />
    </section>
  );
}

export default ComplexityCard;
