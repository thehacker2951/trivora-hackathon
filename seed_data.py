import time
import requests

WEBHOOK_URL = "https://hacker2951.app.n8n.cloud/webhook/echo-ingest"
ECHO_SECRET = ""  # Leave empty if Header Auth is off, or paste your x-echo-secret

projects = ["Alpha", "Beta", "Gamma", "Delta", "Infra", "Security"]
topics = [
    ("Redis Timeout Postmortem", "postmortem", "API threw 504 Gateway Timeout under load. Root cause: Redis max_connections stuck at 10. Fix: increased pool to 50 and set 3s socket_timeout."),
    ("Database Migration Decision", "decision", "Moved primary reporting service from MongoDB to PostgreSQL due to complex JOIN queries and transaction requirements. Replaces earlier NoSQL decision."),
    ("API Key Rotation Policy", "policy", "All production API keys must rotate every 30 days. Automated gateway revocation applies to expired keys."),
    ("Legacy Batch Ops Guide", "policy", "Legacy nightly reporting scripts require 180-day API key rotation to avoid breaking scheduled cron jobs."),
    ("Storage Vendor Review", "decision", "Migrated customer object storage from CloudFast to AWS S3 following June outages. No new services may use CloudFast."),
]

headers = {"Content-Type": "application/json"}
if ECHO_SECRET:
    headers["x-echo-secret"] = ECHO_SECRET

doc_count = 0
for i in range(1, 26):
    proj = projects[i % len(projects)]
    title_base, src_type, core_fact = topics[i % len(topics)]
    
    # Build ~50 lines per document (25 docs x 50 lines = ~1,250 lines total)
    lines = [
        f"DOCUMENT #{i:02d}: {proj} - {title_base}",
        f"Date: 2026-{(i % 12) + 1:02d}-15 | Team: {proj} Engineering",
        "-" * 60,
        f"Executive Summary: {core_fact}",
        ""
    ]
    for step in range(1, 46):
        lines.append(
            f"[Log {step:02d}] {proj} team reviewed system metrics, latency percentiles, and deployment checklists related to {title_base.lower()}. "
            f"Confirmed alignment with sprint milestone M{step % 5 + 1} and recorded follow-up action items for engineering review."
        )

    payload = {
        "title": f"{i:02d}_{proj}_{title_base.replace(' ', '_')}.txt",
        "project": proj,
        "author": f"{proj} Lead",
        "doc_date": f"2026-{(i % 12) + 1:02d}-15",
        "source_type": src_type,
        "text": "\n".join(lines)
    }

    r = requests.post(WEBHOOK_URL, json=payload, headers=headers, timeout=90)
    doc_count += 1
    print(f"[{doc_count}/25] {payload['title']} -> HTTP {r.status_code}: {r.text[:100]}")
    time.sleep(5)  # 5-second pause to stay safely under Gemini free-tier rate limits