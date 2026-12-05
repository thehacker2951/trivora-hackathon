#!/bin/bash
# Usage: ./test_ingest.sh http://localhost:5678/webhook   (use /webhook-test while testing in the editor)
BASE="${1:-http://localhost:5678/webhook}"
SECRET="5cb9cc769739aae9d450c7c4e60e8119e06e0d8aad6b57ed"

post() { curl -s -X POST "$BASE/echo-ingest" -H "Content-Type: application/json" -H "x-echo-secret: $SECRET" -d "$1"; echo; }

post '{"title":"Alpha Kickoff Meeting","project":"Alpha","author":"Meera","doc_date":"2026-01-10","source_type":"transcript",
"text":"Kickoff meeting for Project Alpha. The team decided to use MongoDB as the main database because the data model is flexible and the schema is expected to change often. Meera will own the backend. The launch is planned for June."}'

post '{"title":"Alpha Architecture Review","project":"Alpha","author":"Ravi","doc_date":"2026-03-05","source_type":"report",
"text":"After load testing, the team decided to move Project Alpha from MongoDB to PostgreSQL. Reason: reporting queries needed joins and transactions, and MongoDB performance was poor for them. This replaces the earlier decision to use MongoDB. Ravi will lead the migration."}'

post '{"title":"Alpha Incident Postmortem: API Timeouts","project":"Alpha","author":"Ravi","doc_date":"2026-04-20","source_type":"report",
"text":"Incident: the Alpha API returned timeout errors under load. Root cause: the database connection pool was limited to 10 connections and requests queued up. Fix: increased the pool size to 50 and added a 5 second connection timeout with retry. After the fix, timeouts disappeared in load tests."}'

post '{"title":"Alpha Release Plan","project":"Alpha","author":"Meera","doc_date":"2026-04-25","source_type":"report",
"text":"The Alpha release date is fixed for 30 June. The public API will use version v2."}'

post '{"title":"Alpha Status Update","project":"Alpha","author":"Meera","doc_date":"2026-05-02","source_type":"note",
"text":"Status update: the Alpha release date is now 15 July because of the database migration. The public API will use version v3."}'

echo "Ingest done. Now test discovery with a different project:"
curl -s -X POST "$BASE/echo-discover" -H "Content-Type: application/json" -H "x-echo-secret: $SECRET" \
 -d '{"project":"Beta","issue_text":"Our Beta service keeps throwing request timeout errors when many users connect at the same time. The database seems slow to respond."}'
echo
echo "And a question:"
curl -s -X POST "$BASE/echo-ask" -H "Content-Type: application/json" -H "x-echo-secret: $SECRET" \
 -d '{"session_id":"s1","project":"Alpha","question":"Why did we move away from MongoDB?"}'
echo