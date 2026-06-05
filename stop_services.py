# -*- coding: utf-8 -*-
"""Stop launcher and listeners on configured backend/frontend ports."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNTIME_PORT = ROOT / "config" / "runtime_port.json"


def _read_ports() -> tuple[int, int] | None:
    if not RUNTIME_PORT.is_file():
        print("Missing config/runtime_port.json; cannot resolve ports.")
        return None
    with open(RUNTIME_PORT, encoding="utf-8") as f:
        d = json.load(f)
    be = int(d.get("backend_port") or d.get("backend"))
    fe = int(d.get("frontend_port") or d.get("frontend"))
    return be, fe


def _pids_listen_port_unix(port: int) -> set[int]:
    pids: set[int] = set()
    for cmd in (
        ["lsof", "-ti", f"tcp:{port}"],
        ["lsof", "-ti", f":{port}"],
    ):
        try:
            cp = subprocess.run(cmd, capture_output=True, text=True, check=False)
        except FileNotFoundError:
            continue
        for line in (cp.stdout or "").splitlines():
            line = line.strip()
            if line.isdigit():
                pids.add(int(line))
    return pids


def _pids_launcher_unix() -> set[int]:
    pids: set[int] = set()
    launcher = str((ROOT / "launcher.py").resolve())
    try:
        cp = subprocess.run(
            ["pgrep", "-f", launcher],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        return pids
    for line in (cp.stdout or "").splitlines():
        line = line.strip()
        if line.isdigit():
            pids.add(int(line))
    return pids


def _run_ps(script: str) -> tuple[int, str, str]:
    cp = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return cp.returncode, (cp.stdout or "").strip(), (cp.stderr or "").strip()


def _pids_launcher_tree_win() -> set[int]:
    launcher = (ROOT / "launcher.py").resolve()
    ps_path = str(launcher).replace("'", "''")
    script = (
        f"$p = '{ps_path}'; "
        "Get-CimInstance Win32_Process -Filter \"Name = 'python.exe'\" -ErrorAction SilentlyContinue | "
        "Where-Object { $_.CommandLine -and ($_.CommandLine -like ('*' + $p + '*')) } | "
        "ForEach-Object { $_.ProcessId }"
    )
    code, out, err = _run_ps(script)
    if code != 0 and err:
        print("WARN (launcher lookup):", err)
    pids: set[int] = set()
    for line in out.splitlines():
        line = line.strip()
        if line.isdigit():
            pids.add(int(line))
    return pids


def _pids_listen_port_win(port: int) -> set[int]:
    script = (
        f"$c = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort {port} "
        "-State Listen -ErrorAction SilentlyContinue; "
        "if ($null -eq $c) { exit 0 }; "
        "$c | Select-Object -ExpandProperty OwningProcess -Unique"
    )
    code, out, err = _run_ps(script)
    if code != 0:
        if err:
            print("WARN (Get-NetTCPConnection):", err)
        return set()
    pids: set[int] = set()
    for line in out.splitlines():
        line = line.strip()
        if line.isdigit():
            pids.add(int(line))
    return pids


def _kill_pid(pid: int, tree: bool = False) -> None:
    print(f"Stopping PID {pid} ...")
    if sys.platform == "win32":
        flag = "/T" if tree else ""
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/F"] + ([flag] if flag else []),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    else:
        import signal

        try:
            os_kill = __import__("os").kill
            os_kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        except PermissionError:
            subprocess.run(["kill", "-9", str(pid)], check=False)


def _stop_unix(be: int, fe: int) -> int:
    pids = _pids_launcher_unix()
    if not pids:
        print("No launcher process; stopping listeners on configured ports ...")
        pids |= _pids_listen_port_unix(be)
        pids |= _pids_listen_port_unix(fe)
    if not pids:
        print(f"Nothing to stop (ports backend={be}, frontend={fe}).")
        return 0
    for pid in sorted(pids):
        _kill_pid(pid)
    leftover = _pids_listen_port_unix(be) | _pids_listen_port_unix(fe)
    leftover -= pids
    for pid in sorted(leftover):
        _kill_pid(pid)
    print("Done.")
    return 0


def _stop_win(be: int, fe: int) -> int:
    pids = _pids_launcher_tree_win()
    if not pids:
        print("No launcher.py process; trying listeners on configured ports ...")
        pids |= _pids_listen_port_win(be)
        pids |= _pids_listen_port_win(fe)
    if not pids:
        print(f"Nothing to stop (ports backend={be}, frontend={fe}).")
        return 0
    for pid in sorted(pids):
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    leftover = _pids_listen_port_win(be) | _pids_listen_port_win(fe)
    leftover -= pids
    for pid in sorted(leftover):
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    print("Done.")
    return 0


def main() -> int:
    ports = _read_ports()
    if ports is None:
        return 1
    be, fe = ports
    if sys.platform == "win32":
        return _stop_win(be, fe)
    return _stop_unix(be, fe)


if __name__ == "__main__":
    raise SystemExit(main())
