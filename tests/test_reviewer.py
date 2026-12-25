
import pytest
from unittest.mock import AsyncMock

from backend.agents.reviewer import (
    CodeReviewerAgent,
    Severity,
)

@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def reviewer():
    mock_ai = AsyncMock()
    return CodeReviewerAgent(ai_service=mock_ai)


@pytest.fixture
def valid_response():
    return """
    {
        "findings": [
            {
                "finding_id": "F001",
                "title": "Unused variable",
                "category": "code_quality",
                "description": "Variable is declared but never used.",
                "file_evidence": {
                    "file_path": "main.py",
                    "line_start": 1,
                    "line_end": 1,
                    "code_excerpt": "unused = 10"
                },
                "severity": "low",
                "confidence": "high",
                "verification_status": "confirmed",
                "impact": "Reduces code readability.",
                "recommendation": "Remove the unused variable."
            }
        ]
    }
    """


@pytest.mark.anyio

async def test_valid_response(reviewer, valid_response):
    reviewer.ai_service.generate_response.return_value = valid_response

    result = await reviewer.review("print('Hello')")

    assert len(result.findings) == 1
    assert result.findings[0].finding_id == "F001"
    assert result.findings[0].severity == Severity.LOW


@pytest.mark.anyio

async def test_empty_repository_context(reviewer):
    with pytest.raises(ValueError, match="Repository context cannot be empty"):
        await reviewer.review("")


@pytest.mark.anyio

async def test_invalid_json(reviewer):
    reviewer.ai_service.generate_response.return_value = "This is not JSON"

    with pytest.raises(ValueError, match="Reviewer returned invalid JSON"):
        await reviewer.review("print('Hello')")


@pytest.mark.anyio

async def test_missing_findings_field(reviewer):
    reviewer.ai_service.generate_response.return_value = '{"result": []}'

    with pytest.raises(ValueError, match="findings list"):
        await reviewer.review("print('Hello')")


@pytest.mark.anyio

async def test_invalid_severity(reviewer):
    response = """
    {
        "findings": [
            {
                "finding_id": "F001",
                "title": "Test",
                "category": "bug",
                "description": "Test description",
                "file_evidence": {
                    "file_path": "main.py",
                    "line_start": 1,
                    "line_end": 1,
                    "code_excerpt": "x = 1"
                },
                "severity": "extreme",
                "confidence": "high",
                "verification_status": "confirmed",
                "impact": "Test impact",
                "recommendation": "Fix it."
            }
        ]
    }
    """

    reviewer.ai_service.generate_response.return_value = response

    with pytest.raises(ValueError):
        await reviewer.review("x = 1")


@pytest.mark.anyio

async def test_severity_summary(reviewer):
    response = """
    {
        "findings": [
            {
                "finding_id": "F001",
                "title": "Bug",
                "category": "bug",
                "description": "A bug.",
                "file_evidence": {
                    "file_path": "main.py",
                    "line_start": 1,
                    "line_end": 1,
                    "code_excerpt": "x = 1"
                },
                "severity": "high",
                "confidence": "high",
                "verification_status": "confirmed",
                "impact": "Application may fail.",
                "recommendation": "Fix the bug."
            },
            {
                "finding_id": "F002",
                "title": "Style",
                "category": "code_quality",
                "description": "Naming could improve.",
                "file_evidence": {
                    "file_path": "main.py",
                    "line_start": 2,
                    "line_end": 2,
                    "code_excerpt": "y = 2"
                },
                "severity": "low",
                "confidence": "medium",
                "verification_status": "recommendation",
                "impact": "Readability.",
                "recommendation": "Use a descriptive name."
            }
        ]
    }
    """

    reviewer.ai_service.generate_response.return_value = response

    result = await reviewer.review("x = 1\ny = 2")

    assert result.review_summary.total_findings == 2
    assert result.review_summary.high == 1
    assert result.review_summary.low == 1
    assert result.review_summary.critical == 0
