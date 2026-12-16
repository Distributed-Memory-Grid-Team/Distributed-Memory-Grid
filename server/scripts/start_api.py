import os
import sys
import argparse
import uvicorn

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_PATH = os.path.join(PROJECT_ROOT, "backend")

if BACKEND_PATH not in sys.path:
    sys.path.insert(0, BACKEND_PATH)


def main():
    parser = argparse.ArgumentParser(
        description="Start Distributed Memory Grid API"
    )

    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true")

    args = parser.parse_args()

    print("=" * 55)
    print("DISTRIBUTED MEMORY GRID - API SERVER")
    print("=" * 55)
    print(f"Host: {args.host}")
    print(f"Port: {args.port}")
    print(f"API: http://127.0.0.1:{args.port}")
    print(f"Docs: http://127.0.0.1:{args.port}/docs")
    print("=" * 55)

    uvicorn.run(
        "app.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
    )


if __name__ == "__main__":
    main()