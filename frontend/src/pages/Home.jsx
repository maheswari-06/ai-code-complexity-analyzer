import { useEffect, useRef, useState } from 'react';
import AnalysisResult from '../components/AnalysisResult';
import CodeInput from '../components/CodeInput';
import LanguageSelector from '../components/LanguageSelector';
import Loading from '../components/Loading';
import { EXAMPLES } from '../data/examples';
import { analyzeCode, getErrorMessage } from '../services/api';

function Home() {
  // --- component state --------------------------------------------------------
  const [language, setLanguage] = useState('java');
  const [code, setCode] = useState('');
  const [loading, setLoading] = useState(false); // true while the request is running
  const [error, setError] = useState('');        // message to show, '' = none
  const [result, setResult] = useState(null);    // the analysis returned by the API
  const resultRef = useRef(null);

  // On narrow screens the result appears below the editor: scroll it into view.
  useEffect(() => {
    if (result && window.innerWidth < 1000 && resultRef.current) {
      const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      resultRef.current.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' });
    }
  }, [result]);

  async function handleAnalyze() {
    if (loading) return; // prevent duplicate submissions

    // Frontend validation (the backend validates again - never trust the client).
    if (!language) {
      setError('Please select a programming language.');
      return;
    }
    if (!code.trim()) {
      setError('Please enter some source code to analyze.');
      return;
    }

    setLoading(true);
    setError('');
    setResult(null);
    try {
      const data = await analyzeCode({ language, source_code: code });
      setResult(data.analysis); // state change -> React re-renders the results
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  function loadExample(example) {
    setLanguage(example.language);
    setCode(example.code);
    setResult(null);
    setError('');
  }

  return (
    <div className="container page">
      <div className="intro">
        <h1>Analyze your code's complexity</h1>
        <p>
          Paste a function, pick the language and get an estimated time and space complexity. A rule-based analyzer
          inspects loops and recursion first, then an AI model explains the result in plain language.
        </p>
      </div>

      <div className="workspace">
        <section className="card input-card" aria-label="Code input">
          <LanguageSelector value={language} onChange={setLanguage} disabled={loading} />
          <CodeInput value={code} onChange={setCode} disabled={loading} />

          <div className="examples">
            <span className="muted">Try an example:</span>
            {EXAMPLES.map((example) => (
              <button key={example.id} type="button" className="chip-button" onClick={() => loadExample(example)} disabled={loading}>
                {example.label}
              </button>
            ))}
          </div>

          {error && <p className="notice notice-error" role="alert">{error}</p>}

          <button type="button" className="primary-button" onClick={handleAnalyze} disabled={loading}>
            {loading ? 'Analyzing...' : 'Analyze Code'}
          </button>
        </section>

        <div className="output" ref={resultRef} aria-live="polite">
          {loading && <Loading />}
          {!loading && result && <AnalysisResult analysis={result} />}
          {!loading && !result && (
            <div className="placeholder card">
              <h2>Your analysis will appear here</h2>
              <p className="muted">
                You will see the estimated time and space complexity, how confident the analyzer is, a plain-language
                explanation, possible bottlenecks and ideas for optimizing the code.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default Home;
