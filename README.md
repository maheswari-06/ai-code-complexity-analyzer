# AI Code Complexity Analyzer

A full-stack web application that **estimates the time and space complexity of source code** by combining a
**rule-based static analyzer** (Python) with **AI-assisted explanations** (Google Gemini), and stores every
analysis in **PostgreSQL**.

> This tool provides heuristic-based complexity estimates and AI-assisted explanations. It does not guarantee
> mathematically exact complexity analysis for every possible program.

---

## 1. Problem statement

Students learning algorithms often cannot tell *why* a piece of code is O(n²) instead of O(n), or where its
bottleneck is. Asking a chatbot "what is the complexity?" gives an answer that cannot be verified and may be wrong.

This project takes a **hybrid** approach: deterministic rules produce the estimate (so it is explainable and
reproducible), and an AI model is used only to *explain* the result in beginner-friendly language and to suggest
optimizations. If the AI is unavailable, the app still works.

## 2. Features

- Choose a language (Java, Python, JavaScript, C++) and paste code into an editor-style input
- Rule-based detection of: single / nested / triple loops, logarithmic loops (halving, doubling), binary-search
  patterns, recursion (linear, divide-and-conquer, exponential, memoized, tree traversal, backtracking),
  built-in sorting calls, and growing collections / large allocations for space
- Confidence level plus an honest note explaining that the result is an estimate
- Gemini-generated explanation, performance issues and optimization suggestions (graceful fallback if it fails)
- Results dashboard with colour-coded complexity cards and a small growth curve
- Saved analysis history: list, open details, delete
- Backend **and** frontend validation, consistent JSON errors, proper HTTP status codes
- Unit tests for the analyzer, the Gemini service (network mocked) and the REST API

## 3. Technology stack

| Layer | Technology |
|---|---|
| Frontend | React 18, JavaScript, Vite, HTML, plain CSS, Axios, React Router |
| Backend | Python, Flask, Flask-CORS, SQLAlchemy 2, python-dotenv, requests |
| Database | PostgreSQL (SQLite is used only by the automated tests) |
| AI | Google Gemini API (REST, called from the backend only) |
| Tools | Git, GitHub, Postman |

## 4. Architecture

```
USER
  |
  v
React Frontend (Vite, :5173)         pages -> components -> services/api.js
  |
  |  Axios HTTP request (JSON)
  v
Flask REST API (:5000)               routes/  (HTTP only: parse, validate, status codes)
  |
  v
Analysis Service                     services/analysis_service.py (orchestration)
  |
  +--> Layer 1: Rule-Based Static Analysis   services/complexity_analyzer.py
  |        loops, nesting, log patterns, recursion -> time + space estimate + confidence
  |
  +--> Layer 2: Gemini AI Service            services/gemini_service.py
  |        explanation, bottlenecks, suggestions   (failure -> fallback, never a crash)
  |
  +--> PostgreSQL via SQLAlchemy ORM         models/analysis.py, database/db.py
  |
  v
Flask JSON response
  |
  v
React state update -> UI re-renders the dashboard
```

More detail (including why each layer exists) is in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## 5. Project folder structure

```
ai-code-complexity-analyzer/
├── README.md
├── INTERVIEW_GUIDE.md
├── .gitignore                      # .env, node_modules, venv ... are never committed
├── docs/
│   ├── ARCHITECTURE.md             # file-by-file walkthrough
│   ├── DATABASE_SETUP.md
│   ├── API_DOCUMENTATION.md        # endpoints + Postman requests
│   └── TESTING.md
├── postman/
│   └── AI_Code_Complexity_Analyzer.postman_collection.json
├── backend/
│   ├── app.py                      # Flask app factory, CORS, blueprints, error handlers
│   ├── config.py                   # reads environment variables
│   ├── requirements.txt
│   ├── .env.example
│   ├── routes/
│   │   ├── analysis_routes.py      # POST /api/analyze
│   │   └── history_routes.py       # GET/DELETE /api/history...
│   ├── services/
│   │   ├── complexity_analyzer.py  # Layer 1: heuristic static analysis
│   │   ├── gemini_service.py       # Layer 2: Gemini integration
│   │   └── analysis_service.py     # workflow: analyze -> enhance -> save
│   ├── models/analysis.py          # SQLAlchemy model (table `analyses`)
│   ├── database/db.py              # engine, session, Base, init_db
│   ├── utils/
│   │   ├── validators.py           # request validation
│   │   └── responses.py            # consistent JSON errors
│   └── tests/                      # unittest/pytest tests
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    ├── .env.example
    └── src/
        ├── main.jsx                # entry point + BrowserRouter
        ├── App.jsx                 # layout + routes
        ├── index.css
        ├── constants.js
        ├── components/             # Navbar, CodeInput, LanguageSelector, AnalysisResult,
        │                           # ComplexityCard, ComplexityCurve, Suggestions, Loading
        ├── pages/                  # Home, History, HistoryDetail
        ├── services/api.js         # all Axios calls
        ├── utils/                  # complexity.js (colour/curve helpers), format.js
        └── data/examples.js        # sample programs for demos
```

