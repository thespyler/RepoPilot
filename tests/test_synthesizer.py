
import pytest
from unittest.mock import AsyncMock

from backend.agents.synthesizer import SynthesizerAgent


@pytest.fixture
def mock_ai_service():
    service = AsyncMock()
    service.generate_response.return_value = (
        "# Consolidated Engineering Report\n"
        "The repository uses FastAPI and LangGraph."
    )
    return service


@pytest.fixture
def synthesizer(mock_ai_service):
    return SynthesizerAgent(ai_service=mock_ai_service)


@pytest.mark.anyio

async def test_valid_synthesis(synthesizer, mock_ai_service):

    analysis = "Repository uses FastAPI and LangGraph."
    review = "Found one potential code quality issue."

    result = await synthesizer.synthesize(analysis, review)

    assert isinstance(result, str)
    assert "Consolidated Engineering Report" in result

    mock_ai_service.generate_response.assert_awaited_once()


@pytest.mark.anyio

async def test_empty_analysis(synthesizer):

    with pytest.raises(ValueError, match="Analysis report"):
        await synthesizer.synthesize("", "Valid review")


@pytest.mark.anyio

async def test_empty_review_report(synthesizer):

    with pytest.raises(ValueError, match="Review report"):
        await synthesizer.synthesize("Valid analysis", "")


@pytest.mark.anyio

async def test_whitespace_analysis(synthesizer):

    with pytest.raises(ValueError, match="Analysis report"):
        await synthesizer.synthesize("   ", "Valid review")


@pytest.mark.anyio

async def test_whitespace_review_report(synthesizer):

    with pytest.raises(ValueError, match="Review report"):
        await synthesizer.synthesize("Valid analysis", "   ")


@pytest.mark.anyio

async def test_invalid_analysis_type(synthesizer):

    with pytest.raises(TypeError, match="Analysis report"):
        await synthesizer.synthesize(None, "Valid review")


@pytest.mark.anyio

async def test_invalid_review_type(synthesizer):

    with pytest.raises(TypeError, match="Review report"):
        await synthesizer.synthesize("Valid analysis", None)


@pytest.mark.anyio

async def test_empty_ai_response(synthesizer, mock_ai_service):

    mock_ai_service.generate_response.return_value = "   "

    with pytest.raises(ValueError, match="AI returned"):
        await synthesizer.synthesize(
            "Valid analysis",
            "Valid review"
        )
