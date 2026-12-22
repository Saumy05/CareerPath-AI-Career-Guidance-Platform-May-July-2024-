"""Read a resume (PDF, DOCX or text) and turn it into a structured profile.

Deliberately NOT extracted: name, email, phone, address. Only career-relevant facts are kept.
"""
from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional, Tuple
from xml.etree import ElementTree

from ..data.roles import FAMILIES, ROLES
from ..data.skills import CATEGORY_LABELS, IMPLIES, SKILLS
from .skills import get_extractor

MAX_PDF_PAGES = 15


class ResumeError(ValueError):
    """The resume could not be read (bad file, no text, too short...)."""


# ---------------------------------------------------------------- text extraction

def _pdf_text(data: bytes) -> str:
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ResumeError("This PDF is password protected.")
        return "\n".join((p.extract_text() or "") for p in reader.pages[:MAX_PDF_PAGES])
    except ResumeError:
        raise
    except (PyPdfError, ValueError, OSError, KeyError, AttributeError) as exc:
        raise ResumeError(f"Could not read the PDF: {exc}") from exc


def _docx_text(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            xml = z.read("word/document.xml")
    except (zipfile.BadZipFile, KeyError) as exc:
        raise ResumeError("Could not read the Word document.") from exc
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    root = ElementTree.fromstring(xml)
    paragraphs = ["".join(t.text or "" for t in p.iter(ns + "t")) for p in root.iter(ns + "p")]
    return "\n".join(paragraphs)


def extract_text(filename: str, data: bytes) -> str:
    """Return the text of an uploaded resume, choosing the reader by content (not just by extension)."""
    if not data:
        raise ResumeError("The file is empty.")
    name = (filename or "").lower()
    if data[:5] == b"%PDF-" or name.endswith(".pdf"):
        text = _pdf_text(data)
        if len(text.strip()) < 30:
            raise ResumeError("No text found in this PDF. It may be a scan; paste the text instead.")
        return text
    if data[:2] == b"PK" or name.endswith(".docx"):
        return _docx_text(data)
    # Plain text only when it says so (.txt/.md) or has no extension, and the bytes really look like text.
    if (name.endswith((".txt", ".md")) or "." not in name) and b"\x00" not in data[:1000]:
        return data.decode("utf-8", errors="replace")
    raise ResumeError("Unsupported file type. Upload a PDF, DOCX or TXT file, or paste the text.")


# ---------------------------------------------------------------- sections

_HEADINGS = {
    "experience": r"(work |professional |relevant )?experience|employment( history)?|work history|internships?",
    "education": r"education|academic background|qualifications",
    "projects": r"(personal |academic |key )?projects",
    "skills": r"(technical |core |key )?skills|technologies|tech stack",
    "summary": r"(professional )?summary|profile|objective|about me",
    "other": r"achievements|certifications?|awards|publications|leadership|languages|interests|references|extracurricular.*|volunteer.*",
}
_HEADING_RE = {k: re.compile(rf"^\W*({v})\W*$", re.IGNORECASE) for k, v in _HEADINGS.items()}


def split_sections(text: str) -> Dict[str, str]:
    sections: Dict[str, List[str]] = {"top": []}
    current = "top"
    for line in text.splitlines():
        stripped = line.strip()
        if 0 < len(stripped) <= 40:
            kind = next((k for k, rx in _HEADING_RE.items() if rx.match(stripped)), None)
            if kind:
                current = kind if kind != "other" else "other"
                sections.setdefault(current, [])
                continue
        sections.setdefault(current, []).append(line)
    return {k: "\n".join(v) for k, v in sections.items()}


# ---------------------------------------------------------------- experience

_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}
_PRESENT = r"(?:present|current|now|ongoing|till date|to date)"
_DASH = r"\s*(?:-|–|—|to|until)\s*"
_MONTH_NAME = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"

_RANGE_MONTH_YEAR = re.compile(
    rf"(?P<m1>{_MONTH_NAME})\s+(?P<y1>(?:19|20)\d{{2}}){_DASH}"
    rf"(?:(?P<m2>{_MONTH_NAME})\s+(?P<y2>(?:19|20)\d{{2}})|(?P<p>{_PRESENT}))", re.IGNORECASE)
_RANGE_NUMERIC = re.compile(
    rf"(?P<n1>\d{{1,2}})/(?P<y1>(?:19|20)\d{{2}}){_DASH}"
    rf"(?:(?P<n2>\d{{1,2}})/(?P<y2>(?:19|20)\d{{2}})|(?P<p>{_PRESENT}))", re.IGNORECASE)
_RANGE_YEARS = re.compile(
    rf"(?<![\d/])(?P<y1>(?:19|20)\d{{2}}){_DASH}(?:(?P<y2>(?:19|20)\d{{2}})|(?P<p>{_PRESENT}))(?![\d/])", re.IGNORECASE)
