"""
Project Echo - small backend (proxy) between the web page and n8n.

Why it exists: the n8n webhooks are protected by a secret header (x-echo-secret).
A browser page cannot keep a secret, so this server holds it instead. The page
talks to THIS server; this server talks to n8n.

   browser  ->  /api/ask, /api/ingest, /api/discover  ->  n8n webhooks (with the secret)

It also serves index.html, so the page and the API share one address (no CORS needed).
Run locally:  python server.py     then open http://127.0.0.1:8000
"""
import os
import secrets
import time
import collections
from pathlib import Path

import requests
from dotenv import load_dotenv
from flask import Flask, Response, jsonify, request, send_file

load_dotenv()

N8N_BASE_URL = os.environ.get("N8N_BASE_URL", "").rstrip("/")        # e.g. https://you.app.n8n.cloud/webhook
ECHO_SECRET = os.environ.get("ECHO_SECRET", "")                      # must match n8n Header Auth value
APP_PASSWORD = os.environ.get("APP_PASSWORD", "")                    # optional: password to open the site
RATE_LIMIT_PER_MIN = int(os.environ.get("RATE_LIMIT_PER_MIN", "20"))  # per visitor IP
MAX_BODY_BYTES = int(os.environ.get("MAX_BODY_BYTES", "300000"))

HERE = Path(__file__).resolve().parent

# Only these three endpoints are forwarded. Nothing else can be reached through this server.
ROUTES = {
    "ingest":    {"path": "echo-ingest",   "timeout": 170},
    "ask":       {"path": "echo-ask",      "timeout": 90},
    "discover":  {"path": "echo-discover", "timeout": 90},
    "documents": {"path": "echo-docs",     "timeout": 30},
}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_BODY_BYTES

if os.environ.get("TRUST_PROXY") == "1":
    # Set this when running behind a load balancer (AWS App Runner, ALB, nginx...)
    # so the rate limit sees the real visitor IP.
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)

_hits = collections.defaultdict(collections.deque)   # ip -> recent request times (in memory)


def error(message, status):
    return jsonify({"error": message}), status


@app.before_request
def require_login():
    """Optional HTTP Basic login for the whole site (username can be anything)."""
    if not APP_PASSWORD:
        return None
    auth = request.authorization
    if auth and auth.password and secrets.compare_digest(auth.password.encode(), APP_PASSWORD.encode()):
        return None
    return Response("Login required", 401, {"WWW-Authenticate": 'Basic realm="Project Echo"'})


def check_rate_limit():
    ip = request.remote_addr or "unknown"
    now = time.monotonic()
    q = _hits[ip]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= RATE_LIMIT_PER_MIN:
        return error("Too many requests. Please wait a minute and try again.", 429)
    q.append(now)
    return None


def text_field(data, key, limit, required=False):
    v = data.get(key)
    v = None if v is None else str(v)[:limit]
    if required and (v is None or not v.strip()):
        raise ValueError(f"'{key}' is required")
    return v


def build_payload(name, d):
    """Keep only the fields n8n expects, with sane length limits."""
    if name == "ask":
        return {
            "question": text_field(d, "question", 2000, required=True),
            "session_id": text_field({"s": d.get("session_id") or "default"}, "s", 64),
            "project": text_field(d, "project", 100),
        }
    if name == "discover":
        # accept the old field name "issue" too
        d = {**d, "issue_text": d.get("issue_text") or d.get("issue")}
        return {
            "issue_text": text_field(d, "issue_text", 8000, required=True),
            "project": text_field(d, "project", 100),
        }
    # ingest
    return {
        "title": text_field(d, "title", 300, required=True),
        "text": text_field(d, "text", 100000, required=True),
        "project": text_field(d, "project", 100),
        "author": text_field(d, "author", 100),
        "doc_date": text_field(d, "doc_date", 10),
        "source_type": text_field(d, "source_type", 40) or "note",
    }


@app.get("/")
def home():
    return send_file(HERE / "index2.html")      # serve this one file only, never the folder


@app.get("/api/health")
def health():
    return jsonify({"ok": True, "backend": "echo", "configured": bool(N8N_BASE_URL)})


@app.post("/api/<name>")
def forward(name):
    route = ROUTES.get(name)
    if route is None:
        return error("Unknown endpoint", 404)
    limited = check_rate_limit()
    if limited:
        return limited
    if not N8N_BASE_URL:
        return error("Backend is not configured: N8N_BASE_URL is missing.", 500)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error("Request body must be a JSON object.", 400)
    try:
        payload = build_payload(name, data)
    except ValueError as e:
        return error(str(e), 400)

    headers = {"Content-Type": "application/json"}
    if ECHO_SECRET:
        headers["x-echo-secret"] = ECHO_SECRET
    try:
        r = requests.post(f"{N8N_BASE_URL}/{route['path']}", json=payload, headers=headers,
                          timeout=(10, route["timeout"]), allow_redirects=False)
    except requests.Timeout:
        return error("n8n took too long to answer. Try again in a moment.", 504)
    except requests.RequestException:
        return error("Could not reach n8n. Check N8N_BASE_URL.", 502)

    if r.status_code in (401, 403):
        return error("n8n rejected this server's secret. ECHO_SECRET must match the Header Auth credential.", 502)
    if r.status_code == 404:
        return error("n8n webhook not found. Check N8N_BASE_URL and that the workflow is published.", 502)
    if r.status_code >= 400:
        return error(f"n8n returned an error (HTTP {r.status_code}). Check the execution log in n8n.", 502)
    try:
        return jsonify(r.json())
    except ValueError:
        return jsonify({"output": r.text[:2000]})


if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8000")), threaded=True)