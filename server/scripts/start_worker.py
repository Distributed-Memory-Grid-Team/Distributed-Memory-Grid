import os
import sys
import argparse
import asyncio
import signal
import socket
import platform

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_PATH = os.path.join(PROJECT_ROOT, "backend")

if BACKEND_PATH not in sys.path:
    sys.path.insert(0, BACKEND_PATH)

from app.distributed.master.master_node import MasterNode
from app.distributed.worker.worker_node import WorkerNode


async def run_worker(worker_id: str, master_host: str, master_port: int):
    master = MasterNode()

    worker = WorkerNode(
        worker_id=worker_id,
        master_node=master,
        hostname=socket.gethostname(),
        ip_address="127.0.0.1",
    )

    print("=" * 55)
    print("DISTRIBUTED MEMORY GRID - WORKER NODE")
    print("=" * 55)
    print(f"Worker ID: {worker_id}")
    print(f"Hostname: {platform.node()}")
    print(f"Master: {master_host}:{master_port}")
    print("=" * 55)

    # The current WorkerNode communicates directly with a MasterNode
    # object in this process. It does not connect over the network.
    await master.start()
    await worker.start()

    print("Worker started using local in-process master.")
    print("Press CTRL+C to stop.")

    stop_event = asyncio.Event()
    loop = asyncio.get_running_loop()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, stop_event.set)
        except (NotImplementedError, RuntimeError):
            pass

    try:
        await stop_event.wait()
    finally:
        print("\nStopping worker...")
        await worker.stop()
        await master.stop()
        print("Worker stopped.")


def main():
    parser = argparse.ArgumentParser(
        description="Start Distributed Memory Grid Worker"
    )

    parser.add_argument(
        "--worker-id",
        default=f"worker-{socket.gethostname()}",
    )

    parser.add_argument("--master-host", default="127.0.0.1")
    parser.add_argument("--master-port", type=int, default=50051)

    args = parser.parse_args()

    try:
        asyncio.run(
            run_worker(
                args.worker_id,
                args.master_host,
                args.master_port,
            )
        )
    except KeyboardInterrupt:
        print("\nWorker interrupted by user.")


if __name__ == "__main__":
    main()