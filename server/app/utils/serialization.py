
"""
Distributed Serialization Utilities.

Provides serialization and deserialization for:
- Python dictionaries and objects
- Distributed messages
- Datetime values
- NumPy arrays
- PyTorch tensors
- Bytes and binary payloads
- JSON-compatible metadata

Tensor serialization uses CPU byte representations.
For large tensors, use a dedicated binary transport or
shared-memory mechanism instead of JSON.
"""

import base64
import importlib
import json
import logging
import math
import pickle
import struct

from datetime import date, datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID


logger = logging.getLogger(__name__)


class SerializationError(Exception):
    """Raised when serialization fails."""


class DeserializationError(Exception):
    """Raised when deserialization fails."""


class SerializationFormat(str, Enum):
    JSON = "json"
    PICKLE = "pickle"
    BINARY = "binary"


class DistributedJSONEncoder(json.JSONEncoder):
    """JSON encoder supporting distributed application data types."""

    def default(self, obj: Any) -> Any:

        if isinstance(obj, datetime):
            return {
                "__type__": "datetime",
                "value": obj.isoformat(),
            }

        if isinstance(obj, date):
            return {
                "__type__": "date",
                "value": obj.isoformat(),
            }

        if isinstance(obj, Enum):
            return {
                "__type__": "enum",
                "class": obj.__class__.__name__,
                "value": obj.value,
            }

        if isinstance(obj, UUID):
            return {
                "__type__": "uuid",
                "value": str(obj),
            }

        if isinstance(obj, bytes):
            return {
                "__type__": "bytes",
                "value": base64.b64encode(obj).decode("ascii"),
            }

        if hasattr(obj, "to_dict"):
            return {
                "__type__": "object",
                "class": obj.__class__.__name__,
                "data": obj.to_dict(),
            }

        if hasattr(obj, "tolist"):
            return {
                "__type__": "array",
                "data": obj.tolist(),
            }

        raise TypeError(
            f"Object of type {type(obj).__name__} "
            "is not JSON serializable"
        )


def distributed_json_hook(data: dict[str, Any]) -> Any:
    """Restore supported values from JSON dictionaries."""

    object_type = data.get("__type__")

    if object_type == "datetime":
        return datetime.fromisoformat(data["value"])

    if object_type == "date":
        return date.fromisoformat(data["value"])

    if object_type == "uuid":
        return UUID(data["value"])

    if object_type == "bytes":
        return base64.b64decode(data["value"])

    if object_type == "array":
        try:
            import numpy as np

            return np.asarray(data["data"])

        except ImportError:
            return data["data"]

    # Enum and arbitrary application objects are intentionally
    # left as dictionaries. Reconstruct them using explicit
    # application-specific schemas.
    return data


class Serializer:
    """
    Central serialization manager.

    JSON is suitable for metadata and small messages.
    Pickle must only be used with trusted data.
    Binary encoding is suitable for raw bytes.
    """

    def __init__(
        self,
        default_format: SerializationFormat = SerializationFormat.JSON,
        max_payload_size: int = 256 * 1024 * 1024,
    ):
        self.default_format = SerializationFormat(default_format)

        if max_payload_size <= 0:
            raise ValueError(
                "max_payload_size must be positive"
            )

        self.max_payload_size = max_payload_size

    def serialize(
        self,
        data: Any,
        format: SerializationFormat | None = None,
    ) -> bytes:
        """Serialize an object into bytes."""

        selected_format = SerializationFormat(
            format or self.default_format
        )

        try:
            if selected_format == SerializationFormat.JSON:
                payload = json.dumps(
                    data,
                    cls=DistributedJSONEncoder,
                    separators=(",", ":"),
                    allow_nan=False,
                ).encode("utf-8")

            elif selected_format == SerializationFormat.PICKLE:
                payload = pickle.dumps(
                    data,
                    protocol=pickle.HIGHEST_PROTOCOL,
                )

            elif selected_format == SerializationFormat.BINARY:
                if not isinstance(data, bytes):
                    raise SerializationError(
                        "Binary format requires bytes input"
                    )

                payload = data

            else:
                raise SerializationError(
                    f"Unsupported format: {selected_format}"
                )

            self._validate_payload_size(payload)

            return payload

        except SerializationError:
            raise

        except Exception as exc:
            logger.exception("Serialization failed")

            raise SerializationError(
                f"Could not serialize data: {exc}"
            ) from exc

    def deserialize(
        self,
        payload: bytes,
        format: SerializationFormat | None = None,
    ) -> Any:
        """Deserialize bytes into a Python object."""

        if not isinstance(payload, bytes):
            raise DeserializationError(
                "Payload must be bytes"
            )

        self._validate_payload_size(payload)

        selected_format = SerializationFormat(
            format or self.default_format
        )

        try:
            if selected_format == SerializationFormat.JSON:
                return json.loads(
                    payload.decode("utf-8"),
                    object_hook=distributed_json_hook,
                )

            if selected_format == SerializationFormat.PICKLE:
                # Only deserialize pickle from trusted sources.
                return pickle.loads(payload)

            if selected_format == SerializationFormat.BINARY:
                return payload

            raise DeserializationError(
                f"Unsupported format: {selected_format}"
            )

        except DeserializationError:
            raise

        except Exception as exc:
            logger.exception("Deserialization failed")

            raise DeserializationError(
                f"Could not deserialize payload: {exc}"
            ) from exc

    def _validate_payload_size(self, payload: bytes) -> None:
        if len(payload) > self.max_payload_size:
            raise SerializationError(
                f"Payload exceeds maximum size of "
                f"{self.max_payload_size} bytes"
            )


