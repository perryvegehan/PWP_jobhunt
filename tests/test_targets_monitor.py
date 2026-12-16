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
