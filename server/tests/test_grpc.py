import pytest

from app.distributed.communication.protocol import (
    inference_pb2,
    inference_pb2_grpc,
)


def test_inference_request_creation():
    request = inference_pb2.InferenceRequest(
        request_id="request-001",
        model_id="gpt2",
        prompt="Hello distributed inference",
        max_tokens=32,
        temperature=0.7,
    )

    assert request.request_id == "request-001"
    assert request.model_id == "gpt2"
    assert request.max_tokens == 32


def test_inference_response_creation():
    response = inference_pb2.InferenceResponse(
        request_id="request-001",
        generated_text="Hello from worker",
        prompt_tokens=5,
        generated_tokens=4,
        latency_ms=120.5,
        finish_reason="stop",
        success=True,
    )

    assert response.success is True
    assert response.generated_text == "Hello from worker"


def test_inference_request_serialization():
    request = inference_pb2.InferenceRequest(
        request_id="request-002",
        model_id="gpt2",
        prompt="Test serialization",
    )

    serialized = request.SerializeToString()

    restored = inference_pb2.InferenceRequest()
    restored.ParseFromString(serialized)

    assert restored.request_id == request.request_id
    assert restored.prompt == request.prompt


def test_grpc_service_stub_exists():
    assert hasattr(
        inference_pb2_grpc,
        "InferenceServiceStub",
    )


def test_streaming_token_message():
    token = inference_pb2.TokenResponse(
        request_id="request-003",
        token="Hello",
        token_id=100,
        is_final=False,
    )

    assert token.token == "Hello"
    assert token.is_final is False