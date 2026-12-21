
import argparse
import os
import shlex
import signal
import subprocess
import sys
import time
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parent.parent

processes = []


def start_process(name, command, worker_id=None):
    environment = os.environ.copy()

    if worker_id:
        environment["WORKER_ID"] = worker_id

    environment["PYTHONPATH"] = (
        str(BACKEND_DIR)
        + os.pathsep
        + environment.get("PYTHONPATH", "")
    )

    process = subprocess.Popen(
        command,
        cwd=BACKEND_DIR,
        env=environment,
    )

    processes.append((name, process))

    print(
        f"[STARTED] {name} | PID: {process.pid}",
        flush=True,
    )

    return process


def stop_cluster():
    print("\n[CLUSTER] Shutting down processes...", flush=True)

    for name, process in reversed(processes):
        if process.poll() is None:
            print(f"[STOPPING] {name}", flush=True)
            process.terminate()

    for name, process in reversed(processes):
        if process.poll() is None:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                print(f"[FORCE STOP] {name}", flush=True)
                process.kill()
                process.wait()

    print("[CLUSTER] Shutdown complete.", flush=True)


def monitor_cluster():
    while True:
        for name, process in processes:
            exit_code = process.poll()

            if exit_code is not None:
                raise RuntimeError(
                    f"{name} exited unexpectedly with code {exit_code}"
                )

        time.sleep(1)


def main():
    parser = argparse.ArgumentParser(
        description="Start a local Distributed Memory Grid cluster."
    )

    parser.add_argument(
        "--master-command",
        required=True,
        help='Master startup command, e.g. "python -m your_master_entrypoint"',
    )

    parser.add_argument(
        "--worker-command",
        required=True,
        help='Worker command. Use {worker_id} where the worker ID belongs.',
    )

    parser.add_argument(
        "--workers",
        type=int,
        default=2,
        help="Number of worker processes to start. Default: 2",
    )

    parser.add_argument(
        "--startup-delay",
        type=float,
        default=2.0,
        help="Seconds to wait after starting the master. Default: 2",
    )

    args = parser.parse_args()

    if args.workers < 1:
        parser.error("--workers must be at least 1")

    if args.startup_delay < 0:
        parser.error("--startup-delay cannot be negative")

    master_command = shlex.split(args.master_command)

    if not master_command:
        parser.error("Master command cannot be empty")

    worker_template = args.worker_command

    if not worker_template.strip():
        parser.error("Worker command cannot be empty")

    try:
        print("[CLUSTER] Starting master...", flush=True)
        master = start_process("master", master_command)

        time.sleep(args.startup_delay)

        if master.poll() is not None:
            raise RuntimeError("Master process exited during startup.")

        for index in range(1, args.workers + 1):
            worker_id = f"worker-{index}"

            worker_command = shlex.split(
                worker_template.format(worker_id=worker_id)
            )

            if not worker_command:
                raise ValueError(
                    f"Worker command is empty for {worker_id}"
                )

            start_process(
                name=worker_id,
                command=worker_command,
                worker_id=worker_id,
            )

        print(
            f"\n[CLUSTER] Running: 1 master, {args.workers} workers.",
            flush=True,
        )
        print("[CLUSTER] Press Ctrl+C to stop.", flush=True)

        monitor_cluster()

    except KeyboardInterrupt:
        print("\n[CLUSTER] Ctrl+C received.", flush=True)

    except Exception as error:
        print(f"\n[CLUSTER ERROR] {error}", flush=True)

    finally:
        stop_cluster()


if __name__ == "__main__":
    main()
