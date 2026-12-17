from pathlib import Path
import csv
import os
import yaml

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from jobhunt.cli import _load_env
from jobhunt.store import Store
from jobhunt import mailer
from fastapi.responses import HTMLResponse
import json
from dashboard_api.auth import install_auth

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
_load_env()

with open(ROOT / "config.yaml", encoding="utf-8") as f:
    CONFIG = yaml.safe_load(f) or {}

SEEN_FILE = CONFIG.get("seen_file", "seen.json")
DIGEST_FILE = CONFIG.get("digest_file", "out/digest.html")

app = FastAPI(title="PWP JobHunt API", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("DASHBOARD_ORIGIN", "http://localhost:5173")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

install_auth(app)

def get_store():
    return Store(SEEN_FILE)


class StatusUpdate(BaseModel):
    status: str


class EmailRequest(BaseModel):
    confirm: bool = False

class DraftUpdate(BaseModel):
    draft: dict


class SettingsUpdate(BaseModel):
    daily_job_search_enabled: bool
    daily_email_enabled: bool
    internship_monitor_enabled: bool



SETTINGS_FILE = ROOT / 'automation.json'
DEFAULT_SETTINGS = {
    'daily_job_search_enabled': True,
    'daily_email_enabled': True,
    'internship_monitor_enabled': True,
}

@app.get('/api/settings')
def get_settings():
    if not SETTINGS_FILE.exists():
        return DEFAULT_SETTINGS
    try:
        settings = json.loads(SETTINGS_FILE.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        raise HTTPException(500, 'Automation settings could not be read.')
    return {key: bool(settings.get(key, default)) for key, default in DEFAULT_SETTINGS.items()}

@app.put('/api/settings')
def update_settings(payload: SettingsUpdate):
    settings = payload.model_dump()
    temporary = SETTINGS_FILE.with_suffix('.tmp')
    temporary.write_text(json.dumps(settings, indent=2) + '\n', encoding='utf-8')
    temporary.replace(SETTINGS_FILE)
    return {'success': True, 'settings': settings}


@app.get("/api/student-opportunities")
def student_opportunities(status: str = "", search: str = ""):
    """Return official-source monitoring leads without implying they are open."""
    path = ROOT / "out" / "target_leads.csv"
    if not path.exists():
        return {
            "available": False,
            "total": 0,
            "summary": {},
            "opportunities": [],
            "message": "No official-source report found. Run python -m jobhunt.targets.",
        }

    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))

    opportunities = [
        row for row in rows
        if row.get("lead_type") == "STUDENT_OPPORTUNITY"
    ]
    # The monitor report is already deduplicated by organisation and lead URL;
    # retain defensive deduplication for older generated CSV files.
    unique = {}
    for row in opportunities:
        key = (
            (row.get("organisation") or "").strip().lower(),
            (row.get("lead_url") or "").strip().rstrip("/").lower(),
        )
        if key[1]:
            unique.setdefault(key, row)
    opportunities = list(unique.values())

    if status:
        opportunities = [row for row in opportunities if row.get("status") == status]
    if search:
        term = search.lower()
        opportunities = [
            row for row in opportunities
            if term in " ".join(str(row.get(key, "")) for key in (
                "organisation", "lead_title", "location", "opportunity_type"
            )).lower()
        ]

    summary = {}
    for row in rows:
        key = row.get("status") or "UNKNOWN"
        summary[key] = summary.get(key, 0) + 1

    return {
        "available": True,
        "total": len(opportunities),
        "summary": summary,
        "opportunities": opportunities,
        "checked_at": max((row.get("checked_at", "") for row in rows), default=""),
        "message": "Links require manual verification. The report does not confirm open vacancies.",
    }


@app.get("/api/student-opportunities")
def student_opportunities(status: str = "", search: str = ""):
    """Return official-source monitoring leads without implying they are open."""
    path = ROOT / "out" / "target_leads.csv"
    if not path.exists():
        return {
            "available": False,
            "total": 0,
            "summary": {},
            "opportunities": [],
            "message": "No official-source report found. Run python -m jobhunt.targets.",
        }

    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))

    opportunities = [
        row for row in rows
        if row.get("lead_type") == "STUDENT_OPPORTUNITY"
    ]
    # The monitor report is already deduplicated by organisation and lead URL;
    # retain defensive deduplication for older generated CSV files.
    unique = {}
    for row in opportunities:
        key = (
            (row.get("organisation") or "").strip().lower(),
            (row.get("lead_url") or "").strip().rstrip("/").lower(),
        )
        if key[1]:
            unique.setdefault(key, row)
    opportunities = list(unique.values())

    if status:
        opportunities = [row for row in opportunities if row.get("status") == status]
    if search:
        term = search.lower()
        opportunities = [
            row for row in opportunities
            if term in " ".join(str(row.get(key, "")) for key in (
                "organisation", "lead_title", "location", "opportunity_type"
            )).lower()
        ]

    summary = {}
    for row in rows:
        key = row.get("status") or "UNKNOWN"
        summary[key] = summary.get(key, 0) + 1

    return {
        "available": True,
        "total": len(opportunities),
        "summary": summary,
        "opportunities": opportunities,
        "checked_at": max((row.get("checked_at", "") for row in rows), default=""),
        "message": "Links require manual verification. The report does not confirm open vacancies.",
    }


