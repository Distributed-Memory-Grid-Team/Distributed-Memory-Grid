
from pathlib import Path
import re
import sys

try:
    from grpc_tools import protoc
except ImportError:
    print(
        "ERROR: grpcio-tools is not installed.\n"
        "Install it using: pip install grpcio-tools"
    )
    sys.exit(1)


BACKEND_DIR = Path(__file__).resolve().parent.parent

PROTO_DIR = (
    BACKEND_DIR
    / "app"
    / "distributed"
    / "communication"
    / "protocol"
)

PROTO_FILE = PROTO_DIR / "inference.proto"


def generate_proto():
    if not PROTO_FILE.exists():
        print(f"ERROR: Protocol file not found: {PROTO_FILE}")
        return False

    arguments = [
        "grpc_tools.protoc",
        f"-I{PROTO_DIR}",
        f"--python_out={PROTO_DIR}",
        f"--grpc_python_out={PROTO_DIR}",
        str(PROTO_FILE),
    ]

    result = protoc.main(arguments)

    if result != 0:
        print(f"ERROR: Protocol generation failed with code {result}")
        return False

    grpc_file = PROTO_DIR / "inference_pb2_grpc.py"

    if grpc_file.exists():
        content = grpc_file.read_text(encoding="utf-8")

        # Make the generated import compatible with the protocol package.
        content = re.sub(
            r"^import inference_pb2 as ",
            "from . import inference_pb2 as ",
            content,
            flags=re.MULTILINE,
        )

        grpc_file.write_text(content, encoding="utf-8")

    print("Protocol generation completed.")
    print(f"Generated: {PROTO_DIR / 'inference_pb2.py'}")
    print(f"Generated: {grpc_file}")

    return True


if __name__ == "__main__":
    success = generate_proto()
    sys.exit(0 if success else 1)
