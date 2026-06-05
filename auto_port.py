# -*- coding: utf-8 -*-
"""Pick free backend/frontend ports and write config/runtime_port.json."""
from __future__ import annotations

import json
import os
import socket

BUNDLE_ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BUNDLE_ROOT, "config", "runtime_port.json")

PREFERRED_BACKEND = [5000, 8000, 8080, 3000, 5173]
PREFERRED_FRONTEND = [5173, 3000, 8080, 8000, 5000]


def _port_busy(port: int) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.settimeout(0.3)
        r = s.connect_ex(("127.0.0.1", port))
        return r == 0
    except OSError:
        return True
    finally:
        s.close()


def _can_bind(port: int) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def _pick_port(preferred: list[int], avoid: set[int]) -> int:
    for p in preferred:
        if p in avoid:
            continue
        if _port_busy(p):
            continue
        if _can_bind(p):
            return p
    p = 20000
    while p < 65000:
        if p not in avoid and not _port_busy(p) and _can_bind(p):
            return p
        p += 1
    raise RuntimeError("no free port")


def main():
    os.makedirs(os.path.join(BUNDLE_ROOT, "config"), exist_ok=True)
    backend = _pick_port(PREFERRED_BACKEND, set())
    avoid = {backend}
    frontend = _pick_port(PREFERRED_FRONTEND, avoid)
    if frontend == backend:
        frontend = _pick_port([], {backend})

    data = {
        "backend_port": backend,
        "frontend_port": frontend,
        "backend": backend,
        "frontend": frontend,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    pub = os.path.join(BUNDLE_ROOT, "frontend", "public", "runtime_port.json")
    os.makedirs(os.path.dirname(pub), exist_ok=True)
    with open(pub, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print("Backend Port:", backend)
    print("Frontend Port:", frontend)
    print("Wrote", OUT)


if __name__ == "__main__":
    main()
