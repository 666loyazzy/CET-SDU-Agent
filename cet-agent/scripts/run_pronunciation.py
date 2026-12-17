"""Start the CET web app and the isolated local analysis worker without printing configuration."""

import argparse
import os
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from urllib.request import ProxyHandler, build_opener


def wait_for_services(children, port, worker_port):
    local = build_opener(ProxyHandler({}))
    pending = {f"http://127.0.0.1:{port}/healthz", f"http://127.0.0.1:{worker_port}/health"}
    deadline = time.monotonic() + 120
    while pending:
        if any(child.poll() is not None for child in children):
            raise SystemExit("A CET service stopped during startup. See the error above.")
        if time.monotonic() > deadline:
            raise SystemExit("Startup timed out. Check the service logs above.")
        for url in tuple(pending):
            try:
                with local.open(url, timeout=1) as response:
                    if response.status == 200:
                        pending.remove(url)
            except OSError:
                pass
        if pending:
            time.sleep(0.35)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--worker-port", type=int, default=8001)
    parser.add_argument("--open-browser", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    worker_python = (
        root / ".speech-venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )
    if not worker_python.exists():
        raise SystemExit("Create .speech-venv and install speech_service/requirements.txt first.")
    for port in (args.port, args.worker_port):
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                raise SystemExit(
                    f"Port {port} is already in use. Select another port; existing services were not stopped."
                )
    env = dict(os.environ, PRONUNCIATION_SERVICE_URL=f"http://127.0.0.1:{args.worker_port}")
    children = []
    exit_code = 0
    try:
        children.append(
            subprocess.Popen(
                [
                    str(worker_python),
                    "-m",
                    "uvicorn",
                    "speech_service.app:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(args.worker_port),
                ],
                cwd=root,
                env=dict(env, CET_WEB_PORT=str(args.port)),
            )
        )
        children.append(
            subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "backend.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(args.port),
                ],
                cwd=root,
                env=env,
            )
        )
        wait_for_services(children, args.port, args.worker_port)
        url = f"http://127.0.0.1:{args.port}/vocab/#/"
        print(f"CET Agent V2.1 ready: {url}", flush=True)
        if args.open_browser:
            webbrowser.open(url)
        while all(child.poll() is None for child in children):
            time.sleep(0.5)
        exit_code = 1
    except KeyboardInterrupt:
        pass
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
