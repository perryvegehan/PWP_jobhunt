
"""Monitor configured organisation career pages and export filtered leads.

This is a lightweight official-page link monitor, not a guaranteed vacancy
crawler. It visits only URLs explicitly configured in targets.yaml.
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
from urllib.request import (
    HTTPRedirectHandler,
    Request,
    build_opener,
    HTTPSHandler,
)

import yaml

ROOT = Path(__file__).resolve().parent.parent

# Strong signals of student opportunities.
STUDENT_KEYWORDS = re.compile(
    r"\b(internships?|summer\s+training|winter\s+training|"
    r"student\s+(?:opportunit\w*|internships?|projects?|training)|"
    r"apprenticeships?|apprentice\s+training|"
    r"engagement\s+of\s+apprentices?|"
    r"students?\s+endeavour|"
    r"project\s+trainees?|student\s+trainees?|"
    r"graduate\s+apprentices?)\b",
    re.IGNORECASE,
)

# General careers/recruitment information. These are useful for monitoring,
# but are not necessarily student opportunities.
GENERAL_KEYWORDS = re.compile(
    r"\b(careers?|jobs?|vacanc(?:y|ies)|recruitment|"
    r"openings?|opportunit(?:y|ies)|"
    r"engagement\s+of\s+apprentices|"
    r"research\s+opportunit\w*|"
    r"students?\s+endeavour)\b",
    re.IGNORECASE,
)

# These titles are usually old recruitment results or unrelated notices.
NOISE_KEYWORDS = re.compile(
    r"\b(shortlisted|provisionally\s+selected|selected\s+list|"
    r"selection\s+list|interview|cut[\s-]?off|"
    r"merit\s+list|result|results|"
    r"admit\s+card|document\s+verification|"
    r"dv\s+gd|pre[\s-]?employment\s+medical|"
    r"exam\s+date|answer\s+key|"
    r"revised\s+application\s+count|"
    r"recruitment\s+methodology|"
    r"career\s+progression|"
    r"research\s+publications?|"
    r"student\s+reports?|"
    r"international\s+business|"
    r"director\s+\(?projects?\)?)\b",
    re.IGNORECASE,
)

URL_KEYS = (
    "careers_url",
    "career_url",
    "internship_url",
    "opportunities_url",
    "opportunity_url",
    "website",
    "url",
    "official_url",
    "apply_url",
)

USER_AGENT = (
    "Mozilla/5.0 (compatible; PWP-JobHunt-StudentMonitor/2.0)"
)

OUTPUT_COLUMNS = [
    "organisation",
    "category",
    "location",
    "source_url",
    "lead_title",
    "lead_url",
    "lead_type",
    "status",
    "checked_at",
    "note",
]


class PageParser(HTMLParser):
    """Extract anchor links and their visible text."""

    def __init__(self):
        super().__init__()
        self.links = []
        self._href = None
        self._text = []
        self._inside_anchor = False

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()

        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []
            self._inside_anchor = True

        elif tag in {"script", "style"}:
            # Ignore script/style content.
            if self._inside_anchor:
                self._text.append(" ")

    def handle_data(self, data):
        if self._inside_anchor:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._inside_anchor:
            label = " ".join(" ".join(self._text).split())

            if self._href:
                self.links.append((self._href, label))

            self._href = None
            self._text = []
            self._inside_anchor = False


class SafeRedirectHandler(HTTPRedirectHandler):
    """Allow normal HTTP redirects, including 307 and 308."""

    def redirect_request(
        self, req, fp, code, msg, headers, newurl
    ):
        if code in (301, 302, 303, 307, 308):
            return super().redirect_request(
                req, fp, code, msg, headers, newurl
            )
        return None


def load_targets(path: str) -> list[dict]:
    file = Path(path)

    if not file.exists():
        raise FileNotFoundError(f"Targets file not found: {file}")

    data = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
    targets = data.get("targets", [])

    if not isinstance(targets, list):
        raise ValueError(
            "targets.yaml must contain a list under 'targets'"
        )

    return [item for item in targets if isinstance(item, dict)]


def get_target_url(target: dict) -> str:
    for key in URL_KEYS:
        value = target.get(key)

        if (
            isinstance(value, str)
            and value.strip().startswith(("https://", "http://"))
        ):
            return value.strip()

    urls = target.get("urls")

    if isinstance(urls, dict):
        for key in URL_KEYS:
            value = urls.get(key)

            if (
                isinstance(value, str)
                and value.strip().startswith(("https://", "http://"))
            ):
                return value.strip()

    return ""


def make_opener(use_certifi: bool = False):
    """Build an opener with certificate verification enabled."""

    context = ssl.create_default_context()

    if use_certifi:
        try:
            import certifi
        except ImportError as exc:
            raise RuntimeError(
                "certifi is not installed. Run: pip install certifi"
            ) from exc

        context = ssl.create_default_context(
            cafile=certifi.where()
        )

    return build_opener(
        SafeRedirectHandler(),
        HTTPSHandler(context=context),
    )


def fetch_page(url: str, timeout: int = 20) -> tuple[str, str]:
    """Fetch HTML, retrying certificate errors with certifi if available."""

    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,*/*",
        },
    )

    try:
        opener = make_opener()
        response = opener.open(request, timeout=timeout)

    except URLError as exc:
        reason = getattr(exc, "reason", None)

        if isinstance(reason, ssl.SSLCertVerificationError):
            try:
                opener = make_opener(use_certifi=True)
                response = opener.open(request, timeout=timeout)
            except ImportError:
                raise
            except Exception as retry_exc:
                raise RuntimeError(
                    "SSL verification failed, including with certifi: "
                    f"{retry_exc}"
                ) from retry_exc
        else:
            raise

    with response:
        content_type = response.headers.get("Content-Type", "")

        if "text/html" not in content_type.lower():
            raise ValueError(
                "Not an HTML page "
                f"({content_type or 'unknown content type'}). "
                "PDF and other documents need a separate checker."
            )

        charset = response.headers.get_content_charset() or "utf-8"
        html = response.read(3_000_000).decode(
            charset, errors="replace"
        )

        return html, response.geturl()


def classify_link(title: str) -> str | None:
    """Return STUDENT_OPPORTUNITY, GENERAL_INFO, or None."""

    clean_title = " ".join(title.split())

    if not clean_title:
        return None

    if NOISE_KEYWORDS.search(clean_title):
        return None

    if STUDENT_KEYWORDS.search(clean_title):
        return "STUDENT_OPPORTUNITY"

    if GENERAL_KEYWORDS.search(clean_title):
        return "GENERAL_INFO"

    return None


def make_row(
    target: dict,
    source_url: str,
    title: str,
    lead_url: str,
    lead_type: str,
    status: str,
    checked_at: str,
    note: str,
) -> dict:
    return {
        "organisation": str(
            target.get("name") or target.get("company") or "Unnamed"
        ),
        "category": str(
            target.get("category") or target.get("type") or "Unspecified"
        ),
        "location": str(target.get("location") or ""),
        "source_url": source_url,
        "lead_title": title,
        "lead_url": lead_url,
        "lead_type": lead_type,
        "status": status,
        "checked_at": checked_at,
        "note": note,
    }


def inspect_target(
    target: dict,
    delay: float = 0.5,
) -> list[dict]:
    name = str(
        target.get("name") or target.get("company") or "Unnamed target"
    )
    url = get_target_url(target)
    checked_at = datetime.now(timezone.utc).isoformat(
        timespec="seconds"
    )

    if not url:
        return [
            make_row(
                target, "", "Official URL missing", "", "",
                "ADD_OFFICIAL_URL", checked_at,
                "Add an official careers, internship or opportunities URL.",
            )
        ]

    try:
        html, final_url = fetch_page(url)
        parser = PageParser()
        parser.feed(html)

        leads = []
        seen_urls = set()

        for href, label in parser.links:
            title = " ".join(label.split())
            full_url = urldefrag(urljoin(final_url, href))[0]
            parsed = urlparse(full_url)

            if parsed.scheme not in {"http", "https"}:
                continue

            if not parsed.netloc:
                continue

            lead_type = classify_link(title)

            # Ignore unrelated links and recruitment noise.
            if lead_type is None:
                continue

            normalised_url = full_url.rstrip("/").lower()

            if normalised_url in seen_urls:
                continue

            seen_urls.add(normalised_url)

            if lead_type == "STUDENT_OPPORTUNITY":
                note = (
                    "Student-related link detected. Open the notice and "
                    "verify current dates, CSE eligibility and documents."
                )
            else:
                note = (
                    "General careers/information link. Not confirmed as "
                    "a student vacancy or currently open application."
                )

            leads.append(
                make_row(
                    target=target,
                    source_url=final_url,
                    title=title[:250],
                    lead_url=full_url,
                    lead_type=lead_type,
                    status="REVIEW_LINK",
                    checked_at=checked_at,
                    note=note,
                )
            )

        time.sleep(delay)

        if not leads:
            leads.append(
                make_row(
                    target,
                    final_url,
                    "No relevant links found",
                    "",
                    "",
                    "NO_MATCHING_LINK",
                    checked_at,
                    "Page was reachable, but no student or careers links "
                    "matched the filters. Check manually if needed.",
                )
            )

        return leads

    except (HTTPError, URLError, TimeoutError, OSError,
            ValueError, RuntimeError, ssl.SSLError) as exc:
        return [
            make_row(
                target=target,
                source_url=url,
                title="Page check failed",
                lead_url="",
                lead_type="",
                status="CHECK_FAILED",
                checked_at=checked_at,
                note=f"{type(exc).__name__}: {exc}",
            )
        ]


def write_csv(rows: list[dict], output: str) -> Path:
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open(
        "w", newline="", encoding="utf-8-sig"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=OUTPUT_COLUMNS,
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(rows)

    return path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Check configured organisation career pages."
    )
    parser.add_argument(
        "--targets", default="targets.yaml",
        help="Path to the targets YAML file.",
    )
    parser.add_argument(
        "--out", default="out/target_leads.csv",
        help="Output CSV path.",
    )
    parser.add_argument(
        "--delay", type=float, default=0.5,
        help="Delay between organisations in seconds.",
    )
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

    for index, target in enumerate(targets, start=1):
        name = target.get("name") or target.get("company") or "Unnamed"
        print(f"[{index}/{len(targets)}] {name}")

        rows.extend(
            inspect_target(target, delay=args.delay)
        )

    output = write_csv(rows, args.out)

    status_counts = {}
    lead_type_counts = {}

    for row in rows:
        status = row["status"]
        status_counts[status] = status_counts.get(status, 0) + 1

        lead_type = row["lead_type"]

        if lead_type:
            lead_type_counts[lead_type] = (
                lead_type_counts.get(lead_type, 0) + 1
            )

    print("\nFinished.")
    print(f"Organisations checked: {len(targets)}")
    print(f"Report rows: {len(rows)}")

    print("\nStatus counts:")
    for status, count in sorted(status_counts.items()):
        print(f"  {status}: {count}")

    print("\nLead type counts:")
    if lead_type_counts:
        for lead_type, count in sorted(lead_type_counts.items()):
            print(f"  {lead_type}: {count}")
    else:
        print("  No matching links.")

    student_count = lead_type_counts.get("STUDENT_OPPORTUNITY", 0)
    print(f"\nStudent-related links found: {student_count}")
    print(f"CSV report: {output}")
    print("No applications submitted and no emails sent.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