## 6. Installation

Prerequisites: **Python 3.10+**, **Node.js 18+**, **PostgreSQL 14+**, and a Gemini API key (optional - the app
works without it, with rule-based output only).

```bash
git clone <your-repo-url>
cd ai-code-complexity-analyzer
```

### 6.1 PostgreSQL setup

```bash
psql -U postgres
```
```sql
CREATE DATABASE code_analyzer_db;
-- optional: a dedicated user instead of the postgres superuser
CREATE USER analyzer_user WITH PASSWORD 'choose_a_password';
GRANT ALL PRIVILEGES ON DATABASE code_analyzer_db TO analyzer_user;
\c code_analyzer_db
GRANT ALL ON SCHEMA public TO analyzer_user;   -- needed on PostgreSQL 15+
\q
```
Tables are created automatically when the backend starts. See [`docs/DATABASE_SETUP.md`](docs/DATABASE_SETUP.md).

### 6.2 Backend setup

```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # Windows: copy .env.example .env
# edit .env: DATABASE_URL and GEMINI_API_KEY
python app.py                     # http://localhost:5000
```
Check it works: open <http://localhost:5000/api/health>.

### 6.3 Gemini API configuration

1. Create an API key in **Google AI Studio**.
2. Put it in `backend/.env` as `GEMINI_API_KEY=...`.
3. Optionally set `GEMINI_MODEL`. Model names change over time, so check Google AI Studio for the current list;
   the default `gemini-flash-latest` is an alias.

The key lives **only on the server**. Anything placed in React code (including `VITE_*` variables) is shipped to
every visitor's browser, so a key there would be public. That is why the browser calls *our* Flask API and Flask
calls Gemini.

### 6.4 Frontend setup

```bash
cd frontend
npm install
npm run dev                       # http://localhost:5173
```
If your backend is not on `http://localhost:5000`, copy `frontend/.env.example` to `.env` and change
`VITE_API_BASE_URL`.

### 6.5 Environment variables (`backend/.env`)

| Variable | Purpose | Default |
|---|---|---|
| `GEMINI_API_KEY` | Gemini key (never commit it) | empty -> AI layer skipped |
| `GEMINI_MODEL` | Model used for explanations | `gemini-flash-latest` |
| `DATABASE_URL` | `postgresql://user:password@host:5432/dbname` | local Postgres |
| `FLASK_ENV` | `development` enables debug mode | `production` |
| `CORS_ORIGINS` | Allowed browser origins, comma separated | `http://localhost:5173,http://127.0.0.1:5173` |
| `AI_REQUIRED` | `true` -> return 503 if Gemini fails instead of falling back | `false` |

### 6.6 Why CORS?

React (`localhost:5173`) and Flask (`localhost:5000`) are different *origins* (the port differs). Browsers block a
page from reading responses from another origin unless that server opts in with an `Access-Control-Allow-Origin`
header. Flask-CORS adds it, restricted to the origins in `CORS_ORIGINS` and to `/api/*`.

## 7. API documentation (summary)

Full reference with Postman examples: [`docs/API_DOCUMENTATION.md`](docs/API_DOCUMENTATION.md).
An importable collection is in `postman/`.

| Method | Endpoint | Description | Success | Errors |
|---|---|---|---|---|
| POST | `/api/analyze` | Analyze code and save result | 201 | 400, 500, 503 |
| GET | `/api/history` | List saved analyses (newest first, `?limit=`) | 200 | 500, 503 |
| GET | `/api/history/<id>` | Full details of one analysis | 200 | 404 |
| DELETE | `/api/history/<id>` | Delete one analysis | 200 | 404 |
| GET | `/api/health` | Liveness check | 200 | - |

Errors always look like `{"success": false, "error": "Source code cannot be empty"}`.

### Example request

```bash
curl -X POST http://localhost:5000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"language":"python","source_code":"def f(n):\n    for i in range(n):\n        for j in range(n):\n            print(i, j)"}'
```

### Example response (201)

```json
{
  "success": true,
  "analysis": {
    "id": 1,
    "language": "python",
    "source_code": "def f(n): ...",
    "time_complexity": "O(n²)",
    "space_complexity": "O(1)",
    "confidence_level": "high",
    "confidence_note": "Heuristic estimate based on text patterns ...; it is not a mathematical proof. Only plain loop nesting was involved, which this analyzer handles best.",
    "explanation": "The function has two nested loops ...",
    "performance_issues": ["Nested loops with depth 2 make the runtime grow roughly as O(n^2)."],
    "optimization_suggestions": ["Check whether a hash map/set, sorting + two pointers, or prefix sums can replace the inner loop."],
    "detected_patterns": ["Line 2: loop (for) iterates over the input; nesting depth 1 -> O(n)", "Line 3: loop (for) iterates over the input; nesting depth 2 -> O(n²)"],
    "ai_status": "ok",
    "ai_note": "",
    "created_at": "2026-10-02T09:30:00+00:00"
  }
}
```
If Gemini fails, the response is still **201**, with `"ai_status": "unavailable"`, a rule-based explanation, and a
note that AI enhancement is temporarily unavailable.

