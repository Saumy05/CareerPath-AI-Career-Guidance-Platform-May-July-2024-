from datetime import date

import pytest

from app.core.resume import (ResumeError, detect_education, detect_titles, estimate_years, extract_text,
                             infer_seniority, infer_skills, parse_resume, split_sections)
from app.core.skills import get_extractor
from tests.helpers import SAMPLE_RESUME, TODAY, make_docx, make_pdf

names = get_extractor().names


# ------------------------------------------------------------------ skill extraction

@pytest.mark.parametrize("text,expected", [
    ("Built UIs with ReactJS", {"react"}),
    ("Deployed on k8s", {"kubernetes"}),
    ("Postgres and Mongo experience", {"postgresql", "mongodb"}),
    ("Tools: Node.js, Express and ASP.NET", {"node.js", "express", ".net"}),
    ("Systems work in C++ and C#, plus CI/CD", {"c++", "c#", "ci/cd"}),
    ("Used PYTHON and SQL", {"python", "sql"}),
])
def test_aliases_and_special_tokens(text, expected):
    assert expected <= set(names(text))


def test_longest_match_wins():
    assert names("Built apps with React Native") == ["react native"]


@pytest.mark.parametrize("text", [
    "The reaction of the nodes was swift and strong",
    "javascripted pythonic mongodbs",
    "I will go home and read a book",
    "Statistics for R users",  # "R" with only one other skill nearby
])
def test_no_false_positives_from_substrings_or_common_words(text):
    found = set(names(text))
    assert not (found & {"react", "node.js", "javascript", "python", "mongodb", "go", "r", "swift"}), found


def test_ambiguous_terms_need_skill_context():
    assert {"go", "rust", "python"} <= set(names("Languages: Go, Rust, Python"))
    assert "r" in names("Skills: R, Python, SQL")
    assert "go" not in names("Go to the conference, then python")


def test_mentions_are_counted():
    hits = {h.name: h.count for h in get_extractor().extract("React, react, and React again; Git")}
    assert hits["react"] == 3 and hits["git"] == 1


def test_implied_skills():
    assert infer_skills(["react", "fastapi"]) == ["css", "html", "javascript", "python", "rest apis"]
    assert infer_skills(["next.js"]) == ["css", "html", "javascript", "react"]  # transitive
    assert infer_skills(["python"]) == []
    assert infer_skills(["react", "javascript"]) == ["css", "html"]  # never repeats an explicit skill


# ------------------------------------------------------------------ experience

def years(text, today=TODAY):
    return estimate_years(text, split_sections(text), today)[0]


def test_month_year_ranges_and_present():
    assert years("EXPERIENCE\nDev   Jan 2020 – Dec 2021") == 2.0
    assert years("EXPERIENCE\nDev   Jan 2025 – Present", today=date(2026, 1, 1)) == 1.1  # 13 inclusive months


def test_numeric_and_year_only_ranges():
    assert years("EXPERIENCE\nDev   06/2018 – 12/2020") == 2.6
    assert years("EXPERIENCE\nDev   2018 - 2020") == 3.0


def test_overlapping_jobs_are_not_double_counted():
    text = "EXPERIENCE\nA   Jan 2020 – Dec 2021\nB   Jan 2021 – Dec 2022"
    assert years(text) == 3.0  # 2020-01 .. 2022-12


def test_internships_count_half_and_never_inflate_full_time_months():
    assert years("EXPERIENCE\nIntern, X   Jan 2020 – Dec 2020") == 0.5
    text = "EXPERIENCE\nIntern, X   2017 - 2018\nDev, Y   06/2018 – 12/2020"
    assert years(text) == 3.3  # 17 intern months at half weight + 31 full months = 39.5 months


def test_education_dates_are_not_counted_as_experience():
    text = "EXPERIENCE\nDev   Jan 2022 – Dec 2022\nEDUCATION\nB.Tech Example University 2016 – 2020"
    assert years(text) == 1.0


def test_without_an_experience_section_education_lines_are_still_excluded_with_a_warning():
    text = "Dev at Acme   Jan 2022 – Dec 2023\nB.Tech, Some University 2015 – 2019"
    value, warnings = estimate_years(text, split_sections(text), TODAY)
    assert value == 2.0 and warnings


def test_stated_years_are_a_fallback_only():
    assert years("Summary\n7 years of professional experience building software") == 7.0
    assert years("EXPERIENCE\nDev   Jan 2022 – Dec 2022\nSUMMARY\n9 years of experience") == 1.0  # dates win


def test_no_dates_means_zero_and_nonsense_ranges_are_ignored():
    assert years("EXPERIENCE\nWorked on many things") == 0.0
    assert years("EXPERIENCE\nDev   2030 - 2010") == 0.0


# ------------------------------------------------------------------ education, titles, seniority