@app.get("/api/drafts")
def list_drafts():
    store = get_store()
    results = []

    for job_id, row in store.data.items():
        draft = row.get("draft") or {}
        if draft:
            results.append({
                "job_id": job_id,
                "company": row.get("company"),
                "title": row.get("title"),
                "score": row.get("score"),
                "draft": draft,
            })

    return {"total": len(results), "drafts": results}


@app.patch("/api/jobs/{job_id}/draft")
def update_draft(job_id: str, payload: DraftUpdate):
    store = get_store()

    if job_id not in store.data:
        raise HTTPException(404, "Job not found")

    store.data[job_id]["draft"] = payload.draft
    store.save()
    store.export_csv(CONFIG.get("tracker_csv", "out/tracker.csv"))

    return {"success": True, "job_id": job_id}
@app.get("/api/health")
def health():
    return {"status": "ok", "application": "PWP JobHunt"}


@app.get("/api/dashboard")
def dashboard():
    store = get_store()
    jobs = list(store.data.values())

    return {
        "stats": {
            **store.stats(),
            "eligible": sum(
                1 for j in jobs if j.get("eligibility") == "eligible"
            ),
            "review": sum(
                1 for j in jobs if j.get("eligibility") == "unclear"
            ),
            "high_match": sum(
                1 for j in jobs
                if isinstance(j.get("score"), (int, float))
                and j["score"] >= 7
            ),
        },
        "recent_jobs": sorted(
            [
                {"job_id": job_id, **row}
                for job_id, row in store.data.items()
            ],
            key=lambda j: j.get("first_seen", ""),
            reverse=True,
        )[:8],
    }


@app.get("/api/jobs")
def jobs(
    search: str = "",
    status: str = "",
    eligibility: str = "",
    min_score: float = Query(0, ge=0, le=10),
):
    store = get_store()
    results = []

    for job_id, row in store.data.items():
        item = {"job_id": job_id, **row}

        if search and search.lower() not in " ".join([
            str(item.get("company", "")),
            str(item.get("title", "")),
            str(item.get("location", "")),
        ]).lower():
            continue

        current_status = item.get(
            "application_status",
            "Applied" if item.get("applied") else "Not Applied"
        )

        if status and current_status != status:
            continue

        if eligibility and item.get("eligibility") != eligibility:
            continue

        score = item.get("score")
        if not isinstance(score, (int, float)) or score < min_score:
            continue

        item["application_status"] = current_status
        results.append(item)

    results.sort(
        key=lambda j: j.get("first_seen", ""),
        reverse=True
    )

    return {"total": len(results), "jobs": results}


@app.patch("/api/jobs/{job_id}/status")
def update_status(job_id: str, payload: StatusUpdate):
    allowed = {
        "Not Applied",
        "Interested",
        "Applied",
        "Interview",
        "Rejected",
        "Offer",
    }

    if payload.status not in allowed:
        raise HTTPException(400, "Invalid application status")

    store = get_store()

    if job_id not in store.data:
        raise HTTPException(404, "Job not found")

    row = store.data[job_id]
    row["application_status"] = payload.status
    row["applied"] = payload.status in {
        "Applied", "Interview", "Rejected", "Offer"
    }

    if row["applied"] and not row.get("applied_on"):
        from datetime import datetime, timezone
        row["applied_on"] = datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        )

    if payload.status == "Not Applied":
        row["applied_on"] = None

    store.save()
    store.export_csv(CONFIG.get("tracker_csv", "out/tracker.csv"))

    return {
        "success": True,
        "job_id": job_id,
        "status": payload.status,
    }


@app.get("/api/email/status")
def email_status():
    required = ["SMTP_USER", "SMTP_PASS"]
    missing = [key for key in required if not os.getenv(key)]

    return {
        "configured": not missing,
        "missing": missing,
        "host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
        "port": os.getenv("SMTP_PORT", "587"),
        "recipient_configured": bool(os.getenv("MAIL_TO")),
    }


@app.get("/api/email/preview", response_class=HTMLResponse)
def email_preview():
    path = ROOT / DIGEST_FILE

    if not path.exists():
        raise HTTPException(404, "No digest found. Run the job pipeline first.")

    return HTMLResponse(
        content=path.read_text(encoding="utf-8")
    )

@app.post("/api/email/test")
def email_test(payload: EmailRequest):
    if not payload.confirm:
        raise HTTPException(400, "Confirmation required.")

    try:
        return mailer.test_connection()
    except Exception as exc:
        raise HTTPException(
            500,
            f"SMTP test failed: {type(exc).__name__}: {exc}"
        )


@app.post("/api/email/send")
def send_digest(payload: EmailRequest):
    if not payload.confirm:
        raise HTTPException(
            400,
            "Explicit confirmation is required to send the digest."
        )

    path = ROOT / DIGEST_FILE

    if not path.exists():
        raise HTTPException(404, "No digest found.")

    try:
        html = path.read_text(encoding="utf-8")
        mailer.send("PWP JobHunt - Opportunity Digest", html)
        return {"success": True, "message": "Digest email sent."}
    except Exception as exc:
        raise HTTPException(
            500,
            f"Email delivery failed: {type(exc).__name__}: {exc}"
        )
