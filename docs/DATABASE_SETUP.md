# Database setup (PostgreSQL + SQLAlchemy)

## 1. Install PostgreSQL
- Windows/macOS: installer from postgresql.org (or `brew install postgresql@16` on macOS)
- Ubuntu: `sudo apt install postgresql postgresql-contrib`

Make sure the server is running (`pg_isready` should print "accepting connections").

## 2. Create the database
```bash
psql -U postgres
```
```sql
CREATE DATABASE code_analyzer_db;
```
Optional dedicated user:
```sql
CREATE USER analyzer_user WITH PASSWORD 'choose_a_password';
GRANT ALL PRIVILEGES ON DATABASE code_analyzer_db TO analyzer_user;
\c code_analyzer_db
GRANT ALL ON SCHEMA public TO analyzer_user;
```

## 3. Configure the connection
In `backend/.env`:
```
DATABASE_URL=postgresql://analyzer_user:choose_a_password@localhost:5432/code_analyzer_db
```
Format: `postgresql://USER:PASSWORD@HOST:PORT/DATABASE`. Special characters in the password must be URL-encoded.

## 4. Create the tables
Nothing to run: `init_db()` (called in `create_app()`) executes `Base.metadata.create_all()`, which creates the
`analyses` table if it is missing. Verify:
```sql
\c code_analyzer_db
\dt
\d analyses
SELECT id, language, time_complexity, space_complexity, created_at FROM analyses ORDER BY id DESC LIMIT 5;
```
`create_all` never alters existing tables. If you change the model later, use **Alembic** migrations (future work) or
drop and recreate the table during development: `DROP TABLE analyses;`.

## 5. Table design: `analyses`
| Column | Type | Notes |
|---|---|---|
| id | integer, PK | auto increment |
| language | varchar(20) | java / python / javascript / cpp |
| source_code | text | |
| time_complexity | varchar(40) | e.g. `O(n²)` |
| space_complexity | varchar(40) | |
| confidence_level | varchar(10) | high / medium / low |
| confidence_note | text | |
| explanation | text | AI text, or rule-based fallback |
| performance_issues | json | list of strings |
| optimization_suggestions | json | list of strings |
| detected_patterns | json | what the rule engine found |
| ai_status | varchar(20) | `ok` or `unavailable` |
| ai_note | text | |
| created_at | timestamptz | UTC |

## 6. How it works (for interviews)
- **ORM**: Object-Relational Mapper. You work with Python objects; the ORM generates the SQL.
- **SQLAlchemy** is the standard Python ORM: it supports PostgreSQL, SQLite and others with the same model code
  (that is why the automated tests run on SQLite), builds parameterized queries (protection against SQL injection)
  and manages connection pooling.
- **Flask -> PostgreSQL**: route -> service -> `Session` -> `Engine` (connection pool) -> `psycopg2` driver -> PostgreSQL.
- **Object -> row**: `Analysis(language="java", ...)` is added to a session; `flush()/commit()` emits
  `INSERT INTO analyses (...) VALUES (...)`. Each attribute is a column; the lists become JSON values.
- **Sessions**: `session_scope()` opens one session per operation, commits on success, rolls back on error, always closes.

## 7. Future relationship (users)
```
User (id, name, email, password_hash)  1 ---- *  Analysis (..., user_id FK)
```
Add `user_id` as a nullable foreign key so existing rows stay valid, add `relationship()` on both sides and a login
mechanism (e.g. JWT). Deliberately not part of version 1.