_STATED_YEARS = re.compile(r"(\d{1,2})\+?\s*(?:\+\s*)?years?\s+(?:of\s+)?(?:professional\s+|relevant\s+|industry\s+|hands-on\s+)?experience", re.IGNORECASE)
_EDU_LINE = re.compile(r"universit|college|institute|b\.?tech|m\.?tech|bachelor|master|b\.?sc|m\.?sc|b\.?e\b|cgpa|gpa|school|diploma", re.IGNORECASE)


def _month_index(year: int, month: int) -> int:
    return year * 12 + (month - 1)


def _ranges_in(text: str, today: date) -> List[Tuple[int, int, float]]:
    """(start_month, end_month, weight) tuples; internships count half."""
    found: List[Tuple[int, int, float]] = []
    for line in text.splitlines():
        weight = 0.5 if re.search(r"\bintern(ship)?\b", line, re.IGNORECASE) else 1.0
        spans = []
        for m in _RANGE_MONTH_YEAR.finditer(line):
            m1 = _MONTHS.get(m.group("m1")[:3].lower())
            if not m1:
                continue
            start = _month_index(int(m.group("y1")), m1)
            if m.group("p"):
                end = _month_index(today.year, today.month)
            else:
                m2 = _MONTHS.get(m.group("m2")[:3].lower())
                if not m2:
                    continue
                end = _month_index(int(m.group("y2")), m2)
            spans.append((m.span(), start, end))
        for m in _RANGE_NUMERIC.finditer(line):
            if not (1 <= int(m.group("n1")) <= 12):
                continue
            start = _month_index(int(m.group("y1")), int(m.group("n1")))
            end = _month_index(today.year, today.month) if m.group("p") else _month_index(int(m.group("y2")), int(m.group("n2") or 12))
            spans.append((m.span(), start, end))
        for m in _RANGE_YEARS.finditer(line):
            if any(s[0][0] <= m.start() < s[0][1] for s in spans):
                continue  # already read as a month-year range
            start = _month_index(int(m.group("y1")), 1)
            end = _month_index(today.year, today.month) if m.group("p") else _month_index(int(m.group("y2")), 12)
            spans.append((m.span(), start, end))
        for _, start, end in spans:
            if end >= start and (end - start) <= 12 * 45:
                found.append((start, min(end + 1, _month_index(today.year, today.month) + 1), weight))
    return found


def estimate_years(text: str, sections: Dict[str, str], today: Optional[date] = None) -> Tuple[float, List[str]]:
    """Total professional experience in years, merging overlapping jobs. Returns (years, warnings)."""
    today = today or date.today()
    warnings: List[str] = []
    if sections.get("experience", "").strip():
        source = sections["experience"]
    else:
        source = "\n".join(l for l in text.splitlines() if not _EDU_LINE.search(l))
        warnings.append("No clear 'Experience' section found; experience was estimated from dates in the text.")
    ranges = _ranges_in(source, today)
    if not ranges:
        stated = [int(n) for n in _STATED_YEARS.findall(text)]
        if stated:
            return float(min(max(stated), 40)), warnings
        return 0.0, warnings
    # Count each calendar month once, at the highest weight of any job covering it, so overlapping
    # jobs are not double counted and an internship cannot inflate a full-time stretch.
    weight_by_month: Dict[int, float] = {}
    for start, end, w in ranges:
        for month in range(start, end):
            weight_by_month[month] = max(weight_by_month.get(month, 0.0), w)
    total = sum(weight_by_month.values())
    return round(min(total / 12.0, 45.0), 1), warnings


# ---------------------------------------------------------------- education, titles, seniority

_EDU_LEVELS = [
    (4, "Doctorate", re.compile(r"\bph\.?d\b|doctorate|doctor of philosophy", re.IGNORECASE)),
    (3, "Master's degree", re.compile(r"\bmaster'?s?\b|\bm\.?\s?tech\b|\bm\.?\s?sc\b|\bmba\b|\bmca\b|\bm\.?s\.?\s+in\b|\bmsc\b", re.IGNORECASE)),
    (2, "Bachelor's degree", re.compile(r"\bbachelor'?s?\b|\bb\.?\s?tech\b|\bb\.?\s?e\.?\b(?=\s*[\-–(,])|\bb\.?\s?sc\b|\bbsc\b|\bbca\b|\bb\.?a\.?\s+in\b|undergraduate", re.IGNORECASE)),
    (1, "Diploma / associate", re.compile(r"\bdiploma\b|associate degree", re.IGNORECASE)),
]


def detect_education(text: str) -> Tuple[int, Optional[str]]:
    for level, label, rx in _EDU_LEVELS:
        if rx.search(text):
            return level, label
    return 0, None


