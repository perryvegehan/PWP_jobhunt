
"""seen.json doubles as the dedupe index and application tracker."""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from .fetch import Job


class Store:
    def __init__(self, path: str | Path = "seen.json"):
        self.path = Path(path)
        self.data: dict[str, dict] = {}
        if self.path.exists():
            try:
                self.data = json.loads(
                    self.path.read_text(encoding="utf-8")
                )
            except json.JSONDecodeError:
                print(f"  ! {self.path} corrupt, starting fresh")

    def unseen(self, jobs: list[Job]) -> list[Job]:
        return [j for j in jobs if j.job_id not in self.data]

    def record(
        self,
        jobs: list[Job],
        emailed: bool = False,
        emailed_job_ids: set[str] | None = None,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")

        for j in jobs:
            row = self.data.setdefault(j.job_id, {
                "first_seen": now,
                "emailed": False,
                "applied": False,
                "applied_on": None,
                "application_status": "Not Applied",
                "draft": {},
            })

            row.update({
                "company": j.company,
                "title": j.title,
                "location": j.location,
                "url": j.url,
                "score": j.score,
                "reason": j.reason,
                "eligibility": j.eligibility,
                "opportunity_type": j.opportunity_type,
            })

            # Save a generated draft without erasing an existing draft
            # when a later run does not generate one.
            if j.draft:
                row["draft"] = j.draft

            row.setdefault(
                "application_status",
                "Applied" if row.get("applied") else "Not Applied"
            )

            was_emailed = (
                emailed
                if emailed_job_ids is None
                else j.job_id in emailed_job_ids
            )
            row["emailed"] = row.get("emailed", False) or was_emailed

        self.save()

    def mark_applied(self, job_id: str) -> bool:
        if job_id not in self.data:
            return False

        row = self.data[job_id]
        row["applied"] = True
        row["application_status"] = "Applied"
        row["applied_on"] = datetime.now(
            timezone.utc
        ).isoformat(timespec="seconds")
        self.save()
        return True

    def stats(self) -> dict:
        return {
            "tracked": len(self.data),
            "emailed": sum(
                1 for v in self.data.values() if v.get("emailed")
            ),
            "applied": sum(
                1 for v in self.data.values() if v.get("applied")
            ),
        }

    def export_csv(self, path: str | Path = "out/tracker.csv") -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        cols = [
            "first_seen", "company", "title", "location", "score",
            "eligibility", "opportunity_type", "reason", "emailed",
            "applied", "applied_on", "application_status", "url", "draft",
        ]

        with path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(
                fh,
                fieldnames=["job_id"] + cols,
                extrasaction="ignore",
            )
            writer.writeheader()

            for jid, row in sorted(
                self.data.items(),
                key=lambda item: item[1].get("first_seen", ""),
                reverse=True,
            ):
                output = dict(row)
                if isinstance(output.get("draft"), dict):
                    output["draft"] = json.dumps(
                        output["draft"], ensure_ascii=False
                    )
                writer.writerow({"job_id": jid, **output})

        return path

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps(self.data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
