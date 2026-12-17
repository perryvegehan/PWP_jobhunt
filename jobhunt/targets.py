"""Monitor configured official organisation pages and export student leads.

This is a link monitor, not a vacancy crawler. It never infers that an
application is open from a link title. All detected leads require review.
"""
from __future__ import annotations

import argparse
import csv
import re
import ssl
import sys
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse, urldefrag
import requests

import yaml

STUDENT_KEYWORDS = re.compile(
    r"\b(internships?|summer\s+training|winter\s+training|"
    r"student\s+(?:opportunit\w*|internships?|projects?|training)|"
    r"apprenticeships?|apprentice\s+training|engagement\s+of\s+apprentices?|"
    r"students?\s+endeavour|project\s+trainees?|student\s+trainees?|"
    r"graduate\s+apprentices?|research\s+opportunit\w*|"
    r"undergraduate\s+research|summer\s+research|winter\s+research|"
    r"student\s+project\s+opportunit\w*)\b", re.IGNORECASE,
)
GENERAL_KEYWORDS = re.compile(
    r"\b(careers?|jobs?|vacanc(?:y|ies)|recruitment|openings?|"
    r"opportunit(?:y|ies)|research\s+opportunit\w*)\b", re.IGNORECASE,
)
NOISE_KEYWORDS = re.compile(
    r"\b(shortlisted|provisionally\s+selected|selected\s+list|selection\s+list|"
    r"interview|cut[\s-]?off|merit\s+list|results?|admit\s+card|"
    r"document\s+verification|exam\s+date|answer\s+key|"
    r"corrigendum|corrigenda?|radio\s+scripts?|selected\s+for\s+.*"
    r"(?:training|internship|apprenticeship)|latest\s+on\s+.*scheme|"
    r"recruitment\s+methodology|career\s+progression|research\s+publications?|"
    r"student\s+reports?)\b", re.IGNORECASE,
)
URL_KEYS = ("careers_url", "career_url", "internship_url", "opportunities_url",
            "opportunity_url", "website", "url", "official_url", "apply_url")
USER_AGENT = "Mozilla/5.0 (compatible; PWP-JobHunt-StudentMonitor/3.0)"
OUTPUT_COLUMNS = [
    "organisation", "category", "location", "source_type", "source_url",
    "lead_title", "lead_url", "lead_type", "opportunity_type",
    "application_status", "deadline", "eligibility", "verification_source",
    "last_verified", "status", "checked_at", "note",
]


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self._href = None
        self._text = []
        self._inside_anchor = False

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self._href = dict(attrs).get("href")
            self._text = []
            self._inside_anchor = True

    def handle_data(self, data):
        if self._inside_anchor:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._inside_anchor:
            label = " ".join(" ".join(self._text).split())
            if self._href:
                self.links.append((self._href, label))
            self._href, self._text, self._inside_anchor = None, [], False




def load_targets(path: str) -> list[dict]:
    file = Path(path)
    if not file.exists():
        raise FileNotFoundError(f"Targets file not found: {file}")
    data = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
    targets = data.get("targets", [])
    if not isinstance(targets, list):
        raise ValueError("targets.yaml must contain a list under 'targets'")
    return [item for item in targets if isinstance(item, dict)]


def get_target_sources(target: dict) -> list[dict]:
    """Return normalized sources; supports new sources[] and legacy URL keys."""
    raw = target.get("sources")
    sources = []
    if isinstance(raw, list):
        for index, item in enumerate(raw, start=1):
            if not isinstance(item, dict):
                continue
            url = item.get("url") or item.get("careers_url")
            if isinstance(url, str) and url.strip().startswith(("https://", "http://")):
                sources.append({
                    "type": str(item.get("type") or item.get("name") or f"source_{index}"),
                    "url": url.strip(),
                })
    elif isinstance(raw, dict):
        for name, value in raw.items():
            if isinstance(value, str):
                url = value
                source_type = str(name)
            elif isinstance(value, dict):
                url = value.get("url")
                source_type = str(value.get("type") or name)
            else:
                continue
            if isinstance(url, str) and url.strip().startswith(("https://", "http://")):
                sources.append({"type": source_type, "url": url.strip()})
    # Keep every configured source. New-style sources and legacy URL fields
    # can coexist during migration; deduplication below prevents double checks.
    for key in URL_KEYS:
        value = target.get(key)
        if isinstance(value, str) and value.strip().startswith(("https://", "http://")):
            sources.append({
                "type": key.removesuffix("_url") if key.endswith("_url") else "careers",
                "url": value.strip(),
            })

    legacy_urls = target.get("urls")
    if isinstance(legacy_urls, dict):
        for key in URL_KEYS:
            value = legacy_urls.get(key)
            if isinstance(value, str) and value.strip().startswith(("https://", "http://")):
                sources.append({
                    "type": key.removesuffix("_url") if key.endswith("_url") else "careers",
                    "url": value.strip(),
                })

    # Deduplicate URLs while retaining their first declared source type.
    unique, seen = [], set()
    for source in sources:
        key = source["url"].rstrip("/").lower()
        if key not in seen:
            seen.add(key)
            unique.append(source)
    return unique


