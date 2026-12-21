
import pytest

from app.utils.serialization import (
    Serializer,
    SerializationFormat,
    serialize_message,
    deserialize_message,
)


def test_json_serialization():
    serializer = Serializer()

    data = {
        "worker_id": "worker-1",
        "task_id": "task-101",
        "status": "completed",
    }

    encoded = serializer.serialize(
        data,
        SerializationFormat.JSON,
    )

    decoded = serializer.deserialize(
        encoded,
        SerializationFormat.JSON,
    )

    assert decoded == data


def test_binary_serialization():
    serializer = Serializer()

    data = b"distributed-memory-grid"

    encoded = serializer.serialize(
        data,
        SerializationFormat.BINARY,
    )

    decoded = serializer.deserialize(
        encoded,
        SerializationFormat.BINARY,
    )

    assert decoded == data


def test_pickle_serialization():
    serializer = Serializer()

    data = {
        "worker": "worker-1",
        "tasks": 10,
    }

    encoded = serializer.serialize(
        data,
        SerializationFormat.PICKLE,
    )

    decoded = serializer.deserialize(
        encoded,
        SerializationFormat.PICKLE,
    )

    assert decoded == data


def test_message_serialization():
    message = {
        "message_id": "msg-101",
        "sender": "worker-1",
        "receiver": "master-1",
        "message_type": "heartbeat",
    }

    encoded = serialize_message(message)
    decoded = deserialize_message(encoded)

    assert decoded == message