_TITLE_RE = re.compile(
    r"\b((?:senior|junior|lead|principal|staff|associate|head of)\s+)?"
    r"((?:software|frontend|front-end|backend|back-end|full[- ]stack|data|machine learning|ml|devops|qa|quality|security|product|marketing|ux|ui|ux/ui|mobile|android|ios|site reliability|growth|digital marketing)"
    r"(?:\s+(?:development|automation|application|research))?\s+"
    r"(?:engineer|developer|analyst|scientist|designer|manager|tester|intern|lead|architect|specialist|associate))\b",
    re.IGNORECASE)


def detect_titles(text: str, limit: int = 5) -> List[str]:
    seen: Dict[str, None] = {}
    for m in _TITLE_RE.finditer(text):
        title = " ".join(part.strip() for part in (m.group(1), m.group(2)) if part)
        title = re.sub(r"\s+", " ", title).title()
        seen.setdefault(title, None)
        if len(seen) >= limit:
            break
    for role in ROLES:  # exact role titles, e.g. "Engineering Manager"
        if role["title"].lower() in text.lower():
            seen.setdefault(role["title"], None)
    return list(seen)[:limit]


def infer_seniority(years: float, titles: List[str]) -> str:
    joined = " ".join(titles).lower()
    if re.search(r"\b(lead|principal|staff|head of|manager|architect)\b", joined) and years >= 5:
        return "lead"
    if re.search(r"\bsenior\b", joined) and years >= 3:
        return "senior"
    if years < 2:
        return "junior"
    if years < 5:
        return "mid"
    if years < 9:
        return "senior"
    return "lead"


# ---------------------------------------------------------------- profile

@dataclass
class Profile:
    skills: List[dict]
    years: float
    education: Optional[str]
    education_level: int
    seniority: str
    titles: List[str]
    families: List[dict]
    inferred_skills: List[str]
    word_count: int
    warnings: List[str] = field(default_factory=list)

    @property
    def skill_names(self) -> List[str]:
        """Skills the resume names explicitly."""
        return [s["name"] for s in self.skills]

    @property
    def all_skill_names(self) -> List[str]:
        """Named skills plus the ones they imply (React implies JavaScript)."""
        return self.skill_names + [s for s in self.inferred_skills if s not in self.skill_names]

    def to_dict(self) -> dict:
        return {
            "skills": self.skills, "inferred_skills": self.inferred_skills, "years": self.years, "education": self.education,
            "seniority": self.seniority, "titles": self.titles, "families": self.families,
            "word_count": self.word_count, "warnings": self.warnings,
        }


def infer_skills(explicit: List[str]) -> List[str]:
    """Skills implied by the explicit ones (transitively), excluding ones already named."""
    have = set(explicit)
    implied: List[str] = []
    stack = list(explicit)
    while stack:
        for target in IMPLIES.get(stack.pop(), []):
            if target not in have:
                have.add(target)
                implied.append(target)
                stack.append(target)
    return sorted(implied)


def family_scores(skill_names: List[str]) -> List[dict]:
    """How well the skills fit each career family: the best core-skill coverage of any role in it."""
    have = set(skill_names)
    scores = []
    for family, label in FAMILIES.items():
        best = 0.0
        for role in (r for r in ROLES if r["family"] == family):
            core = [s for s in role["core"] if SKILLS[s]["category"] != "soft"]
            if core:
                best = max(best, len(have & set(core)) / len(core))
        scores.append({"family": family, "label": label, "score": round(best, 3)})
    return sorted(scores, key=lambda d: -d["score"])


def parse_resume(text: str, today: Optional[date] = None) -> Profile:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if len(text.split()) < 15:
        raise ResumeError("The resume is too short to analyze. Paste at least a few lines about your experience and skills.")
    sections = split_sections(text)
    hits = get_extractor().extract(text)
    skills = [{"name": h.name, "category": SKILLS[h.name]["category"], "category_label": CATEGORY_LABELS[SKILLS[h.name]["category"]], "mentions": h.count}
              for h in hits]
    years, warnings = estimate_years(text, sections, today)
    level, education = detect_education(text)
    # Titles come from the header, summary and experience: not from skills lists or project blurbs.
    title_text = "\n".join(sections.get(k, "") for k in ("top", "summary", "experience")).strip() or text
    titles = detect_titles(title_text)
    inferred = infer_skills([s["name"] for s in skills])
    non_soft = [s for s in skills if s["category"] != "soft"]
    if len(non_soft) < 3:
        warnings.append("Very few technical skills were recognised. Add a Skills section to get better matches.")
    return Profile(
        skills=skills, years=years, education=education, education_level=level,
        seniority=infer_seniority(years, titles), titles=titles,
        families=family_scores([s["name"] for s in skills] + inferred)[:5], inferred_skills=inferred,
        word_count=len(text.split()), warnings=warnings,
    )
