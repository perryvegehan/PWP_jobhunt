from jobhunt.targets import classify_link, classify_opportunity, get_target_sources


def test_archived_student_notices_are_not_leads():
    assert classify_link("Corrigendum regarding apprenticeship engagement") is None
    assert classify_link("Radio Script regarding Prime Minister Internship Scheme") is None
    assert classify_link("List of students selected for Summer Training") is None
    assert classify_link("Latest on Prime Minister Internship Scheme") is None


def test_current_student_link_titles_are_detected_for_review():
    assert classify_link("Student Internship") == "STUDENT_OPPORTUNITY"
    assert classify_link("Engagement of Apprentices") == "STUDENT_OPPORTUNITY"
    assert classify_link("Students Endeavour") == "STUDENT_OPPORTUNITY"


def test_opportunity_type_classification():
    assert classify_opportunity("internship", "Student Internship") == "INTERNSHIP"
    assert classify_opportunity("apprenticeship", "Graduate Apprentices") == "APPRENTICESHIP"


def test_sources_are_deduplicated_by_url():
    target = {
        "sources": [
            {"type": "internship", "url": "https://example.org/careers"},
            {"type": "student_scheme", "url": "https://example.org/careers/"},
            {"type": "apprenticeship", "url": "https://example.org/apprentices"},
        ]
    }
    assert get_target_sources(target) == [
        {"type": "internship", "url": "https://example.org/careers"},
        {"type": "apprenticeship", "url": "https://example.org/apprentices"},
    ]



def test_inspect_source_marks_student_links_for_review(monkeypatch):
    from jobhunt import targets

    monkeypatch.setattr(
        targets,
        "fetch_page",
        lambda url: (
            '<a href="/internships">Student Internship</a>',
            "https://example.org/opportunities",
        ),
    )
    monkeypatch.setattr(targets.time, "sleep", lambda _: None)
    rows = targets.inspect_source(
        {"name": "Example"},
        {"type": "internship", "url": "https://example.org"},
        delay=0,
    )
    assert len(rows) == 1
    assert rows[0]["status"] == "REVIEW_REQUIRED"
    assert rows[0]["application_status"] == "REVIEW_REQUIRED"
    assert rows[0]["deadline"] == ""
    assert rows[0]["eligibility"] == ""


def test_inspect_source_keeps_http_errors_as_check_failed(monkeypatch):
    import requests
    from jobhunt import targets

    def fail(url):
        raise requests.HTTPError("403 Forbidden")

    monkeypatch.setattr(targets, "fetch_page", fail)
    rows = targets.inspect_source(
        {"name": "Example"},
        {"type": "careers", "url": "https://example.org"},
        delay=0,
    )
    assert len(rows) == 1
    assert rows[0]["status"] == "CHECK_FAILED"
    assert "403 Forbidden" in rows[0]["note"]


def test_inspect_source_ignores_media_links(monkeypatch):
    from jobhunt import targets

    monkeypatch.setattr(
        targets,
        "fetch_page",
        lambda url: (
            '<a href="/scheme.mp4">Prime Minister Internship Scheme</a>'
            '<a href="/internships">Student Internship</a>',
            "https://example.org",
        ),
    )
    monkeypatch.setattr(targets.time, "sleep", lambda _: None)
    rows = targets.inspect_source(
        {"name": "Example"},
        {"type": "student_scheme", "url": "https://example.org"},
        delay=0,
    )
    assert [row["lead_url"] for row in rows if row["lead_url"]] == [
        "https://example.org/internships"
    ]

def test_research_opportunities_are_classified_as_student_leads():
    assert classify_link("Research Opportunities for Students") == "STUDENT_OPPORTUNITY"
    assert classify_link("Undergraduate Research Programme") == "STUDENT_OPPORTUNITY"
    assert classify_opportunity("research", "Research Opportunities") == "RESEARCH_PROJECT"


def test_general_careers_links_are_excluded_by_default(monkeypatch):
    from jobhunt import targets

    monkeypatch.setattr(
        targets,
        "fetch_page",
        lambda url: (
            '<a href="/careers">Careers</a>'
            '<a href="/internships">Student Internship</a>',
            "https://example.org",
        ),
    )
    monkeypatch.setattr(targets.time, "sleep", lambda _: None)
    rows = targets.inspect_source(
        {"name": "Example"},
        {"type": "careers", "url": "https://example.org"},
        delay=0,
    )
    assert [row["lead_title"] for row in rows] == ["Student Internship"]


def test_general_careers_links_can_be_included_on_request(monkeypatch):
    from jobhunt import targets

    monkeypatch.setattr(
        targets,
        "fetch_page",
        lambda url: (
            '<a href="/careers">Careers</a>'
            '<a href="/internships">Student Internship</a>',
            "https://example.org",
        ),
    )
    monkeypatch.setattr(targets.time, "sleep", lambda _: None)
    rows = targets.inspect_source(
        {"name": "Example"},
        {"type": "careers", "url": "https://example.org"},
        delay=0,
        include_general=True,
    )
    assert {row["lead_title"] for row in rows} == {
        "Careers", "Student Internship"
    }


def test_reachable_page_without_student_links_is_not_a_vacancy(monkeypatch):
    from jobhunt import targets

    monkeypatch.setattr(
        targets,
        "fetch_page",
        lambda url: (
            '<a href="/careers">Careers</a>'
            '<a href="/recruitment">Recruitment</a>',
            "https://example.org",
        ),
    )
    monkeypatch.setattr(targets.time, "sleep", lambda _: None)
    rows = targets.inspect_source(
        {"name": "Example"},
        {"type": "careers", "url": "https://example.org"},
        delay=0,
    )
    assert len(rows) == 1
    assert rows[0]["status"] == "NO_MATCHING_LINK"
    assert "no student-related links" in rows[0]["note"]

def test_legacy_url_fields_are_all_preserved_and_deduplicated():
    target = {
        "sources": [{"type": "internship", "url": "https://example.org/internships"}],
        "careers_url": "https://example.org/careers",
        "internship_url": "https://example.org/internships/",
        "urls": {"opportunities_url": "https://example.org/opportunities"},
    }
    assert get_target_sources(target) == [
        {"type": "internship", "url": "https://example.org/internships"},
        {"type": "careers", "url": "https://example.org/careers"},
        {"type": "opportunities", "url": "https://example.org/opportunities"},
    ]
