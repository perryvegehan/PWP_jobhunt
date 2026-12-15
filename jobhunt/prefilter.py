"""Deterministic filtering before any LLM call."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from .fetch import Job


REMOTE_HINTS = (
    "remote",
    "anywhere",
    "work from home",
    "wfh",
    "distributed",
)

INDIA_HINTS = (
    "india",
    "indian",
)

FOREIGN_COUNTRIES = (
    "united states",
    "united states of america",
    "canada",
    "mexico",
    "brazil",
    "united kingdom",
    "ireland",
    "germany",
    "france",
    "spain",
    "italy",
    "netherlands",
    "switzerland",
    "poland",
    "portugal",
    "sweden",
    "norway",
    "denmark",
    "finland",
    "australia",
    "new zealand",
    "singapore",
    "japan",
    "south korea",
    "china",
    "israel",
    "united arab emirates",
)

FOREIGN_ABBREVIATIONS = (
    r"\bus\b",
    r"\busa\b",
    r"\bu\.s\.a\.?\b",
    r"\bu\.s\.?\b",
    r"\buk\b",
    r"\bu\.k\.?\b",
    r"\buae\b",
)

def _any_match(patterns: list[str], text: str) -> bool:
    """Return True if any regex pattern matches the text."""
    return any(
        re.search(pattern, text or "", re.IGNORECASE)
        for pattern in patterns
    )


def _parse_date(value: str | None) -> datetime | None:
    """Parse an ISO date and return a timezone-aware UTC datetime."""
    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed.astimezone(timezone.utc)

    except (ValueError, TypeError, AttributeError):
        return None


def _is_remote(location: str) -> bool:
    """Check whether a location describes a remote role."""
    text = (location or "").lower()

    return any(
        hint in text
        for hint in REMOTE_HINTS
    )


def _contains_india(text: str) -> bool:
    """Check whether India is explicitly mentioned."""
    text = (text or "").lower()

    return any(
        re.search(
            r"(?<![a-z])" + re.escape(hint) + r"(?![a-z])",
            text,
        )
        for hint in INDIA_HINTS
    )


def _contains_foreign_country(text: str) -> bool:
    """Check for explicit foreign-country restrictions."""
    text = (text or "").lower()

    for country in FOREIGN_COUNTRIES:
        pattern = (
            r"(?<![a-z])"
            + re.escape(country)
            + r"(?![a-z])"
        )

        if re.search(pattern, text):
            return True

    return any(
        re.search(pattern, text)
        for pattern in FOREIGN_ABBREVIATIONS
    )
def _is_explicitly_foreign_remote(location: str) -> bool:
    """
    Reject remote listings mentioning foreign-country restrictions.

    Even if India is also mentioned, treat mixed-country locations
    conservatively and exclude them.
    """
    return _contains_foreign_country(location)

def prefilter(jobs: list[Job], cfg: dict) -> list[Job]:
    """
    Apply title, location and posting-age filters.

    Supports either the full YAML configuration or a direct filters
    dictionary.
    """

    filters = cfg.get("filters", cfg)

    include_titles = filters.get("include_titles") or [r"."]

    exclude_titles = filters.get("exclude_titles") or []

    locations = [
        str(location).lower()
        for location in (filters.get("locations") or [])
    ]

    allow_remote = bool(
        filters.get("allow_remote", True)
    )

    max_age = filters.get("max_age_days")

    cutoff = (
        datetime.now(timezone.utc) - timedelta(days=max_age)
        if max_age
        else None
    )

    kept = []

    stats = {
        "title": 0,
        "location": 0,
        "age": 0,
    }

    for job in jobs:

        # -----------------------------------------------------
        # 1. TITLE FILTERING
        # -----------------------------------------------------

        if not _any_match(include_titles, job.title):
            stats["title"] += 1
            continue

        if exclude_titles and _any_match(
            exclude_titles,
            job.title,
        ):
            stats["title"] += 1
            continue

        # -----------------------------------------------------
        # 2. LOCATION FILTERING
        # -----------------------------------------------------

        if locations:

            job_location = job.location or ""

            if _is_remote(job_location):

                if not allow_remote:
                    stats["location"] += 1
                    continue

                # Reject clearly foreign-only remote roles.
                #
                # Mixed locations such as:
                # "Remote - India / US"
                # are retained for further eligibility screening.

                if _is_explicitly_foreign_remote(job_location):
                    stats["location"] += 1
                    continue

            else:

                location_text = job_location.lower()

                location_match = any(
                    location != "remote"
                    and location in location_text
                    for location in locations
                )

                if not location_match:
                    stats["location"] += 1
                    continue

        # -----------------------------------------------------
        # 3. POSTING AGE FILTERING
        # -----------------------------------------------------

        if cutoff:

            posted = _parse_date(job.posted_at)

            # Keep undated jobs.
            # They can be checked later by the screening stage.

            if posted and posted < cutoff:
                stats["age"] += 1
                continue

        kept.append(job)

    # ---------------------------------------------------------
    # 4. FILTER SUMMARY
    # ---------------------------------------------------------

    print(
        f"  prefilter: {len(jobs)} -> {len(kept)} "
        f"(dropped title={stats['title']} "
        f"location={stats['location']} "
        f"stale={stats['age']})"
    )

    return kept