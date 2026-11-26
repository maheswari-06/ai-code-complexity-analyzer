/*
 * services/api.js - the ONLY place that talks to the Flask backend.
 *
 * Request flow when the user clicks "Analyze Code":
 *
 *   React component (Home.jsx)          calls analyzeCode({...})
 *        |
 *        v
 *   Axios POST  http://localhost:5000/api/analyze   (JSON body)
 *        |
 *        v
 *   Flask route -> validation -> rule-based analysis -> Gemini -> PostgreSQL
 *        |
 *        v
 *   JSON response { success, analysis }  (or { success:false, error })
 *        |
 *        v
 *   Component stores it with setResult(...)  -> React state update
 *        |
 *        v
 *   React re-renders and the result cards appear
 *
 * Keeping HTTP details here means components never build URLs or parse
 * error shapes themselves.
 */
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000';

const client = axios.create({
  baseURL: `${API_BASE_URL}/api`,
  headers: { 'Content-Type': 'application/json' },
  timeout: 60000, // the AI call can take a while
});

/** POST /api/analyze  ->  { success, analysis } */
export async function analyzeCode({ language, source_code }) {
  const response = await client.post('/analyze', { language, source_code });
  return response.data;
}

/** GET /api/history  ->  { success, count, analyses: [summary...] } */
export async function getHistory() {
  const response = await client.get('/history');
  return response.data;
}

/** GET /api/history/:id  ->  { success, analysis } */
export async function getAnalysis(id) {
  const response = await client.get(`/history/${id}`);
  return response.data;
}

/** DELETE /api/history/:id  ->  { success, message } */
export async function deleteAnalysis(id) {
  const response = await client.delete(`/history/${id}`);
  return response.data;
}

/**
 * Turn any Axios error into a message that is safe to show to the user.
 *  - server replied with an error  -> use the backend's own message
 *  - no reply at all               -> backend is down / blocked by CORS / offline
 *  - anything else                 -> generic message
 */
export function getErrorMessage(error) {
  if (error.response) {
    return error.response.data?.error || `The server responded with an error (HTTP ${error.response.status}).`;
  }
  if (error.code === 'ECONNABORTED') {
    return 'The request took too long. Please try again.';
  }
  if (error.request) {
    return 'Cannot reach the server. Check that the Flask backend is running and try again.';
  }
  return 'Something went wrong. Please try again.';
}
