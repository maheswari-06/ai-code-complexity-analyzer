import { Link, Route, Routes } from 'react-router-dom';
import Navbar from './components/Navbar';
import Home from './pages/Home';
import History from './pages/History';
import HistoryDetail from './pages/HistoryDetail';
import { DISCLAIMER } from './constants';

function NotFound() {
  return (
    <div className="container page">
      <h1>Page not found</h1>
      <p><Link to="/">Go back to the analyzer</Link></p>
    </div>
  );
}

// App = layout (navbar + page + footer) + the route table.
function App() {
  return (
    <>
      <Navbar />
      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/history" element={<History />} />
          <Route path="/history/:id" element={<HistoryDetail />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
      <footer className="footer">
        <div className="container">{DISCLAIMER}</div>
      </footer>
    </>
  );
}

export default App;