## 8. Complexity analysis approach

The analyzer (`backend/services/complexity_analyzer.py`) never executes user code. Pipeline:

1. **Clean the text** - comments and string contents are blanked so `"for"` in a string is not a loop.
2. **Find loops** - `for`/`while`/`do` (braces or indentation), `.forEach/.map` callbacks (JS/Java) and Python
   comprehensions. Loops are arranged into a nesting tree.
3. **Classify each loop** - constant bounds -> O(1); a variable halved/doubled that controls the loop, or a
   binary-search pattern (`mid` computed, bounds moved to `mid`) -> O(log n); otherwise O(n).
4. **Combine** - nested loops multiply (n × n = n², n × log n = n log n). Sorting calls count as O(n log n).
5. **Recursion** - find functions that call themselves, inspect the call arguments:

   | Pattern | Estimate |
   |---|---|
   | one call, `n-1` | O(n) (× the function's own loop work) |
   | one call on a half (`n/2`, `mid`) | O(log n) |
   | two calls on halves (merge sort) | O(n log n) via the Master Theorem cases |
   | two calls, `n-1` / `n-2`, no memo | O(2^n) |
   | same, but `lru_cache` / `memo` found | O(n) |
   | calls on `.left` / `.right` / `.next` | O(n) (n = nodes) |
   | call inside a loop, no memo/visited | O(n!) (rough upper bound, low confidence) |
   | pivot/partition arguments | O(n log n) average (note about O(n²) worst case) |

6. **Helpers** - the cost of user-defined helper functions is multiplied by the loops that call them.
7. **Space** - recursion depth, arrays/lists sized by the input, 2-D structures, collections that grow inside loops,
   and list comprehensions.
8. **Rank** - the highest ranked candidate wins:
   `O(1) < O(log n) < O(n) < O(n log n) < O(n²) < O(n³) < O(2^n) < O(n!)`.

Each result carries a **confidence level** (`high`: only plain loops; `medium`: recursion, library calls or
callbacks involved; `low`: ambiguous recursion, unbounded loops) and a human-readable note.

The same pipeline is language independent: each language only provides a `LanguageProfile` (comment syntax, block
style, patterns for sorting, allocation and growth). Adding a language means adding one profile.

## 9. Limitations

- It is a **heuristic text analyzer**, not a compiler: no AST, no type information, no data-flow analysis.
- The input size is always assumed to be `n`; loops over different variables (`n`, `m`) are all treated as `n`.
- Loop bounds are not evaluated, so `for i in range(len(a))` and `for i in range(k)` both look linear.
- Library calls are unknown except for a short list (sorting, a few searches). Cost of `x in list`, regex, string
  operations, etc. is not modelled.
- Recursion is classified from argument patterns; unusual recursion can be misclassified.
- Average vs worst case (quick sort, hash maps) and amortized costs are not distinguished except via notes.
- Only Java, Python, JavaScript and C++ are supported, and only common coding styles.
- AI output can vary between runs and can be wrong, which is why the numbers come from the rule layer.
- Code is never executed, so runtime behaviour (dynamic dispatch, reflection) is invisible.

## 10. Future improvements

Authentication and user accounts (the `Analysis` model is ready for a `user_id`), Monaco editor, more languages,
AST-based analysis (`ast` for Python, tree-sitter for the rest), better recursion analysis (recurrence solving),
analysis comparison, complexity visualization with real measured runtimes, deployment (Render/Railway + Vercel),
database migrations with Alembic, CI/CD with GitHub Actions, rate limiting.

## 11. Testing

```bash
cd backend
pytest                       # or:  python -m unittest discover -s tests -t .
```
Details, manual test inputs and Postman cases: [`docs/TESTING.md`](docs/TESTING.md).

## 12. Screenshots

Add your own screenshots to `docs/screenshots/` and reference them here:

| Analyzer page | Results dashboard | History |
|---|---|---|
| `docs/screenshots/analyzer.png` | `docs/screenshots/results.png` | `docs/screenshots/history.png` |

## 13. Interview explanation

A 30-second pitch, architecture walk-through, technology choices, expected questions and honest limitations are in
[`INTERVIEW_GUIDE.md`](INTERVIEW_GUIDE.md).

## Licence

Educational / portfolio project. Add the licence of your choice.
