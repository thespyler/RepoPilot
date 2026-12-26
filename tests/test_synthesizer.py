
import json
from unittest.mock import AsyncMock

import pytest

from backend.agents.synthesizer import SynthesizerAgent


# --------------------------------------------------
# FIXTURES
# --------------------------------------------------

@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def mock_ai_service():
    service = AsyncMock()
    service.generate_response.return_value = (
        "Consolidated engineering report"
    )
    return service


@pytest.fixture
def synthesizer(mock_ai_service):
    return SynthesizerAgent(ai_service=mock_ai_service)


# --------------------------------------------------
# REGRESSION TESTS
# --------------------------------------------------

@pytest.mark.anyio
async def test_structured_findings_are_preserved(
    synthesizer,
    mock_ai_service,
):
    review = {
        "review_summary": {
            "total_findings": 1,
            "critical": 0,
            "high": 0,
            "medium": 1,
            "low": 0,
            "informational": 0,
        },
        "findings": [
            {
                "finding_id": "BUG-001",
                "title": "Unsafe recursive traversal",
                "category": "bug",
                "classification": "potential_risk",
                "description": (
                    "Recursive traversal may exceed "
                    "the recursion limit."
                ),
                "severity": "medium",
                "confidence": "high",
                "verification_status": "unverified",
                "evidence_verification": "verified",
                "technical_reasoning": (
                    "No recursion depth protection "
                    "was identified."
                ),
                "conditions": (
                    "May occur with deeply nested input."
                ),
                "impact": "May cause a RecursionError.",
                "recommendation": (
                    "Consider an iterative implementation."
                ),
                "file_evidence": {
                    "file_path": "backend/solver.py",
                    "line_start": 20,
                    "line_end": 35,
                    "code_excerpt": "def solve(): ...",
                },
            }
        ],
    }

    review_json = json.dumps(review)

    result = await synthesizer.synthesize(
        "Repository uses Python.",
        review_json,
    )

    prompt = mock_ai_service.generate_response.call_args.args[0]

    assert result == "Consolidated engineering report"
    assert review_json in prompt
    assert "BUG-001" in prompt
    assert "potential_risk" in prompt
    assert "unverified" in prompt
    assert "verified" in prompt
    assert "backend/solver.py" in prompt
    assert "RecursionError" in prompt


@pytest.mark.anyio
async def test_all_structured_findings_are_preserved(
    synthesizer,
    mock_ai_service,
):
    review = {
        "findings": [
            {
                "finding_id": "BUG-001",
                "title": "Potential bug",
                "classification": "potential_risk",
                "severity": "medium",
            },
            {
                "finding_id": "DESIGN-001",
                "title": "Design weakness",
                "classification": "design_weakness",
                "severity": "low",
            },
        ]
    }

    review_json = json.dumps(review)

    await synthesizer.synthesize(
        "Technical analysis.",
        review_json,
    )

    prompt = mock_ai_service.generate_response.call_args.args[0]

    assert review_json in prompt
    assert "BUG-001" in prompt
    assert "DESIGN-001" in prompt
    assert "potential_risk" in prompt
    assert "design_weakness" in prompt


@pytest.mark.anyio
async def test_empty_findings_are_handled(
    synthesizer,
    mock_ai_service,
):
    review = {
        "review_summary": {
            "total_findings": 0,
        },
        "findings": [],
    }

    review_json = json.dumps(review)

    result = await synthesizer.synthesize(
        "Technical analysis.",
        review_json,
    )

    prompt = mock_ai_service.generate_response.call_args.args[0]

    assert result == "Consolidated engineering report"
    assert review_json in prompt
    assert '"findings": []' in prompt


@pytest.mark.anyio
async def test_non_object_json_is_handled(
    synthesizer,
    mock_ai_service,
):
    review = json.dumps([
        {
            "finding_id": "BUG-001",
            "severity": "medium",
        }
    ])

    await synthesizer.synthesize(
        "Technical analysis.",
        review,
    )

    prompt = mock_ai_service.generate_response.call_args.args[0]

    assert "not a JSON object" in prompt
    assert review in prompt


@pytest.mark.anyio
async def test_plain_text_review_is_accepted(
    synthesizer,
    mock_ai_service,
):
    review = (
        "The API does not currently implement authentication."
    )

    result = await synthesizer.synthesize(
        "FastAPI repository.",
        review,
    )

    prompt = mock_ai_service.generate_response.call_args.args[0]

    assert result == "Consolidated engineering report"
    assert "plain text" in prompt
    assert review in prompt


@pytest.mark.anyio
async def test_analysis_context_is_preserved(
    synthesizer,
    mock_ai_service,
):
    analysis = (
        "UNIQUE_ANALYSIS_CONTEXT: "
        "RepoPilot uses FastAPI, LangGraph and Gemini."
    )

    review = '{"findings": []}'

    await synthesizer.synthesize(
        analysis,
        review,
    )

    prompt = mock_ai_service.generate_response.call_args.args[0]

    assert analysis in prompt
    assert "TECHNICAL ANALYSIS REPORT" in prompt
    assert "CODE REVIEW REPORT" in prompt


@pytest.mark.anyio
async def test_ai_response_is_stripped(
    synthesizer,
    mock_ai_service,
):
    mock_ai_service.generate_response.return_value = (
        "  Consolidated report with whitespace.  \n"
    )

    result = await synthesizer.synthesize(
        "Valid analysis.",
        "Valid review.",
    )

    assert result == "Consolidated report with whitespace."


@pytest.mark.anyio
async def test_empty_ai_response_raises_value_error(
    synthesizer,
    mock_ai_service,
):
    mock_ai_service.generate_response.return_value = ""

    with pytest.raises(
        ValueError,
        match="AI returned an empty or invalid response",
    ):
        await synthesizer.synthesize(
            "Valid analysis.",
            "Valid review.",
        )


@pytest.mark.anyio
async def test_invalid_ai_response_raises_value_error(
    synthesizer,
    mock_ai_service,
):
    mock_ai_service.generate_response.return_value = None

    with pytest.raises(
        ValueError,
        match="AI returned an empty or invalid response",
    ):
        await synthesizer.synthesize(
            "Valid analysis.",
            "Valid review.",
        )


@pytest.mark.anyio
async def test_empty_input_reports_are_rejected(
    synthesizer,
    mock_ai_service,
):
    with pytest.raises(
        ValueError,
        match="Analysis report cannot be empty",
    ):
        await synthesizer.synthesize(
            "",
            "Valid review.",
        )

    with pytest.raises(
        ValueError,
        match="Review report cannot be empty",
    ):
        await synthesizer.synthesize(
            "Valid analysis.",
            "",
        )

    mock_ai_service.generate_response.assert_not_awaited()



@pytest.mark.anyio
@pytest.mark.parametrize(
    "analysis, review, expected_error",
    [
        (
            None,
            "Valid review.",
            "Analysis report must be a string",
        ),
        (
            "Valid analysis.",
            None,
            "Review report must be a string",
        ),
    ],
)
async def test_non_string_reports_are_rejected(
    synthesizer,
    mock_ai_service,
    analysis,
    review,
    expected_error,
):
    with pytest.raises(TypeError, match=expected_error):
        await synthesizer.synthesize(analysis, review)

    mock_ai_service.generate_response.assert_not_awaited()
