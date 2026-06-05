# -*- coding: utf-8 -*-
"""Start backend (waitress) + frontend (preview or dev) + optional browser."""
from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG_DIR = ROOT / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "launcher.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("launcher")


def _read_ports():
    p = ROOT / "config" / "runtime_port.json"
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    be = int(d.get("backend_port") or d.get("backend"))
    fe = int(d.get("frontend_port") or d.get("frontend"))
    return be, fe


def _venv_python() -> Path:
    if sys.platform == "win32":
        return ROOT / "runtime" / "venv" / "Scripts" / "python.exe"
    return ROOT / "runtime" / "venv" / "bin" / "python"


def _resolve_python() -> str:
    """macOS/Linux: conda env interpreter; Windows: bundled venv if present."""
    venv_py = _venv_python()
    if venv_py.is_file():
        return str(venv_py)
    if sys.platform != "win32":
        return sys.executable
    return str(venv_py)


def _run_backend_forever(py: str, port: int, stop_event: threading.Event):
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PORT"] = str(port)
    while not stop_event.is_set():
        cmd = [
            py,
            "-m",
            "waitress",
            "--listen=127.0.0.1:%d" % port,
            "--channel-timeout=3600",
            "backend.wsgi:application",
        ]
        log.info("backend cmd: %s", " ".join(cmd))
        try:
            with open(LOG_DIR / "backend.log", "a", encoding="utf-8") as out:
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(ROOT),
                    env=env,
                    stdout=out,
                    stderr=subprocess.STDOUT,
                )
            while proc.poll() is None:
                if stop_event.is_set():
                    proc.terminate()
                    return
                time.sleep(0.5)
            code = proc.returncode
            log.error("backend exited code=%s, restarting in 2s", code)
            with open(LOG_DIR / "error.log", "a", encoding="utf-8") as ef:
                ef.write("backend exit code=%s\n" % code)
            time.sleep(2)
        except Exception as e:
            log.exception("backend spawn error: %s", e)
            with open(LOG_DIR / "error.log", "a", encoding="utf-8") as ef:
                ef.write("backend spawn error: %s\n" % e)
            time.sleep(3)


def _which(name: str):
    from shutil import which

    return which(name)


def _run_frontend_preview(fe_port: int, stop_event: threading.Event):
    npm = _which("npm")
    if not npm:
        log.error("npm not found; install Node.js LTS.")
        return
    dist = ROOT / "frontend" / "dist"
    if not dist.is_dir():
        log.error("frontend/dist missing; run scripts/install_env.sh")
        return
    cmd = [
        npm,
        "run",
        "preview",
        "--",
        "--host",
        "127.0.0.1",
        "--port",
        str(fe_port),
        "--strictPort",
    ]
    _run_npm_frontend(cmd, fe_port, stop_event)


def _run_frontend_dev(fe_port: int, stop_event: threading.Event):
    npm = _which("npm")
    if not npm:
        log.error("npm not found; install Node.js LTS.")
        return
    cmd = [
        npm,
        "run",
        "dev",
        "--",
        "--host",
        "127.0.0.1",
        "--port",
        str(fe_port),
        "--strictPort",
    ]
    _run_npm_frontend(cmd, fe_port, stop_event)


def _run_npm_frontend(cmd: list, fe_port: int, stop_event: threading.Event):
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    log.info("frontend cmd: %s", " ".join(cmd))
    with open(LOG_DIR / "frontend.log", "a", encoding="utf-8") as out:
        proc = subprocess.Popen(
            cmd,
            cwd=str(ROOT / "frontend"),
            env=env,
            stdout=out,
            stderr=subprocess.STDOUT,
        )
    while proc.poll() is None:
        if stop_event.is_set():
            proc.terminate()
            return
        time.sleep(0.5)
    log.warning("frontend process ended code=%s", proc.returncode)


def main():
    parser = argparse.ArgumentParser(description="Smart Prison launcher")
    parser.add_argument(
        "--dev",
        action="store_true",
        help="Use Vite dev server (HMR) instead of preview on built dist",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not open the default browser",
    )
    args = parser.parse_args()

    be, fe = _read_ports()
    print("Backend Port:", be)
    print("Frontend Port:", fe)
    print("Mode:", "dev" if args.dev else "preview")

    py = _resolve_python()
    if not Path(py).is_file():
        log.error("Python not found: %s (run install.sh?)", py)
        sys.exit(1)

    stop = threading.Event()
    t_be = threading.Thread(target=_run_backend_forever, args=(py, be, stop), daemon=True)
    t_be.start()
    time.sleep(1.5)

    fe_fn = _run_frontend_dev if args.dev else _run_frontend_preview
    t_fe = threading.Thread(target=fe_fn, args=(fe, stop), daemon=True)
    t_fe.start()
    time.sleep(2.0)

    url = "http://127.0.0.1:%d/" % fe
    log.info("UI URL: %s", url)
    if not args.no_browser:
        try:
            webbrowser.open(url)
        except Exception as e:
            log.warning("browser open failed: %s", e)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        stop.set()
        log.info("shutdown")


if __name__ == "__main__":
    main()
