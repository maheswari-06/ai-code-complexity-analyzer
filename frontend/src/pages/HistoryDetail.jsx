import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import AnalysisResult from '../components/AnalysisResult';
import Loading from '../components/Loading';
import { deleteAnalysis, getAnalysis, getErrorMessage } from '../services/api';

// Full details of one saved analysis. The :id comes from the URL (/history/:id).
function HistoryDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError('');
      try {
        const data = await getAnalysis(id);
        if (!cancelled) setAnalysis(data.analysis);
      } catch (err) {
        if (!cancelled) setError(getErrorMessage(err));
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; };
  }, [id]);

  async function handleDelete() {
    if (!window.confirm('Delete this analysis? This cannot be undone.')) return;
    try {
      await deleteAnalysis(id);
      navigate('/history');
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  return (
    <div className="container page">
      <p><Link to="/history">Back to history</Link></p>
      {loading && <Loading message="Loading analysis..." />}
      {error && <p className="notice notice-error" role="alert">{error}</p>}

      {analysis && (
        <div className="detail-grid">
          <section className="card">
            <h2>Source code</h2>
            <pre className="code-block">{analysis.source_code}</pre>
            <button type="button" className="text-button danger" onClick={handleDelete}>Delete this analysis</button>
          </section>
          <AnalysisResult analysis={analysis} />
        </div>
      )}
    </div>
  );
}

export default HistoryDetail;
