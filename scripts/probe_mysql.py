# -*- coding: utf-8 -*-
"""Optional MySQL reachability probe (runtime still uses SQLite in this bundle)."""
from __future__ import annotations

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    cfg_path = os.path.join(ROOT, "config", "database.json")
    if not os.path.isfile(cfg_path):
        print("No config/database.json; skip MySQL probe.")
        return
    with open(cfg_path, encoding="utf-8") as f:
        cfg = json.load(f)
    m = cfg.get("mysql") or {}
    try:
        import pymysql

        conn = pymysql.connect(
            host=m.get("host", "127.0.0.1"),
            port=int(m.get("port", 3306)),
            user=m.get("user", "root"),
            password=m.get("password", ""),
            connect_timeout=2,
        )
        conn.close()
        print("MySQL: reachable (optional). Bundle runtime remains SQLite unless you integrate ORM yourself.")
    except Exception as e:
        print("MySQL: not reachable (%s). Using SQLite." % e)


if __name__ == "__main__":
    main()
