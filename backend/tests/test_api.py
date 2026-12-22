import pytest
from fastapi.testclient import TestClient

from app import config
from app.core.evaluation import evaluate
from app.main import app
from tests.helpers import SAMPLE_RESUME, make_docx, make_pdf

client = TestClient(app)


def analyze(**kwargs):
    return client.post("/api/analyze", **kwargs)


def test_health_and_meta():
    assert client.get("/api/health").json()["jobs"] >= 100
    meta = client.get("/api/meta").json()
    assert {"backend", "frontend"} <= {f["id"] for f in meta["families"]}
    assert "senior" in meta["levels"] and "contract" in meta["types"]
    assert meta["limits"]["max_file_mb"] == config.MAX_FILE_BYTES // (1024 * 1024)


def test_analyze_pasted_text():
    r = analyze(data={"text": SAMPLE_RESUME})
    assert r.status_code == 200
    body = r.json()
    assert {"node.js", "mongodb"} <= {s["name"] for s in body["profile"]["skills"]}
    assert body["profile"]["families"][0]["family"] == "backend"
    assert len(body["matches"]) == 10
    top = body["matches"][0]
    assert top["job"]["family"] == "backend" and 0 < top["score"] <= 100
    assert set(top) >= {"components", "matched_skills", "missing_skills", "reasons"}
    assert body["careers"]["fit_now"] and "next_steps" in body["careers"]


def test_analyze_txt_pdf_and_docx_uploads_agree():
    lines = [l for l in SAMPLE_RESUME.splitlines() if l.strip()]
    uploads = {
        "cv.txt": (SAMPLE_RESUME.encode(), "text/plain"),
        "cv.pdf": (make_pdf(lines), "application/pdf"),
        "cv.docx": (make_docx(lines), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    }
    tops = {}
    for name, (data, ctype) in uploads.items():
        r = analyze(files={"file": (name, data, ctype)})
        assert r.status_code == 200, f"{name}: {r.text}"
        body = r.json()
        assert {"node.js", "express", "mongodb"} <= {s["name"] for s in body["profile"]["skills"]}, name
        tops[name] = body["matches"][0]["job"]["family"]
    assert set(tops.values()) == {"backend"}


def test_filters_are_applied():
    r = analyze(data={"text": SAMPLE_RESUME, "remote_only": "true", "types": "full-time", "levels": "mid,senior", "salary_min": "70000", "limit": "5"})
    assert r.status_code == 200
    body = r.json()
    assert 0 < len(body["matches"]) <= 5
    for m in body["matches"]:
        j = m["job"]
        assert j["remote"] and j["type"] == "full-time" and j["level"] in {"mid", "senior"} and j["salary_max"] >= 70000
    assert body["filters_applied"]["remote_only"] is True


def test_filters_matching_nothing_give_an_empty_list_not_an_error():
    r = analyze(data={"text": SAMPLE_RESUME, "location": "atlantis"})
    assert r.status_code == 200 and r.json()["matches"] == []


@pytest.mark.parametrize("data,status", [
    ({}, 400),                                            # nothing provided
    ({"text": "too short"}, 400),                         # not enough to analyze
    ({"text": SAMPLE_RESUME, "types": "weekends"}, 422),  # unknown job type
    ({"text": SAMPLE_RESUME, "levels": "wizard"}, 422),
    ({"text": SAMPLE_RESUME, "family": "plumbing"}, 422),
    ({"text": SAMPLE_RESUME, "salary_min": "-5"}, 422),
    ({"text": SAMPLE_RESUME, "limit": "500"}, 422),
])
def test_invalid_requests(data, status):
    assert analyze(data=data).status_code == status


@pytest.mark.parametrize("name,payload,fragment", [
    ("cv.txt", b"", "empty"),
    ("cv.pdf", b"%PDF-1.4 broken", "Could not read the PDF"),
    ("scan.pdf", make_pdf([]), "No text found"),
    ("cv.docx", b"PK\x03\x04junk", "Word document"),
    ("cv.exe", b"MZ\x00\x00" * 50, "Unsupported"),
])
def test_bad_uploads_are_rejected_clearly(name, payload, fragment):
    r = analyze(files={"file": (name, payload, "application/octet-stream")})
    assert r.status_code == 400 and fragment in r.json()["detail"]


def test_oversized_upload_is_rejected(monkeypatch):
    monkeypatch.setattr(config, "MAX_FILE_BYTES", 1000)
    r = analyze(files={"file": ("cv.txt", b"x" * 2000, "text/plain")})
    assert r.status_code == 413


def test_very_long_text_is_truncated_not_rejected():
    r = analyze(data={"text": SAMPLE_RESUME + ("lorem ipsum dolor sit amet " * 3000)})
    assert r.status_code == 200


def test_personal_details_never_appear_in_the_response():
    body = analyze(data={"text": SAMPLE_RESUME}).text
    for secret in ("alex.morgan@example.com", "555 0100", "Example Street", "Alex Morgan"):
        assert secret not in body


def test_browse_jobs_with_search_filters_and_pagination():
    first = client.get("/api/jobs", params={"limit": 10}).json()
    assert first["total"] >= 100 and len(first["items"]) == 10
    page2 = client.get("/api/jobs", params={"limit": 10, "offset": 10}).json()
    assert not {j["id"] for j in first["items"]} & {j["id"] for j in page2["items"]}
    react = client.get("/api/jobs", params={"q": "react", "limit": 50}).json()
    assert react["total"] > 0 and all("react" in (j["title"] + j["company"]).lower() or "react" in " ".join(j["required"]) for j in react["items"])
    remote = client.get("/api/jobs", params={"remote_only": True, "limit": 50}).json()
    assert remote["items"] and all(j["remote"] for j in remote["items"])
    assert client.get("/api/jobs", params={"limit": 999}).status_code == 422
    assert client.get("/api/jobs", params={"types": "nope"}).status_code == 422


def test_job_detail_and_404():
    job = client.get("/api/jobs", params={"limit": 1}).json()["items"][0]
    assert client.get(f"/api/jobs/{job['id']}").json()["job"]["title"] == job["title"]
    assert client.get("/api/jobs/job-999").status_code == 404


def test_skill_gap_endpoint():
    job = next(j for j in client.get("/api/jobs", params={"limit": 50, "q": "devops"}).json()["items"])
    r = client.post(f"/api/jobs/{job['id']}/gap", json={"skills": ["linux", "Git", "not-a-real-skill"]})
    assert r.status_code == 200
    gap = r.json()
    assert set(gap["have"]) | set(gap["missing_required"]) == set(job["required"])
    assert "linux" in gap["have"] or "linux" not in job["required"]
    assert gap["roadmap"] == sorted(gap["roadmap"], key=lambda s: s["order"])
    assert client.post("/api/jobs/job-999/gap", json={"skills": []}).status_code == 404
    assert client.post(f"/api/jobs/{job['id']}/gap", json={"skills": ["x"] * 201}).status_code == 422


def test_demand_and_evaluation_endpoints():
    items = client.get("/api/skills/demand", params={"limit": 5}).json()["items"]
    assert len(items) == 5 and items[0]["jobs"] >= items[-1]["jobs"]
    assert client.get("/api/evaluation").json() == evaluate()


def test_cors_allows_only_the_configured_origin():
    ok = client.options("/api/health", headers={"Origin": "http://localhost:5175", "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5175"
    bad = client.options("/api/health", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in bad.headers
