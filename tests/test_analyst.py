
import pytest
from unittest.mock import AsyncMock

from backend.agents.analyst import AnalystAgent


@pytest.fixture
def mock_ai_service():
    service = AsyncMock()
    service.generate_response.return_value = "Repository analysis"
    return service


@pytest.fixture
def analyst(mock_ai_service):
    return AnalystAgent(ai_service=mock_ai_service)


@pytest.mark.asyncio
async def test_valid_analysis(analyst, mock_ai_service):
    context = "Python project using FastAPI"

    result = await analyst.analyze(context)

    assert result == "Repository analysis"
    mock_ai_service.generate_response.assert_awaited_once()


@pytest.mark.asyncio
async def test_empty_context(analyst):
    with pytest.raises(ValueError, match="cannot be empty"):
        await analyst.analyze("")


@pytest.mark.asyncio
async def test_whitespace_context(analyst):
    with pytest.raises(ValueError, match="cannot be empty"):
        await analyst.analyze("   \n\t")


@pytest.mark.asyncio
async def test_ai_service_exception(analyst, mock_ai_service):
    mock_ai_service.generate_response.side_effect = RuntimeError(
        "AI service unavailable"
    )

    with pytest.raises(RuntimeError, match="AI service unavailable"):
        await analyst.analyze("Valid repository context")


@pytest.mark.asyncio
async def test_empty_ai_response(analyst, mock_ai_service):
    mock_ai_service.generate_response.return_value = ""

    result = await analyst.analyze("Valid repository context")

    assert result == ""


@pytest.mark.asyncio
async def test_prompt_contains_repository_context(
    analyst, mock_ai_service
):
    context = "UNIQUE_REPOSITORY_CONTEXT"

    await analyst.analyze(context)

    prompt = mock_ai_service.generate_response.call_args.args[0]

    assert context in prompt
    assert "REPOSITORY CONTEXT" in prompt
    assert "Senior Software Architect" in prompt


@pytest.mark.asyncio
async def test_call_returns_analysis(analyst):
    state = {
        "repository_context": "Python backend project"
    }

    result = await analyst(state)

    assert result == {"analysis": "Repository analysis"}


@pytest.mark.asyncio
async def test_call_with_missing_context(analyst):
    with pytest.raises(ValueError, match="cannot be empty"):
        await analyst({})
