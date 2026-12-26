
import pytest
from fastapi.testclient import TestClient

from backend import main
from backend.agents.reviewer import (
    ReviewResult,
    ReviewSummary,
    ReviewFinding,
    FileEvidence,
    FindingCategory,
    Severity,
    Confidence,
    VerificationStatus,
    EvidenceVerification,
)


client = TestClient(main.app, raise_server_exceptions=False)


def create_review_result():
    finding = ReviewFinding(
        finding_id="BUG-001",
        title="Potential logic issue",
        category=FindingCategory.BUG,
        description="Example issue found during review.",
        file_evidence=FileEvidence(
            file_path="main.py",
            line_start=1,
            line_end=1,
            code_excerpt="x = 1",
        ),
        severity=Severity.MEDIUM,
        confidence=Confidence.HIGH,
        verification_status=VerificationStatus.UNVERIFIED,
        impact="Could affect application behavior.",
        recommendation="Review the implementation.",
        evidence_verification=EvidenceVerification.VERIFIED,
    )

    return ReviewResult(
        review_summary=ReviewSummary(
            total_findings=1,
            critical=0,
            high=0,
            medium=1,
            low=0,
            informational=0,
        ),
        findings=[finding],
    )


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


@pytest.mark.asyncio
async def test_analyze_endpoint_serializes_review_result(
    tmp_path,
    monkeypatch,
):
    (tmp_path / "main.py").write_text(
        "x = 1\n",
        encoding="utf-8",
    )

    class MockWorkflow:
        async def ainvoke(self, state):
            assert state["repo_path"] == str(tmp_path.resolve())

            return {
                "analysis": "Technical analysis completed.",
                "review_report": create_review_result(),
                "final_response": "Final consolidated report.",
            }

    monkeypatch.setattr(
        main,
        "workflow",
        MockWorkflow(),
    )

    response = client.post(
        "/api/v1/analyze",
        json={"repo_path": str(tmp_path)},
    )

    assert response.status_code == 200

    body = response.json()

    assert body["status"] == "success"
    assert body["analysis"] == "Technical analysis completed."
    assert body["final_response"] == "Final consolidated report."

    assert isinstance(body["review_report"], str)

    review_data = __import__("json").loads(body["review_report"])

    assert review_data["review_summary"]["total_findings"] == 1
    assert review_data["findings"][0]["finding_id"] == "BUG-001"
