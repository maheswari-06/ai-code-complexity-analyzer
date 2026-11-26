# Testing strategy

Three levels, from cheapest to most realistic.

## 1. Automated tests (backend)
```bash
cd backend
pytest -v                                    # or: python -m unittest discover -s tests -t . -v
```
| File | What it covers | Needs |
|---|---|---|
| `tests/test_complexity_analyzer.py` | 27 snippets (single/nested/triple loops, log loops, binary search, recursion variants, sorting, space) | nothing |
| `tests/test_gemini_service.py` | JSON parsing (plain, fenced, noisy, invalid), missing key, timeout, network error, HTTP 429/500, empty candidates - the network is mocked | nothing |
| `tests/test_api.py` | the REST API end to end with Flask's test client on a temporary **SQLite** database; Gemini is faked | `pip install -r requirements.txt` |

`tests/__init__.py` points `DATABASE_URL` at a temporary SQLite file so the tests never touch PostgreSQL or the real
Gemini API.

## 2. Manual test matrix (UI or Postman)

| # | Scenario | Input | Expected |
|---|---|---|---|
| 1 | Valid source code | any example from "Try an example" | result dashboard, row appears in History |
| 2 | Empty source code | clear the editor, click Analyze | UI: "Please enter some source code..." (no request). API: 400 |
| 3 | Unsupported language | POST `{"language":"ruby",...}` | 400 + message |
| 4 | Single loop | `for x in a:\n    total += x` (Python) | `O(n)` / `O(1)` |
| 5 | Nested loops | `for (int i=0;i<n;i++) for (int j=0;j<n;j++) c++;` (Java) | `O(n²)` |
| 6 | Logarithmic loop | `while (n > 1) { n /= 2; }` (Java/C++) or `for (i=1;i<n;i*=2)` | `O(log n)` |
| 7 | Recursive function | `fib(n-1)+fib(n-2)` | `O(2^n)`, `O(n)` space, memoization suggestion |
| 8 | Gemini unavailable | remove/invalid `GEMINI_API_KEY`, restart backend | 201, yellow notice "AI enhancement is temporarily unavailable", rule-based explanation shown |
| 9 | Database unavailable | stop PostgreSQL (or wrong `DATABASE_URL`) and analyze | 503 "database is temporarily unavailable"; UI shows the message; no crash |

More inputs (expected results verified against the analyzer):

| Code | Language | Time | Space |
|---|---|---|---|
| binary search with `mid = (lo+hi)//2` | Python | `O(log n)` | `O(1)` |
| merge sort (`mergeSort` x2 + `merge` loop, `new int[...]`) | Java | `O(n log n)` | `O(n)` |
| `sort(v.begin(), v.end());` | C++ | `O(n log n)` | `O(n)` |
| triple loop matrix multiply with `[[0]*n for _ in range(n)]` | Python | `O(n³)` | `O(n²)` |
| `const fib = n => n<2 ? n : fib(n-1)+fib(n-2);` | JavaScript | `O(2^n)` | `O(n)` |
| `for i in range(10): ...` | Python | `O(1)` | `O(1)` |

Known weak spots to try on purpose (and discuss honestly): loops bounded by two different variables, `x in list`
inside a loop (flagged as a warning, not multiplied), mutual recursion, early `break` statements, dynamic
programming with unusual cache names.

## 3. Frontend checks
- Button is disabled and shows "Analyzing..." while the request runs; double clicks send one request.
- Stop the backend: the page shows "Cannot reach the server...".
- Open `/history`, click an item -> details page; delete -> item disappears.
- Resize to phone width: layout stacks, no horizontal page scroll.
- Keyboard: tab through the page; focus outline is visible.

## Postman tests
The collection contains test scripts (status code assertions). Run it with the Collection Runner after starting the
backend.