@pytest.mark.parametrize("text,level", [
    ("PhD in Physics", 4), ("M.Tech in AI", 3), ("MBA from X", 3), ("B.Tech in CSE", 2),
    ("Bachelor of Science", 2), ("Diploma in IT", 1), ("Self taught", 0),
])
def test_education_levels(text, level):
    assert detect_education(text)[0] == level


def test_highest_education_wins():
    assert detect_education("B.Tech 2016, M.Tech 2018")[0] == 3


def test_titles_are_clean_and_unique():
    titles = detect_titles("Senior   Backend Developer at X. Also a senior backend developer. Data Analyst before.")
    assert titles[0] == "Senior Backend Developer"
    assert len(titles) == len({t.lower() for t in titles})
    assert "Data Analyst" in titles


@pytest.mark.parametrize("years_,titles,expected", [
    (0.5, [], "junior"), (3, [], "mid"), (6, [], "senior"), (11, [], "lead"),
    (4, ["Senior Backend Developer"], "senior"), (1, ["Senior Backend Developer"], "junior"),
    (8, ["Engineering Manager"], "lead"),
])
def test_seniority(years_, titles, expected):
    assert infer_seniority(years_, titles) == expected


def test_sections_are_split_by_heading():
    sections = split_sections(SAMPLE_RESUME)
    assert "Node.js" in sections["experience"] and "Node.js" in sections["skills"]
    assert "Example University" in sections["education"]
    assert "Example University" not in sections["experience"]


# ------------------------------------------------------------------ whole-resume parsing

def test_parse_sample_resume():
    p = parse_resume(SAMPLE_RESUME, today=TODAY)
    assert {"node.js", "express", "mongodb", "docker", "aws", "javascript"} <= set(p.skill_names)
    assert "rest apis" in p.skill_names  # named explicitly in the text
    assert p.years == 8.0  # 2019-01..2021-05 (29 months) + Jun 2021..Dec 2026 (67 months)
    assert p.education == "Bachelor's degree"
    assert p.titles[0] == "Backend Developer"
    assert p.families[0]["family"] == "backend"


def test_personal_details_are_never_returned():
    out = str(parse_resume(SAMPLE_RESUME, today=TODAY).to_dict())
    for secret in ("alex.morgan@example.com", "555 0100", "Example Street", "Alex Morgan"):
        assert secret not in out


def test_too_short_resume_is_rejected_and_thin_resume_warns():
    with pytest.raises(ResumeError):
        parse_resume("I am a developer")
    p = parse_resume("I enjoy long walks and talking with colleagues about plans for the weekend and many other things", today=TODAY)
    assert any("Very few technical skills" in w for w in p.warnings)


# ------------------------------------------------------------------ file extraction

def test_text_pdf_and_docx_extraction():
    assert "Node.js" in extract_text("cv.txt", SAMPLE_RESUME.encode())
    pdf = make_pdf(["Backend Developer", "Skills: Python, SQL, Docker, Git", "Jan 2020 - Dec 2022 at Acme"])
    assert "Python, SQL, Docker" in extract_text("cv.pdf", pdf)
    docx = make_docx(["Backend Developer", "Skills: Python & SQL <3"])
    text = extract_text("cv.docx", docx)
    assert "Python & SQL <3" in text


def test_unknown_extensions_and_binary_junk_are_not_decoded_as_text():
    with pytest.raises(ResumeError, match="Unsupported"):
        extract_text("resume.rtf", b"{\\rtf1 hello}")
    with pytest.raises(ResumeError, match="Unsupported"):
        extract_text("resume.doc", b"\xd0\xcf\x11\xe0 binary")
    assert "Python" in extract_text("resume", b"Skills: Python, SQL")  # no extension is fine for plain text


def test_pdf_text_keeps_en_dashes_so_date_ranges_still_parse():
    pdf = make_pdf(["EXPERIENCE", "Developer, Acme   Jan 2020 \u2013 Dec 2022", "Skills: Python, SQL, Docker, Git, AWS, Linux, more words here"])
    text = extract_text("cv.pdf", pdf)
    assert "\u2013" in text
    assert estimate_years(text, split_sections(text), TODAY)[0] == 3.0


def test_file_type_is_detected_from_content_not_the_name():
    pdf = make_pdf(["Skills: Python, SQL, Docker, Git and more words to pass the minimum length"])
    assert "Python" in extract_text("resume.txt", pdf)


@pytest.mark.parametrize("name,data,message", [
    ("a.txt", b"", "empty"),
    ("a.pdf", b"%PDF-1.4 definitely broken", "Could not read the PDF"),
    ("a.docx", b"PK\x03\x04 not really", "Word document"),
    ("a.bin", b"\x00\x01\x02\x03" * 100, "Unsupported"),
])
def test_bad_files_are_rejected_with_a_helpful_message(name, data, message):
    with pytest.raises(ResumeError, match=message):
        extract_text(name, data)


def test_pdf_without_a_text_layer_is_rejected():
    with pytest.raises(ResumeError, match="No text found"):
        extract_text("scan.pdf", make_pdf([]))