def serialize_message(
    message: dict[str, Any],
) -> bytes:
    """Serialize a distributed message as JSON."""

    if not isinstance(message, dict):
        raise SerializationError(
            "Message must be a dictionary"
        )

    serializer = Serializer(
        default_format=SerializationFormat.JSON
    )

    return serializer.serialize(message)


def deserialize_message(
    payload: bytes,
) -> dict[str, Any]:
    """Deserialize a distributed message."""

    serializer = Serializer(
        default_format=SerializationFormat.JSON
    )

    result = serializer.deserialize(payload)

    if not isinstance(result, dict):
        raise DeserializationError(
            "Distributed message must decode to a dictionary"
        )

    return result


def serialize_tensor(tensor: Any) -> bytes:
    """
    Serialize a PyTorch tensor.

    The output contains a JSON metadata header followed by
    the raw tensor bytes.

    The tensor is moved to CPU before serialization.
    """

    try:
        import torch

        if not isinstance(tensor, torch.Tensor):
            raise SerializationError(
                "Input must be a PyTorch tensor"
            )

        cpu_tensor = tensor.detach().contiguous().cpu()

        tensor_bytes = (
            cpu_tensor.view(torch.uint8)
            .numpy()
            .tobytes()
        )

        metadata = {
            "dtype": str(cpu_tensor.dtype),
            "shape": list(cpu_tensor.shape),
            "requires_grad": bool(tensor.requires_grad),
            "payload_size": len(tensor_bytes),
        }

        header = json.dumps(
            metadata,
            separators=(",", ":"),
        ).encode("utf-8")

        return (
            struct.pack("!I", len(header))
            + header
            + tensor_bytes
        )

    except SerializationError:
        raise

    except ImportError as exc:
        raise SerializationError(
            "PyTorch is required for tensor serialization"
        ) from exc

    except Exception as exc:
        raise SerializationError(
            f"Tensor serialization failed: {exc}"
        ) from exc


def deserialize_tensor(
    payload: bytes,
    device: str = "cpu",
) -> Any:
    """
    Reconstruct a PyTorch tensor from serialized bytes.

    The destination device defaults to CPU.
    """

    try:
        import torch

        if len(payload) < 4:
            raise DeserializationError(
                "Invalid tensor payload"
            )

        header_length = struct.unpack(
            "!I",
            payload[:4],
        )[0]

        if header_length <= 0 or 4 + header_length > len(payload):
            raise DeserializationError(
                "Invalid tensor metadata header"
            )

        header = json.loads(
            payload[4:4 + header_length].decode("utf-8")
        )

        tensor_bytes = payload[4 + header_length:]

        if len(tensor_bytes) != header["payload_size"]:
            raise DeserializationError(
                "Tensor payload size mismatch"
            )

        dtype_name = header["dtype"].replace("torch.", "")

        dtype = getattr(torch, dtype_name, None)

        if dtype is None:
            raise DeserializationError(
                f"Unsupported tensor dtype: {dtype_name}"
            )

        shape = header["shape"]

        if not isinstance(shape, list):
            raise DeserializationError(
                "Invalid tensor shape"
            )

        element_count = math.prod(shape)

        element_size = torch.empty(
            (),
            dtype=dtype,
        ).element_size()

        expected_size = element_count * element_size

        if expected_size != len(tensor_bytes):
            raise DeserializationError(
                "Tensor shape and payload size do not match"
            )

        raw_tensor = torch.frombuffer(
            bytearray(tensor_bytes),
            dtype=torch.uint8,
        )

        tensor = (
            raw_tensor.view(dtype)
            .reshape(shape)
            .clone()
        )

        tensor = tensor.to(device)

        if header.get("requires_grad", False):
            if tensor.is_floating_point() or tensor.is_complex():
                tensor.requires_grad_(True)

        return tensor

    except (SerializationError, DeserializationError):
        raise

    except ImportError as exc:
        raise DeserializationError(
            "PyTorch is required for tensor deserialization"
        ) from exc

    except Exception as exc:
        raise DeserializationError(
            f"Tensor deserialization failed: {exc}"
        ) from exc


