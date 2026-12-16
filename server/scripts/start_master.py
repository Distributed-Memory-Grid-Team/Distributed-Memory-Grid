import os
import sys
import argparse
import asyncio
import signal

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_PATH = os.path.join(PROJECT_ROOT, "backend")

if BACKEND_PATH not in sys.path:
    sys.path.insert(0, BACKEND_PATH)

from app.distributed.master.master_node import MasterNode


async def run_master(host: str, port: int):
    master = MasterNode(
        host=host,
        port=port,
    )

    print("=" * 55)
    print("DISTRIBUTED MEMORY GRID - MASTER NODE")
    print("=" * 55)

    await master.start()

    print("Master node started successfully.")
    print(f"Host: {host}")
    print(f"Port: {port}")
    print("Waiting for worker nodes...")
    print("Press CTRL+C to stop.")
    print("=" * 55)

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except (NotImplementedError, RuntimeError):
            # Windows may not support every asyncio signal handler.
            pass

    try:
        await stop_event.wait()
    finally:
        print("\nStopping master node...")
        await master.stop()
        print("Master node stopped.")


def main():
    parser = argparse.ArgumentParser(
        description="Start Distributed Memory Grid Master"
    )

    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=50051)

    args = parser.parse_args()

    try:
        asyncio.run(run_master(args.host, args.port))
    except KeyboardInterrupt:
        print("\nMaster interrupted by user.")


if __name__ == "__main__":
    main()