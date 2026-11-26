# Architecture and code walkthrough

## Request flow: what happens when the user clicks "Analyze Code"
1. `Home.jsx` validates (language selected, code not empty), sets `loading = true`, calls `analyzeCode()`.
2. `services/api.js` sends `POST http://localhost:5000/api/analyze` with Axios (JSON body).
3. The browser first checks CORS; Flask-CORS answers with `Access-Control-Allow-Origin` for `localhost:5173`.
4. `routes/analysis_routes.py` parses JSON and calls `validate_analyze_request()` (400 on bad input).
5. `services/analysis_service.py` runs **Layer 1** `analyze_code()` (no network): estimate + confidence + patterns.
6. It then calls **Layer 2** `get_ai_insights()` (Gemini). On any failure it records `ai_status = "unavailable"` and
   continues with the rule-based explanation.
7. The merged result is saved with SQLAlchemy (`Analysis` row -> `INSERT`), then returned as JSON with status 201.
8. Axios resolves, `setResult(...)` updates React state, React re-renders `AnalysisResult`.

## Layers and responsibilities
| Layer | Files | Rule |
|---|---|---|
| Presentation | `frontend/src/pages`, `components` | no HTTP details, no business rules |
| HTTP client | `frontend/src/services/api.js` | the only code that knows URLs and error shapes |
| Routes | `backend/routes/*` | HTTP only: parse, validate, choose status code |
| Services | `backend/services/*` | business logic; no Flask objects |
| Persistence | `backend/models`, `backend/database` | ORM model + sessions |
| Config | `backend/config.py` | the only code that reads environment variables |

## Backend files
| File | Responsibility | Important parts |
|---|---|---|
| `app.py` | create the Flask app, CORS, tables, blueprints, JSON error handlers | `create_app()`; the CORS comment explains origins; DB failure at start-up is logged, not fatal |
| `config.py` | settings from `.env` via python-dotenv | limits (`MAX_SOURCE_CODE_CHARS`), supported languages, `AI_REQUIRED` |
| `database/db.py` | engine, session factory, `Base`, `init_db`, `session_scope` | `session_scope` = commit / rollback / close in one place |
| `models/analysis.py` | table `analyses` | JSON columns for lists; `to_dict()` / `to_summary()` |
| `utils/validators.py` | validate the request body | raises `ValidationError` -> 400 |
| `utils/responses.py` | `{"success": false, "error": ...}` | one shape for all errors |
| `routes/analysis_routes.py` | `POST /api/analyze` | maps exceptions to 400 / 503 / 500 |
| `routes/history_routes.py` | list / get / delete | 404 handling, `limit` clamp |
| `services/analysis_service.py` | orchestrates the workflow | graceful degradation when Gemini fails |
| `services/gemini_service.py` | Gemini REST call, prompt, safe parsing | key in header, timeouts, `GeminiUnavailableError`, prompt-injection note |
| `services/complexity_analyzer.py` | the heuristic engine | see below |

### Inside `complexity_analyzer.py`
- `Complexity` value object: `n^power * (log n)^log_power`, `exp`, `fact`; `__mul__` multiplies nested work;
  `sort_key` gives the ranking `O(1) < ... < O(n!)`.
- `LanguageProfile` + `LANGUAGE_PROFILES`: everything language specific (comment syntax, block style, patterns).
- `strip_comments_and_strings`: keeps offsets so line numbers stay correct.
- Loop extraction (`_extract_brace_loops`, `_extract_indent_loops`) -> `LoopNode` tree (`_build_loop_tree`).
- `_classify_loop`: constant / log / binary search / linear.
- `_extract_functions`, `_find_self_calls`, `_analyze_recursion`: recursion rules.
- `analyze_code`: collects candidates (loops, sorts, recursion, helper calls, space) and takes the maximum.

## Frontend files
| File | Responsibility |
|---|---|
| `main.jsx` | mounts React, wraps the app in `BrowserRouter` |
| `App.jsx` | navbar + routes + footer disclaimer |
| `pages/Home.jsx` | state (`language`, `code`, `loading`, `error`, `result`), validation, calls the API |
| `pages/History.jsx` | `useEffect` loads the list; delete with confirmation |
| `pages/HistoryDetail.jsx` | loads one analysis from the `:id` route parameter |
| `components/CodeInput.jsx` | code-editor look: line-number gutter synced with the textarea scroll |
| `components/LanguageSelector.jsx` | controlled `<select>` |
| `components/AnalysisResult.jsx` | renders one analysis (cards, notices, disclaimer) |
| `components/ComplexityCard.jsx` / `ComplexityCurve.jsx` | value + colour tone + growth curve |
| `components/Suggestions.jsx` | reusable titled list |
| `components/Loading.jsx` | accessible spinner |
| `services/api.js` | Axios instance, 4 endpoint functions, `getErrorMessage` |
| `utils/complexity.js` | parse labels, names, tones, curve points |