def serialize_numpy_array(array: Any) -> bytes:
    """Serialize a NumPy array with shape and dtype metadata."""

    try:
        import numpy as np

        if not isinstance(array, np.ndarray):
            raise SerializationError(
                "Input must be a NumPy array"
            )

        contiguous = np.ascontiguousarray(array)

        metadata = {
            "dtype": contiguous.dtype.str,
            "shape": list(contiguous.shape),
            "payload_size": contiguous.nbytes,
        }

        header = json.dumps(
            metadata,
            separators=(",", ":"),
        ).encode("utf-8")

        return (
            struct.pack("!I", len(header))
            + header
            + contiguous.tobytes()
        )

    except SerializationError:
        raise

    except ImportError as exc:
        raise SerializationError(
            "NumPy is required for array serialization"
        ) from exc

    except Exception as exc:
        raise SerializationError(
            f"NumPy serialization failed: {exc}"
        ) from exc


def deserialize_numpy_array(payload: bytes) -> Any:
    """Reconstruct a NumPy array from serialized bytes."""

    try:
        import numpy as np

        if len(payload) < 4:
            raise DeserializationError(
                "Invalid NumPy payload"
            )

        header_length = struct.unpack(
            "!I",
            payload[:4],
        )[0]

        if header_length <= 0 or 4 + header_length > len(payload):
            raise DeserializationError(
                "Invalid NumPy metadata header"
            )

        metadata = json.loads(
            payload[4:4 + header_length].decode("utf-8")
        )

        array_bytes = payload[4 + header_length:]

        if len(array_bytes) != metadata["payload_size"]:
            raise DeserializationError(
                "NumPy payload size mismatch"
            )

        dtype = np.dtype(metadata["dtype"])
        shape = metadata["shape"]

        expected_size = math.prod(shape) * dtype.itemsize

        if expected_size != len(array_bytes):
            raise DeserializationError(
                "NumPy shape and payload size do not match"
            )

        return np.frombuffer(
            array_bytes,
            dtype=dtype,
        ).reshape(shape).copy()

    except DeserializationError:
        raise

    except ImportError as exc:
        raise DeserializationError(
            "NumPy is required for array deserialization"
        ) from exc

    except Exception as exc:
        raise DeserializationError(
            f"NumPy deserialization failed: {exc}"
        ) from exc


def serialize_with_metadata(
    data: bytes,
    metadata: dict[str, Any] | None = None,
) -> bytes:
    """Combine metadata and binary data into one payload."""

    if not isinstance(data, bytes):
        raise SerializationError(
            "Binary data must be bytes"
        )

    header = json.dumps(
        metadata or {},
        cls=DistributedJSONEncoder,
        separators=(",", ":"),
    ).encode("utf-8")

    return (
        struct.pack("!I", len(header))
        + header
        + data
    )


def deserialize_with_metadata(
    payload: bytes,
) -> tuple[dict[str, Any], bytes]:
    """Separate metadata and binary data."""

    if len(payload) < 4:
        raise DeserializationError(
            "Invalid binary payload"
        )

    header_length = struct.unpack(
        "!I",
        payload[:4],
    )[0]

    if header_length <= 0 or 4 + header_length > len(payload):
        raise DeserializationError(
            "Invalid metadata header"
        )

    try:
        metadata = json.loads(
            payload[4:4 + header_length].decode("utf-8"),
            object_hook=distributed_json_hook,
        )

        if not isinstance(metadata, dict):
            raise DeserializationError(
                "Metadata must be a dictionary"
            )

        data = payload[4 + header_length:]

        return metadata, data

    except DeserializationError:
        raise

    except Exception as exc:
        raise DeserializationError(
            f"Metadata deserialization failed: {exc}"
        ) from exc
