"""Test fixtures: tiny hand-built PDF and DOCX files, and a sample resume."""
from __future__ import annotations

import io
import zipfile
from datetime import date

TODAY = date(2026, 12, 22)

SAMPLE_RESUME = """Alex Morgan
alex.morgan@example.com | +1 555 0100 | 12 Example Street
Backend Developer

SUMMARY
Backend engineer who enjoys building reliable APIs.

EXPERIENCE
Backend Developer, Globex   Jun 2021 – Present
Built REST APIs with Node.js and Express, MongoDB, JWT authentication, Docker and AWS. Wrote Jest unit tests and CI/CD pipelines.
Junior Developer, Initech   2019 - 2021
Maintained SQL reports and PHP services.

EDUCATION
B.Tech in Computer Science, Example University 2015 – 2019

SKILLS
JavaScript, Node.js, Express, MongoDB, SQL, Docker, AWS, Git, Jest
"""


def _escape(line: str) -> str:
    # Real resumes use en dashes and similar; encode as WinAnsi (cp1252) so they survive the round trip.
    line = line.encode("cp1252", errors="replace").decode("latin-1")
    return line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_pdf(lines) -> bytes:
    """A valid one-page PDF whose text layer contains `lines` (empty list gives a page with no text)."""
    body = "BT /F1 11 Tf 50 760 Td 14 TL " + " ".join(f"({_escape(l)}) Tj T*" for l in lines) + " ET" if lines else ""
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(body)} >>\nstream\n{body}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{obj}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


def make_docx(paragraphs) -> bytes:
    ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    body = "".join(f"<w:p><w:r><w:t xml:space=\"preserve\">{p.replace('&', '&amp;').replace('<', '&lt;')}</w:t></w:r></w:p>" for p in paragraphs)
    xml = f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{ns}"><w:body>{body}</w:body></w:document>'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr("word/document.xml", xml)
    return buf.getvalue()
