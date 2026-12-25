
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from backend.ai_service import (
    AIService,
    SYSTEM_INSTRUCTION,
    GEMINI_API_KEY,
    GEMINI_MODEL,
)


@pytest.fixture
def mock_gemini(monkeypatch):

    mock_generate = AsyncMock(
        return_value=SimpleNamespace(
            text="Generated repository analysis"
        )
    )

    mock_client = SimpleNamespace(
        aio=SimpleNamespace(
            models=SimpleNamespace(
                generate_content=mock_generate
            )
        )
    )

    mock_client_constructor = Mock(return_value=mock_client)

    mock_config = Mock(return_value="mock_generation_config")

    monkeypatch.setattr(
        "backend.ai_service.genai.Client",
        mock_client_constructor
    )

    monkeypatch.setattr(
        "backend.ai_service.types.GenerateContentConfig",
        mock_config
    )

    return SimpleNamespace(
        client=mock_client,
        client_constructor=mock_client_constructor,
        generate=mock_generate,
        config=mock_config
    )


def test_client_initialization(mock_gemini):

    service = AIService()

    mock_gemini.client_constructor.assert_called_once_with(
        api_key=GEMINI_API_KEY
    )

    assert service.client is mock_gemini.client


@pytest.mark.asyncio
async def test_successful_response(mock_gemini):

    service = AIService()

    result = await service.generate_response(
        "Analyze this repository"
    )

    assert result == "Generated repository analysis"


@pytest.mark.asyncio
async def test_empty_response(mock_gemini):

    mock_gemini.generate.return_value = SimpleNamespace(
        text=""
    )

    service = AIService()

    with pytest.raises(
        ValueError,
        match="Gemini returned an empty response"
    ):
        await service.generate_response("Analyze repository")


@pytest.mark.asyncio
async def test_none_response_text(mock_gemini):

    mock_gemini.generate.return_value = SimpleNamespace(
        text=None
    )

    service = AIService()

    with pytest.raises(
        ValueError,
        match="Gemini returned an empty response"
    ):
        await service.generate_response("Analyze repository")


@pytest.mark.asyncio
async def test_api_exception_propagates(mock_gemini):

    mock_gemini.generate.side_effect = RuntimeError(
        "Gemini API unavailable"
    )

    service = AIService()

    with pytest.raises(
        RuntimeError,
        match="Gemini API unavailable"
    ):
        await service.generate_response("Analyze repository")


@pytest.mark.asyncio
async def test_correct_model_and_prompt(mock_gemini):

    service = AIService()

    prompt = "Analyze this Python project"

    await service.generate_response(prompt)

    mock_gemini.generate.assert_awaited_once()

    kwargs = mock_gemini.generate.call_args.kwargs

    assert kwargs["model"] == GEMINI_MODEL
    assert kwargs["contents"] == prompt


@pytest.mark.asyncio
async def test_generation_configuration(mock_gemini):

    service = AIService()

    await service.generate_response("Analyze repository")

    mock_gemini.config.assert_called_once_with(
        system_instruction=SYSTEM_INSTRUCTION,
        temperature=0.2,
        max_output_tokens=4096
    )

    kwargs = mock_gemini.generate.call_args.kwargs

    assert kwargs["config"] == "mock_generation_config"
