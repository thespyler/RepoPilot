
import pytest
from pathlib import Path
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


# Additional API endpoint tests


def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["project"] == "RepoPilot"
    assert response.json()["status"] == "running"


def test_ask_endpoint_success(monkeypatch):
    class MockAIService:
        async def generate_response(self, prompt):
            assert prompt == "Explain Python decorators"
            return "Decorators modify function behavior."

    monkeypatch.setattr(main, "ai_service", MockAIService())

    response = client.post(
        "/api/v1/ask",
        json={"prompt": "Explain Python decorators"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": "Decorators modify function behavior.",
        "status": "success",
    }


def test_ask_endpoint_failure(monkeypatch):
    class MockAIService:
        async def generate_response(self, prompt):
            raise RuntimeError("AI provider unavailable")

    monkeypatch.setattr(main, "ai_service", MockAIService())

    response = client.post(
        "/api/v1/ask",
        json={"prompt": "Explain Python"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == "AI service request failed"


def test_ask_endpoint_rejects_empty_prompt():
    response = client.post(
        "/api/v1/ask",
        json={"prompt": ""},
    )

    assert response.status_code == 422


def test_analyze_endpoint_missing_path():
    response = client.post(
        "/api/v1/analyze",
        json={"repo_path": "nonexistent_repository_12345"},
    )

    assert response.status_code == 404


def test_analyze_endpoint_path_is_file(tmp_path):
    file_path = tmp_path / "example.txt"
    file_path.write_text("test", encoding="utf-8")

    response = client.post(
        "/api/v1/analyze",
        json={"repo_path": str(file_path)},
    )

    assert response.status_code == 400


def test_analyze_endpoint_workflow_failure(
    tmp_path,
    monkeypatch,
):
    class MockWorkflow:
        async def ainvoke(self, state):
            raise RuntimeError("Workflow failed")

    monkeypatch.setattr(main, "workflow", MockWorkflow())

    response = client.post(
        "/api/v1/analyze",
        json={"repo_path": str(tmp_path)},
    )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Repository analysis failed. Check server logs."
    )


def test_analyze_endpoint_invalid_workflow_result(
    tmp_path,
    monkeypatch,
):
    class MockWorkflow:
        async def ainvoke(self, state):
            return "invalid workflow result"

    monkeypatch.setattr(main, "workflow", MockWorkflow())

    response = client.post(
        "/api/v1/analyze",
        json={"repo_path": str(tmp_path)},
    )

    assert response.status_code == 500


def test_github_analyze_invalid_url(monkeypatch):
    def mock_validate(url):
        raise ValueError("Invalid GitHub URL")

    monkeypatch.setattr(
        main,
        "validate_github_url",
        mock_validate,
    )

    response = client.post(
        "/api/v1/analyze/github",
        json={"repo_url": "invalid-url"},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid GitHub URL"


def test_github_analyze_timeout(monkeypatch):
    monkeypatch.setattr(
        main,
        "validate_github_url",
        lambda url: url,
    )

    async def mock_to_thread(*args, **kwargs):
        raise TimeoutError("Clone operation timed out")

    monkeypatch.setattr(
        main.asyncio,
        "to_thread",
        mock_to_thread,
    )

    response = client.post(
        "/api/v1/analyze/github",
        json={"repo_url": "https://github.com/example/repo"},
    )

    assert response.status_code == 504
    assert response.json()["detail"] == "Clone operation timed out"


def test_github_analyze_clone_failure(monkeypatch):
    monkeypatch.setattr(
        main,
        "validate_github_url",
        lambda url: url,
    )

    async def mock_to_thread(*args, **kwargs):
        raise RuntimeError("Git clone failed")

    monkeypatch.setattr(
        main.asyncio,
        "to_thread",
        mock_to_thread,
    )

    response = client.post(
        "/api/v1/analyze/github",
        json={"repo_url": "https://github.com/example/repo"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == "Git clone failed"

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


# Direct tests for run_repository_analysis()


@pytest.mark.asyncio
async def test_run_repository_analysis_serializes_dict_report(monkeypatch, tmp_path):
    class MockWorkflow:
        async def ainvoke(self, state):
            return {
                "analysis": "Analysis completed.",
                "review_report": {"findings": []},
                "final_response": "Review completed.",
            }

    monkeypatch.setattr(main, "workflow", MockWorkflow())

    result = await main.run_repository_analysis(tmp_path)

    import json

    assert result.status == "success"
    assert result.analysis == "Analysis completed."
    assert json.loads(result.review_report) == {"findings": []}
    assert result.final_response == "Review completed."


@pytest.mark.asyncio
async def test_run_repository_analysis_rejects_invalid_review_report(
    monkeypatch, tmp_path
):
    class MockWorkflow:
        async def ainvoke(self, state):
            return {
                "analysis": "Analysis completed.",
                "review_report": 123,
                "final_response": "Review completed.",
            }

    monkeypatch.setattr(main, "workflow", MockWorkflow())

    with pytest.raises(RuntimeError, match="Invalid review report format"):
        await main.run_repository_analysis(tmp_path)


@pytest.mark.asyncio
async def test_run_repository_analysis_rejects_invalid_analysis(
    monkeypatch, tmp_path
):
    class MockWorkflow:
        async def ainvoke(self, state):
            return {
                "analysis": 123,
                "review_report": "{}",
                "final_response": "Review completed.",
            }

    monkeypatch.setattr(main, "workflow", MockWorkflow())

    with pytest.raises(RuntimeError, match="Invalid analysis format"):
        await main.run_repository_analysis(tmp_path)


@pytest.mark.asyncio
async def test_run_repository_analysis_rejects_empty_final_response(
    monkeypatch, tmp_path
):
    class MockWorkflow:
        async def ainvoke(self, state):
            return {
                "analysis": "Analysis completed.",
                "review_report": "{}",
                "final_response": "   ",
            }

    monkeypatch.setattr(main, "workflow", MockWorkflow())

    with pytest.raises(
        RuntimeError,
        match="Workflow completed without producing a final report",
    ):
        await main.run_repository_analysis(tmp_path)


def test_github_analyze_clone_does_not_create_directory(monkeypatch):
    monkeypatch.setattr(
        main,
        "validate_github_url",
        lambda url: url,
    )

    async def mock_to_thread(*args, **kwargs):
        return None

    monkeypatch.setattr(
        main.asyncio,
        "to_thread",
        mock_to_thread,
    )

    response = client.post(
        "/api/v1/analyze/github",
        json={"repo_url": "https://github.com/example/repo"},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == "Repository cloning failed"


def test_github_analyze_unexpected_exception(monkeypatch):
    monkeypatch.setattr(
        main,
        "validate_github_url",
        lambda url: url,
    )

    async def mock_to_thread(*args, **kwargs):
        raise OSError("Unexpected filesystem error")

    monkeypatch.setattr(
        main.asyncio,
        "to_thread",
        mock_to_thread,
    )

    response = client.post(
        "/api/v1/analyze/github",
        json={"repo_url": "https://github.com/example/repo"},
    )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Repository analysis failed. Check server logs."
    )



def test_analyze_endpoint_value_error(tmp_path, monkeypatch):
    class MockWorkflow:
        async def ainvoke(self, state):
            raise ValueError("Invalid repository configuration")

    monkeypatch.setattr(main, "workflow", MockWorkflow())

    response = client.post(
        "/api/v1/analyze",
        json={"repo_path": str(tmp_path)},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "Invalid repository configuration"
    )


def test_github_analyze_success(monkeypatch):
    monkeypatch.setattr(
        main,
        "validate_github_url",
        lambda url: url,
    )

    async def mock_to_thread(func, repo_url, repo_path):
        Path(repo_path).mkdir(parents=True)
        return None

    async def mock_analysis(repo_path):
        assert repo_path.is_dir()

        return main.AnalyzeResponse(
            analysis="Technical analysis completed.",
            review_report="{}",
            final_response="Review completed.",
            status="success",
        )

    monkeypatch.setattr(
        main.asyncio,
        "to_thread",
        mock_to_thread,
    )

    monkeypatch.setattr(
        main,
        "run_repository_analysis",
        mock_analysis,
    )

    response = client.post(
        "/api/v1/analyze/github",
        json={
            "repo_url": "https://github.com/example/repo"
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert response.json()["analysis"] == (
        "Technical analysis completed."
    )
    assert response.json()["final_response"] == "Review completed."
