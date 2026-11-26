import { NavLink } from 'react-router-dom';

// Top navigation. NavLink adds the "active" class to the link of the current page.
function Navbar() {
  return (
    <header className="navbar">
      <div className="container navbar-inner">
        <NavLink to="/" className="brand" aria-label="AI Code Complexity Analyzer, home">
          <svg className="brand-mark" viewBox="0 0 32 32" aria-hidden="true">
            <path d="M4 27 C 12 27, 16 25, 20 18 S 26 6, 29 4" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
            <path d="M4 27 H29" stroke="currentColor" strokeWidth="1.5" opacity="0.4" />
          </svg>
          <span>Complexity Analyzer</span>
        </NavLink>
        <nav aria-label="Main">
          <NavLink to="/" end className="nav-link">Analyzer</NavLink>
          <NavLink to="/history" className="nav-link">History</NavLink>
        </nav>
      </div>
    </header>
  );
}

export default Navbar;
