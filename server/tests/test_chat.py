import pytest
from pydantic import ValidationError

from app.schemas.chat_schema import ChatRequest


def test_chat_request_valid():
    request = ChatRequest(
        prompt="Explain distributed inference",
        model="gpt2",
        max_tokens=32,
        temperature=0.7,
        stream=False,
    )

    assert request.prompt == "Explain distributed inference"
    assert request.max_tokens == 32


def test_chat_request_rejects_invalid_max_tokens():
    with pytest.raises(ValidationError):
        ChatRequest(
            prompt="Hello",
            max_tokens=0,
        )


def test_chat_request_accepts_streaming():
    request = ChatRequest(
        prompt="Hello",
        stream=True,
    )

    assert request.stream is True