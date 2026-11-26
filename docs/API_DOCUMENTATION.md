# API documentation

Base URL (development): `http://localhost:5000`
All bodies are JSON. Header for requests with a body: `Content-Type: application/json`.
No authentication in version 1.

## Status codes
| Code | Meaning |
|---|---|
| 200 | Successful GET / DELETE |
| 201 | Analysis created |
| 400 | Invalid request (bad JSON, empty code, unsupported language, code too long) |
| 404 | Analysis (or route) not found |
| 413 | Request body too large |
| 500 | Unexpected server / database error |
| 503 | Database unavailable, or AI unavailable when `AI_REQUIRED=true` |

Every error: `{"success": false, "error": "<message>"}`.

---

## 1. Analyze code
`POST /api/analyze`

**Request**
```json
{
  "language": "java",
  "source_code": "for (int i = 0; i < n; i++) { for (int j = 0; j < n; j++) { sum += i * j; } }"
}
```
`language`: `java`, `python`, `javascript`, `cpp` (case-insensitive). `source_code`: non-empty, max 20,000 characters.

**Workflow**: validate -> rule-based analysis -> Gemini (optional) -> save -> respond.

**Response 201**
```json
{
  "success": true,
  "analysis": {
    "id": 12,
    "language": "java",
    "source_code": "...",
    "time_complexity": "O(n²)",
    "space_complexity": "O(1)",
    "confidence_level": "high",
    "confidence_note": "Heuristic estimate based on text patterns ...",
    "explanation": "...",
    "performance_issues": ["Nested loops with depth 2 ..."],
    "optimization_suggestions": ["..."],
    "detected_patterns": ["Line 1: loop (for) ... -> O(n)"],
    "ai_status": "ok",
    "ai_note": "",
    "created_at": "2026-10-02T09:30:00+00:00"
  }
}
```
When Gemini fails (no key, timeout, quota, invalid output) the status is still **201** with
`"ai_status": "unavailable"` and `"ai_note": "AI enhancement is temporarily unavailable, ..."`; the explanation is
the rule-based one.

**Errors**
| Status | Body |
|---|---|
| 400 | `{"success": false, "error": "Source code cannot be empty"}` |
| 400 | `{"success": false, "error": "Unsupported language 'ruby'. Supported languages: java, python, javascript, cpp"}` |
| 400 | `{"success": false, "error": "Request body must be valid JSON"}` |
| 503 | `{"success": false, "error": "The database is temporarily unavailable. Please try again later."}` |
| 503 | `{"success": false, "error": "The AI service is temporarily unavailable. Please try again later."}` (only if `AI_REQUIRED=true`) |
| 500 | `{"success": false, "error": "Unexpected server error while analysing the code"}` |

---

## 2. List history
`GET /api/history?limit=50` (`limit` optional, 1-200, default 50)

**Response 200**
```json
{
  "success": true,
  "count": 2,
  "analyses": [
    {
      "id": 12,
      "language": "java",
      "time_complexity": "O(n²)",
      "space_complexity": "O(1)",
      "code_preview": "for (int i = 0; i < n; i++) {\n  for (int j = 0; j < n; j++) {",
      "created_at": "2026-10-02T09:30:00+00:00"
    }
  ]
}
```
Newest first. `code_preview` is the first 3 lines.

## 3. Get one analysis
`GET /api/history/<id>`

- **200**: `{"success": true, "analysis": { ...full object as above... }}`
- **404**: `{"success": false, "error": "Analysis with id 99 was not found"}`

## 4. Delete an analysis
`DELETE /api/history/<id>`

- **200**: `{"success": true, "message": "Analysis 12 deleted"}`
- **404**: `{"success": false, "error": "Analysis with id 12 was not found"}`

## 5. Health
`GET /api/health` -> `200 {"status": "ok", "ai_configured": true}` (never returns the key).

---

# Postman

Import `postman/AI_Code_Complexity_Analyzer.postman_collection.json` (collection variable `baseUrl` =
`http://localhost:5000`, `analysisId` = an id returned by a previous call). The requests are:

| # | Name | Method | URL | Headers | Body | Expected |
|---|---|---|---|---|---|---|
| 1 | Analyze - nested loops | POST | `{{baseUrl}}/api/analyze` | `Content-Type: application/json` | `{"language":"java","source_code":"for(int i=0;i<n;i++){for(int j=0;j<n;j++){c++;}}"}` | 201, `time_complexity` = `O(n²)` |
| 2 | Analyze - empty code | POST | `{{baseUrl}}/api/analyze` | same | `{"language":"java","source_code":""}` | 400 |
| 3 | Analyze - unsupported language | POST | `{{baseUrl}}/api/analyze` | same | `{"language":"ruby","source_code":"puts 1"}` | 400 |
| 4 | Analyze - invalid JSON | POST | `{{baseUrl}}/api/analyze` | same | `not json` | 400 |
| 5 | Analyze - recursion | POST | `{{baseUrl}}/api/analyze` | same | `{"language":"python","source_code":"def fib(n):\n    if n < 2:\n        return n\n    return fib(n-1) + fib(n-2)"}` | 201, `O(2^n)` |
| 6 | List history | GET | `{{baseUrl}}/api/history` | - | - | 200 |
| 7 | Get analysis | GET | `{{baseUrl}}/api/history/{{analysisId}}` | - | - | 200 / 404 |
| 8 | Delete analysis | DELETE | `{{baseUrl}}/api/history/{{analysisId}}` | - | - | 200 / 404 |
| 9 | Health | GET | `{{baseUrl}}/api/health` | - | - | 200 |

The "Analyze" requests contain a small Postman test script that checks the status code and (for 201) stores
`analysis.id` into `analysisId`.
