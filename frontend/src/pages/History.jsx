import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import Loading from '../components/Loading';
import { LANGUAGE_LABELS } from '../constants';
import { deleteAnalysis, getErrorMessage, getHistory } from '../services/api';
import { formatDate } from '../utils/format';
import { complexityTone, parseComplexity } from '../utils/complexity';

function ComplexityBadge({ label, value }) {
  const tone = complexityTone(parseComplexity(value));
  return (
    <span className={`badge tone-${tone}`}>
      <span className="badge-label">{label}</span> {value}
    </span>
  );
}

function History() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // useEffect with [] runs once, right after the first render: load the list.
  useEffect(() => {
    let cancelled = false; // ignore the response if the user left the page already
    async function load() {
      try {
        const data = await getHistory();
        if (!cancelled) setItems(data.analyses);
      } catch (err) {
        if (!cancelled) setError(getErrorMessage(err));
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; };
  }, []);

  async function handleDelete(id) {
    if (!window.confirm('Delete this analysis? This cannot be undone.')) return;
    try {
      await deleteAnalysis(id);
      setItems((current) => current.filter((item) => item.id !== id));
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  return (
    <div className="container page">
      <div className="intro">
        <h1>Analysis history</h1>
        <p>Every analysis is saved in the database. Open one to see the full details.</p>
      </div>

      {loading && <Loading message="Loading history..." />}
      {error && <p className="notice notice-error" role="alert">{error}</p>}

      {!loading && !error && items.length === 0 && (
        <div className="card placeholder">
          <h2>No analyses yet</h2>
          <p className="muted">Analyze some code and it will show up here. <Link to="/">Go to the analyzer</Link></p>
        </div>
      )}

      <ul className="history-list">
        {items.map((item) => (
          <li key={item.id} className="history-item card">
            <Link to={`/history/${item.id}`} className="history-link">
              <div className="history-top">
                <strong>{LANGUAGE_LABELS[item.language] || item.language}</strong>
                <ComplexityBadge label="Time" value={item.time_complexity} />
                <ComplexityBadge label="Space" value={item.space_complexity} />
                <span className="muted history-date">{formatDate(item.created_at)}</span>
              </div>
              <pre className="code-preview">{item.code_preview}</pre>
            </Link>
            <button type="button" className="text-button danger" onClick={() => handleDelete(item.id)} aria-label={`Delete analysis ${item.id}`}>
              Delete
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default History;
