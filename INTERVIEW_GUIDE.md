# Interview guide - AI Code Complexity Analyzer

## 1. 30-second introduction
"I built a full-stack web app that estimates the time and space complexity of code. A Python rule-based analyzer
inspects loops, nesting and recursion and produces the estimate with a confidence level. Then Google Gemini explains
the result in beginner-friendly language and suggests optimizations. Everything is saved in PostgreSQL, and a React
dashboard shows results and history. I deliberately did not let the AI decide the complexity: the numbers are
reproducible and explainable, and the AI is an enhancement layer that can fail without breaking the app."

## 2. Architecture
```
React (Vite) -> Axios -> Flask REST API -> Analysis service
                                             |-> Rule-based analyzer (Layer 1)
                                             |-> Gemini service (Layer 2, optional)
                                             |-> SQLAlchemy -> PostgreSQL
                         <- JSON <-
React state update -> UI re-renders
```
- Routes handle HTTP only; services hold logic; models handle persistence; config reads env vars.
- The API key stays on the server; the browser only talks to Flask.

## 3. Technology choices
| Choice | Why |
|---|---|
| React (vs plain JS) | state-driven UI: changing `loading/error/result` re-renders the right parts; reusable components |
| Vite | fast dev server and build |
| Axios | JSON handling, timeouts, uniform error object (`error.response`) |
| Flask | small and explicit; easy to explain each layer; enough for a REST API |
| PostgreSQL | reliable relational DB, native JSON columns for lists, realistic production choice |
| SQLAlchemy ORM | objects instead of raw SQL, parameterized queries (SQL-injection safe), pooling, same model works on SQLite in tests |
| Gemini API | generates natural-language explanations; called from the backend with a structured prompt and JSON output |

## 4. API flow for "Analyze Code"
Validate on the frontend -> `POST /api/analyze` -> CORS check -> backend validation (400) -> rule-based analysis ->
Gemini call (failure = fallback) -> save row -> 201 JSON -> `setResult` -> re-render. See `docs/ARCHITECTURE.md`.

## 5. Why Gemini is only an enhancement
- LLMs can state wrong complexities confidently and answers vary between runs; they cannot be unit tested.
- The rule engine is deterministic, testable and can show *why* (the "How the analyzer reached this estimate" panel).
- The prompt includes the rule result and says "do not contradict without explaining" and "do not claim certainty".
- If Gemini times out, hits quota or returns invalid JSON, the user still gets the estimate (`ai_status = unavailable`).
- User code is treated as data in the prompt (basic prompt-injection mitigation); output is parsed and size-limited.

## 6. How the complexity analysis works
Strip comments/strings -> find loops and build a nesting tree -> classify each loop (constant, log, binary search,
linear) -> multiply along nesting -> add recursion rules (look at call arguments: `n-1`, `n/2`, `mid`, `.left`) ->
add sort calls and helper-function costs -> compute space (stack depth, allocations, growing collections) -> pick the
highest-ranked candidate. Confidence is lowered when recursion is ambiguous or loops are unbounded.

Example talking point: `fib(n-1) + fib(n-2)`: two call sites in the same statement, argument shrinks by a constant,
no memoization found -> O(2^n). With `@lru_cache` -> O(n).

## 7. Limitations (say these before they ask)
- Cannot determine arbitrary program complexity (that is undecidable in general); results are estimates.
- Text heuristics, not an AST: unusual structures can be misread.
- Input size is always `n`; two different bounds (`n`, `m`) are not distinguished.
- Library call costs are mostly unknown; average vs worst case is not modelled.
- AI answers vary. Only 4 languages. Code is never executed. No compiler-level analysis.

## 7b. Likely follow-up questions
- *Why not just ask Gemini?* Reproducibility, testability, explainability, cost, and graceful degradation.
- *How do you handle Gemini failing?* `GeminiUnavailableError` -> fallback explanation, 201 with `ai_status`, optional 503 via `AI_REQUIRED`.
- *Why CORS?* Different ports = different origins; the browser blocks reads without `Access-Control-Allow-Origin`.
- *Where is the API key?* In `backend/.env`, git-ignored; `VITE_*` variables are public so never used for secrets.
- *How would you add a language?* Add a `LanguageProfile` (comments, block style, patterns).
- *How do you test it?* Unit tests for analyzer and Gemini parsing (network mocked), API tests on SQLite, manual matrix.
- *What would you do next?* AST-based analysis, recurrence solving, auth, Alembic, CI, deployment.

## 8. Future improvements
Authentication and user accounts (`user_id` FK, one user -> many analyses), Monaco editor, more languages, AST-based
analysis, better recursion analysis, analysis comparison, complexity visualization with measured runtimes,
deployment, more unit tests, CI/CD (GitHub Actions), Alembic migrations, rate limiting.
