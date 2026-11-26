import ComplexityCard from './ComplexityCard';
import Suggestions from './Suggestions';
import { DISCLAIMER, LANGUAGE_LABELS } from '../constants';
import { formatDate } from '../utils/format';

// Presentational component: receives one `analysis` object (from the API) and renders it.
function AnalysisResult({ analysis }) {
  const paragraphs = (analysis.explanation || '').split(/\n{2,}/).filter(Boolean);
  const patterns = analysis.detected_patterns || [];

  return (
    <div className="result">
      <p className="result-meta">
        {LANGUAGE_LABELS[analysis.language] || analysis.language}
        {analysis.created_at ? `, analyzed ${formatDate(analysis.created_at)}` : ''}
      </p>

      <div className="complexity-row">
        <ComplexityCard title="Time complexity" value={analysis.time_complexity} />
        <ComplexityCard title="Space complexity" value={analysis.space_complexity} />
      </div>

      {analysis.ai_status === 'unavailable' && (
        <p className="notice notice-warn" role="status">{analysis.ai_note}</p>
      )}
      {analysis.ai_status === 'ok' && analysis.ai_note && (
        <p className="notice notice-info">{analysis.ai_note}</p>
      )}

      <section className="card">
        <h3>
          Analysis confidence
          <span className={`chip chip-${analysis.confidence_level}`}>{analysis.confidence_level}</span>
        </h3>
        <p>{analysis.confidence_note}</p>
      </section>

      <section className="card">
        <h3>Explanation</h3>
        {paragraphs.map((text, index) => (
          <p key={index}>{text}</p>
        ))}
      </section>

      <Suggestions
        title="Performance issues"
        items={analysis.performance_issues}
        emptyMessage="No performance issues were detected."
      />
      <Suggestions
        title="Optimization suggestions"
        items={analysis.optimization_suggestions}
        emptyMessage="No optimization suggestions."
      />

      {patterns.length > 0 && (
        <details className="card patterns">
          <summary>How the analyzer reached this estimate ({patterns.length})</summary>
          <ul className="pattern-list">
            {patterns.map((pattern, index) => (
              <li key={index}>{pattern}</li>
            ))}
          </ul>
        </details>
      )}

      <p className="disclaimer">{DISCLAIMER}</p>
    </div>
  );
}

export default AnalysisResult;