def get_target_url(target: dict) -> str:
    """Backward-compatible first-source accessor."""
    sources = get_target_sources(target)
    return sources[0]["url"] if sources else ""


def fetch_page(url: str, timeout: int = 20) -> tuple[str, str]:
    """Fetch HTML with redirect handling and the Requests CA bundle.

    A 403 or timeout remains a CHECK_FAILED result; it is never treated as
    evidence that the source has no vacancies.
    """
    response = requests.get(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,*/*",
        },
        timeout=timeout,
        allow_redirects=True,
    )
    response.raise_for_status()
    content_type = response.headers.get("Content-Type", "")
    if "text/html" not in content_type.lower():
        raise ValueError(
            f"Not an HTML page ({content_type or 'unknown content type'}); "
            "PDF notices are linked for manual review, not parsed."
        )
    return response.text[:3_000_000], response.url


def classify_link(title: str) -> str | None:
    clean = " ".join(title.split())
    if not clean or NOISE_KEYWORDS.search(clean):
        return None
    if STUDENT_KEYWORDS.search(clean):
        return "STUDENT_OPPORTUNITY"
    if GENERAL_KEYWORDS.search(clean):
        return "GENERAL_INFO"
    return None


def classify_opportunity(source_type: str, title: str) -> str:
    text = f"{source_type} {title}".lower()
    if "apprent" in text:
        return "APPRENTICESHIP"
    if any(term in text for term in ("intern", "summer training", "winter training")):
        return "INTERNSHIP"
    if any(term in text for term in (
        "research opportunit", "undergraduate research", "summer research",
        "winter research",
    )):
        return "RESEARCH_PROJECT"
    if any(term in text for term in (
        "student", "project trainee", "project student", "endeavour",
        "undergraduate", "summer project", "winter project",
    )):
        return "STUDENT_PROGRAMME"
    if "training" in text:
        return "INTERNSHIP"
    return "GENERAL"


def make_row(target: dict, source_url: str, title: str, lead_url: str,
             lead_type: str, status: str, checked_at: str, note: str,
             source_type: str = "") -> dict:
    opportunity_type = classify_opportunity(source_type, title) if lead_type == "STUDENT_OPPORTUNITY" else "GENERAL"
    return {
        "organisation": str(target.get("name") or target.get("company") or "Unnamed"),
        "category": str(target.get("category") or target.get("type") or "Unspecified"),
        "location": str(target.get("location") or ""),
        "source_type": source_type,
        "source_url": source_url,
        "lead_title": title,
        "lead_url": lead_url,
        "lead_type": lead_type,
        "opportunity_type": opportunity_type,
        # Never infer open/closed from a page title or link presence.
        "application_status": "REVIEW_REQUIRED" if lead_type == "STUDENT_OPPORTUNITY" else "NOT_APPLICABLE",
        "deadline": "",
        "eligibility": "",
        "verification_source": lead_url or source_url,
        "last_verified": "",
        "status": status,
        "checked_at": checked_at,
        "note": note,
    }


def inspect_source(target: dict, source: dict, delay: float = 0.5,
                   include_general: bool = False) -> list[dict]:
    url, source_type = source["url"], source["type"]
    checked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        html, final_url = fetch_page(url)
        parser = PageParser()
        parser.feed(html)
        leads, seen_urls = [], set()
        for href, label in parser.links:
            title = " ".join(label.split())
            full_url = urldefrag(urljoin(final_url, href))[0]
            parsed = urlparse(full_url)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                continue
            # Media files and archived notices are references, not actionable leads.
            path_lower = parsed.path.lower()
            if path_lower.endswith((".mp4", ".mp3", ".wav")):
                continue
            lead_type = classify_link(title)
            if lead_type is None:
                continue
            # Broad careers pages are optional so they cannot drown student leads.
            if lead_type == "GENERAL_INFO" and not include_general:
                continue
            key = full_url.rstrip("/").lower()
            if key in seen_urls:
                continue
            seen_urls.add(key)
            if lead_type == "STUDENT_OPPORTUNITY":
                note = ("Student-related link detected. Application dates, current status, "
                        "CSE eligibility and documents have NOT been verified.")
            else:
                note = "General careers/information link; not confirmed as a student vacancy."
            leads.append(make_row(target, final_url, title[:250], full_url, lead_type,
                                  "REVIEW_REQUIRED" if lead_type == "STUDENT_OPPORTUNITY" else "INFO_ONLY",
                                  checked_at, note, source_type))
        time.sleep(delay)
        if not leads:
            return [make_row(target, final_url, "No relevant links found", "", "",
                             "NO_MATCHING_LINK", checked_at,
                             ("Page reachable; no student-related links matched the configured filters."
                              if not include_general else
                              "Page reachable; no links matched the configured filters."), source_type)]
        return leads
    except (requests.RequestException, TimeoutError, OSError, ValueError) as exc:
        return [make_row(target, url, "Page check failed", "", "", "CHECK_FAILED",
                         checked_at, f"{type(exc).__name__}: {exc}", source_type)]


def inspect_target(target: dict, delay: float = 0.5,
                   include_general: bool = False) -> list[dict]:
    sources = get_target_sources(target)
    if not sources:
        checked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        return [make_row(target, "", "Official URL missing", "", "", "ADD_OFFICIAL_URL",
                         checked_at, "Add a verified official careers, internship or opportunities URL.")]
    rows = []
    for source in sources:
        rows.extend(inspect_source(target, source, delay=delay,
                                   include_general=include_general))
    return rows


def write_csv(rows: list[dict], output: str) -> Path:
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=OUTPUT_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Monitor configured official organisation pages.")
    parser.add_argument("--targets", default="targets.yaml")
    parser.add_argument("--out", default="out/target_leads.csv")
    parser.add_argument("--delay", type=float, default=0.5)
    parser.add_argument("--include-general", action="store_true",
                        help="also include broad careers/recruitment links in the CSV")
    args = parser.parse_args(argv)
    if args.delay < 0:
        print("--delay cannot be negative.")
        return 1
    try:
        targets = load_targets(args.targets)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"Could not load targets: {exc}")
        return 1
    if not targets:
        print("No targets found in targets.yaml")
        return 1

    print(f"Checking {len(targets)} organisations...")
    rows = []
    seen_leads = set()
    for index, target in enumerate(targets, start=1):
        print(f"[{index}/{len(targets)}] {target.get('name') or target.get('company') or 'Unnamed'}")
        target_rows = inspect_target(target, delay=args.delay,
                                      include_general=args.include_general)
        for row in target_rows:
            # Deduplicate every discovered link across overlapping source pages.
            lead_url = (row.get("lead_url") or "").rstrip("/").lower()
            dedupe_key = (row.get("organisation", "").strip().lower(), lead_url)
            # Preserve the existing behaviour: deduplicate student leads across
            # overlapping official pages without suppressing general information rows.
            if lead_url and row.get("lead_type") == "STUDENT_OPPORTUNITY":
                if dedupe_key in seen_leads:
                    continue
                seen_leads.add(dedupe_key)
            rows.append(row)
    output = write_csv(rows, args.out)

    status_counts, type_counts = {}, {}
    for row in rows:
        status_counts[row["status"]] = status_counts.get(row["status"], 0) + 1
        if row["lead_type"]:
            type_counts[row["lead_type"]] = type_counts.get(row["lead_type"], 0) + 1
    print("\nFinished.")
    print(f"Organisations checked: {len(targets)}")
    print(f"Source pages checked: {sum(len(get_target_sources(t)) for t in targets)}")
    print(f"Report rows: {len(rows)}")
    print("\nStatus counts:")
    for key, value in sorted(status_counts.items()):
        print(f"  {key}: {value}")
    print("\nLead type counts:")
    for key, value in sorted(type_counts.items()):
        print(f"  {key}: {value}")
    print(f"\nStudent-related links found: {type_counts.get('STUDENT_OPPORTUNITY', 0)}")
    print(f"CSV report: {output}")
    if not args.include_general:
        print("General careers/recruitment links excluded; use --include-general to include them.")
    print("No applications submitted and no emails sent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
