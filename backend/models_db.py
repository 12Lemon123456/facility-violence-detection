# -*- coding: utf-8 -*-
"""SQLite data layer (default). MySQL: import database/init.sql and point app to external sync if needed."""
import os
import sqlite3
from datetime import datetime


def get_db_path():
    from backend.config import SQLITE_DB

    return SQLITE_DB


def init_db():
    db = get_db_path()
    os.makedirs(os.path.dirname(db) or ".", exist_ok=True)
    conn = sqlite3.connect(db)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS user (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'guard',
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS alert (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_path TEXT,
            alert_time TEXT NOT NULL,
            frame_idx INTEGER,
            prob REAL,
            snapshot_path TEXT,
            prisoner_id INTEGER,
            created_at TEXT,
            user_id INTEGER
        );
        CREATE TABLE IF NOT EXISTS prisoner (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prisoner_code TEXT UNIQUE,
            name TEXT NOT NULL,
            gender TEXT,
            unit TEXT,
            risk_level INTEGER,
            remarks TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS video_prisoner_map (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_key TEXT UNIQUE NOT NULL,
            prisoner_id INTEGER,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS config (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TEXT
        );

        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            role TEXT,
            action TEXT NOT NULL,
            detail TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS change_request (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            requester_id INTEGER NOT NULL,
            requester_username TEXT NOT NULL,
            requester_role TEXT NOT NULL,
            resource_type TEXT NOT NULL,
            action TEXT NOT NULL,
            resource_label TEXT,
            payload_json TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            reviewer_id INTEGER,
            reviewer_username TEXT,
            review_comment TEXT,
            created_at TEXT NOT NULL,
            reviewed_at TEXT
        );
    """
    )

    cols = [r[1] for r in conn.execute("PRAGMA table_info(alert)").fetchall()]
    if "prisoner_id" not in cols:
        conn.execute("ALTER TABLE alert ADD COLUMN prisoner_id INTEGER")
    if "user_id" not in cols:
        conn.execute("ALTER TABLE alert ADD COLUMN user_id INTEGER")

    conn.execute(
        "INSERT OR IGNORE INTO config (key, value, updated_at) VALUES (?, ?, ?)",
        ("threshold", "0.7", datetime.now().isoformat()),
    )
    conn.execute(
        "INSERT OR IGNORE INTO config (key, value, updated_at) VALUES (?, ?, ?)",
        ("consecutive", "3", datetime.now().isoformat()),
    )
    import hashlib

    pw_admin = hashlib.sha256("admin123".encode()).hexdigest()
    pw_test = hashlib.sha256("test123".encode()).hexdigest()
    conn.execute(
        "INSERT OR IGNORE INTO user (username, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
        ("admin", pw_admin, "admin", datetime.now().isoformat()),
    )
    conn.execute(
        "INSERT OR IGNORE INTO user (username, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
        ("test", pw_test, "guard", datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def add_audit_log(user_id, username, role, action, detail=None):
    conn = sqlite3.connect(get_db_path())
    conn.execute(
        """
        INSERT INTO audit_log (user_id, username, role, action, detail, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (user_id, username, role, action, detail, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def list_audit_logs(limit=200):
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT id, username, role, action, detail, created_at
        FROM audit_log
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_config():
    conn = sqlite3.connect(get_db_path())
    row = conn.execute("SELECT key, value FROM config").fetchall()
    conn.close()
    return dict(row) if row else {}


def set_config(key, value):
    conn = sqlite3.connect(get_db_path())
    conn.execute(
        "INSERT OR REPLACE INTO config (key, value, updated_at) VALUES (?, ?, ?)",
        (key, str(value), datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def get_user_by_username(username):
    conn = sqlite3.connect(get_db_path())
    row = conn.execute(
        "SELECT id, username, password_hash, role FROM user WHERE username = ?",
        (username,),
    ).fetchone()
    conn.close()
    return row


def create_user(username, password, role="guard"):
    username = (username or "").strip()
    if not username:
        return False, "用户名为空"
    if not password or len(password) < 6:
        return False, "密码至少 6 位"
    if get_user_by_username(username):
        return False, "用户名已存在"
    import hashlib

    password_hash = hashlib.sha256(password.encode()).hexdigest()
    conn = sqlite3.connect(get_db_path())
    try:
        conn.execute(
            "INSERT INTO user (username, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, datetime.now().isoformat()),
        )
        conn.commit()
        return True, None
    except sqlite3.IntegrityError:
        return False, "用户名已存在"
    finally:
        conn.close()


def add_alert_with_prisoner_id(
    video_path, alert_time, frame_idx, prob, snapshot_path, prisoner_id, user_id=None
):
    conn = sqlite3.connect(get_db_path())
    conn.execute(
        """INSERT INTO alert (video_path, alert_time, frame_idx, prob, snapshot_path, prisoner_id, created_at, user_id)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            video_path,
            alert_time,
            frame_idx,
            prob,
            snapshot_path,
            prisoner_id,
            datetime.now().isoformat(),
            user_id,
        ),
    )
    conn.commit()
    conn.close()


def list_alerts(limit=100):
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT
            a.id, a.video_path, a.alert_time, a.frame_idx, a.prob, a.snapshot_path, a.created_at,
            a.prisoner_id,
            p.prisoner_code, p.name AS prisoner_name, p.gender, p.unit, p.risk_level, p.remarks
        FROM alert a
        LEFT JOIN prisoner p ON p.id = a.prisoner_id
        ORDER BY a.id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def create_prisoner(prisoner_code, name, gender=None, unit=None, risk_level=None, remarks=None):
    prisoner_code = (prisoner_code or "").strip()
    name = (name or "").strip()
    if not prisoner_code:
        return False, "服刑人员编号不能为空"
    if not name:
        return False, "姓名不能为空"
    conn = sqlite3.connect(get_db_path())
    try:
        conn.execute(
            """
            INSERT INTO prisoner (prisoner_code, name, gender, unit, risk_level, remarks, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (prisoner_code, name, gender, unit, risk_level, remarks, datetime.now().isoformat()),
        )
        conn.commit()
        return True, None
    except sqlite3.IntegrityError:
        return False, "编号已存在"
    finally:
        conn.close()


def list_prisoners(limit=500):
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT id, prisoner_code, name, gender, unit, risk_level, remarks, created_at
        FROM prisoner
        ORDER BY id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_prisoner_id_by_video_key(video_key):
    video_key = (video_key or "").strip()
    if not video_key:
        return None
    conn = sqlite3.connect(get_db_path())
    row = conn.execute(
        "SELECT prisoner_id FROM video_prisoner_map WHERE video_key = ?",
        (video_key,),
    ).fetchone()
    conn.close()
    return row[0] if row else None


def set_video_prisoner_mapping(video_key, prisoner_id):
    video_key = (video_key or "").strip()
    if not video_key:
        return False, "video_key 不能为空（建议用文件名，如 V_12.mp4）"
    conn = sqlite3.connect(get_db_path())
    try:
        conn.execute(
            """
            INSERT INTO video_prisoner_map (video_key, prisoner_id, created_at)
            VALUES (?, ?, ?)
            ON CONFLICT(video_key) DO UPDATE SET
                prisoner_id = excluded.prisoner_id,
                created_at = excluded.created_at
            """,
            (video_key, prisoner_id, datetime.now().isoformat()),
        )
        conn.commit()
        return True, None
    finally:
        conn.close()


def list_video_prisoner_mappings(limit=500):
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT
            m.id, m.video_key, m.prisoner_id,
            p.prisoner_code, p.name AS prisoner_name
        FROM video_prisoner_map m
        LEFT JOIN prisoner p ON p.id = m.prisoner_id
        ORDER BY m.id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def list_distinct_units(limit=2000):
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT DISTINCT TRIM(unit) AS unit
        FROM prisoner
        WHERE unit IS NOT NULL AND TRIM(unit) <> ''
        ORDER BY unit
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()
    return [r["unit"] for r in rows if r["unit"]]


def list_users(limit=200):
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT id, username, role, created_at FROM user ORDER BY id ASC LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


_ALLOWED_TABLES = frozenset({"user", "alert", "prisoner", "video_prisoner_map", "config", "audit_log"})


def count_rows(table: str) -> int:
    if table not in _ALLOWED_TABLES:
        raise ValueError("invalid table")
    conn = sqlite3.connect(get_db_path())
    n = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    conn.close()
    return int(n)


# --- Alert CRUD ---


def get_alert(alert_id: int):
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM alert WHERE id = ?", (alert_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def create_alert_manual(
    video_path=None,
    alert_time=None,
    frame_idx=None,
    prob=None,
    snapshot_path=None,
    prisoner_id=None,
    user_id=None,
):
    if not alert_time:
        return False, "报警时间不能为空"
    conn = sqlite3.connect(get_db_path())
    conn.execute(
        """INSERT INTO alert (video_path, alert_time, frame_idx, prob, snapshot_path, prisoner_id, created_at, user_id)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            video_path,
            alert_time,
            frame_idx,
            prob,
            snapshot_path,
            prisoner_id,
            datetime.now().isoformat(),
            user_id,
        ),
    )
    conn.commit()
    conn.close()
    return True, None


def update_alert(alert_id, **fields):
    row = get_alert(alert_id)
    if not row:
        return False, "记录不存在"
    allowed = ("video_path", "alert_time", "frame_idx", "prob", "snapshot_path", "prisoner_id")
    sets, vals = [], []
    for k in allowed:
        if k not in fields:
            continue
        val = fields[k]
        # prisoner_id 允许写入 None（解除关联）；其它字段跳过 None
        if k != "prisoner_id" and val is None:
            continue
        if k == "prisoner_id" and val is not None:
            try:
                val = int(val)
            except (TypeError, ValueError):
                return False, "服刑人员 ID 须为整数"
        sets.append(f"{k} = ?")
        vals.append(val)
    if not sets:
        return False, "无有效更新字段"
    vals.append(alert_id)
    conn = sqlite3.connect(get_db_path())
    conn.execute(f"UPDATE alert SET {', '.join(sets)} WHERE id = ?", vals)
    conn.commit()
    conn.close()
    return True, None


def delete_alert(alert_id: int):
    conn = sqlite3.connect(get_db_path())
    cur = conn.execute("DELETE FROM alert WHERE id = ?", (alert_id,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        return False, "记录不存在"
    return True, None


# --- User CRUD ---


def get_user(user_id: int):
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT id, username, role, created_at FROM user WHERE id = ?", (user_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def update_user(user_id, role=None, password=None):
    row = get_user(user_id)
    if not row:
        return False, "用户不存在"
    if row["username"] == "admin" and role and role != "admin":
        return False, "不能降级默认管理员"
    conn = sqlite3.connect(get_db_path())
    if role is not None:
        conn.execute("UPDATE user SET role = ? WHERE id = ?", (role, user_id))
    if password:
        import hashlib

        conn.execute(
            "UPDATE user SET password_hash = ? WHERE id = ?",
            (hashlib.sha256(password.encode()).hexdigest(), user_id),
        )
    conn.commit()
    conn.close()
    return True, None


def delete_user(user_id: int):
    row = get_user(user_id)
    if not row:
        return False, "用户不存在"
    if row["username"] == "admin":
        return False, "不能删除默认管理员"
    conn = sqlite3.connect(get_db_path())
    conn.execute("DELETE FROM user WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
    return True, None


# --- Audit CRUD ---


def get_audit_log(log_id: int):
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM audit_log WHERE id = ?", (log_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_audit_log(log_id, action=None, detail=None):
    if not get_audit_log(log_id):
        return False, "记录不存在"
    conn = sqlite3.connect(get_db_path())
    if action is not None:
        conn.execute("UPDATE audit_log SET action = ? WHERE id = ?", (action, log_id))
    if detail is not None:
        conn.execute("UPDATE audit_log SET detail = ? WHERE id = ?", (detail, log_id))
    conn.commit()
    conn.close()
    return True, None


def delete_audit_log(log_id: int):
    conn = sqlite3.connect(get_db_path())
    cur = conn.execute("DELETE FROM audit_log WHERE id = ?", (log_id,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        return False, "记录不存在"
    return True, None


# --- Prisoner CRUD ---


def get_prisoner(prisoner_id: int):
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM prisoner WHERE id = ?", (prisoner_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_prisoner(prisoner_id, **fields):
    if not get_prisoner(prisoner_id):
        return False, "记录不存在"
    allowed = ("prisoner_code", "name", "gender", "unit", "risk_level", "remarks")
    sets, vals = [], []
    for k in allowed:
        if k in fields and fields[k] is not None:
            sets.append(f"{k} = ?")
            vals.append(fields[k])
    if not sets:
        return False, "无有效更新字段"
    vals.append(prisoner_id)
    conn = sqlite3.connect(get_db_path())
    try:
        conn.execute(f"UPDATE prisoner SET {', '.join(sets)} WHERE id = ?", vals)
        conn.commit()
        return True, None
    except sqlite3.IntegrityError:
        return False, "编号已存在"
    finally:
        conn.close()


def delete_prisoner(prisoner_id: int):
    conn = sqlite3.connect(get_db_path())
    cur = conn.execute("DELETE FROM prisoner WHERE id = ?", (prisoner_id,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        return False, "记录不存在"
    return True, None


# --- Change requests ---


def create_change_request(
    requester_id,
    requester_username,
    requester_role,
    resource_type,
    action,
    payload: dict,
    resource_label=None,
):
    import json

    conn = sqlite3.connect(get_db_path())
    conn.execute(
        """
        INSERT INTO change_request (
            requester_id, requester_username, requester_role,
            resource_type, action, resource_label, payload_json,
            status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)
        """,
        (
            requester_id,
            requester_username,
            requester_role,
            resource_type,
            action,
            resource_label,
            json.dumps(payload, ensure_ascii=False),
            datetime.now().isoformat(),
        ),
    )
    rid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.commit()
    conn.close()
    return int(rid)


def list_change_requests(
    limit=200,
    status=None,
    requester_id=None,
    for_admin=False,
):
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    sql = "SELECT * FROM change_request WHERE 1=1"
    params: list = []
    if status:
        sql += " AND status = ?"
        params.append(status)
    if requester_id is not None:
        sql += " AND requester_id = ?"
        params.append(requester_id)
    sql += " ORDER BY id DESC LIMIT ?"
    params.append(limit)
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    out = []
    for r in rows:
        d = dict(r)
        if for_admin and d["status"] == "pending":
            pass
        out.append(d)
    return out


def count_pending_change_requests() -> int:
    conn = sqlite3.connect(get_db_path())
    n = conn.execute(
        "SELECT COUNT(*) FROM change_request WHERE status = 'pending'"
    ).fetchone()[0]
    conn.close()
    return int(n)


def count_pending_for_requester(requester_id: int) -> int:
    conn = sqlite3.connect(get_db_path())
    n = conn.execute(
        "SELECT COUNT(*) FROM change_request WHERE status = 'pending' AND requester_id = ?",
        (requester_id,),
    ).fetchone()[0]
    conn.close()
    return int(n)


def get_pending_for_requester(requester_id: int):
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        """
        SELECT * FROM change_request
        WHERE status = 'pending' AND requester_id = ?
        ORDER BY id DESC LIMIT 1
        """,
        (requester_id,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_change_request(req_id: int):
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM change_request WHERE id = ?", (req_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def review_change_request(req_id, reviewer_id, reviewer_username, approve: bool, comment=None):
    req = get_change_request(req_id)
    if not req:
        return False, "申请不存在"
    if req["status"] != "pending":
        return False, "该申请已处理"
    status = "approved" if approve else "rejected"
    conn = sqlite3.connect(get_db_path())
    conn.execute(
        """
        UPDATE change_request SET
            status = ?, reviewer_id = ?, reviewer_username = ?,
            review_comment = ?, reviewed_at = ?
        WHERE id = ?
        """,
        (
            status,
            reviewer_id,
            reviewer_username,
            comment,
            datetime.now().isoformat(),
            req_id,
        ),
    )
    conn.commit()
    conn.close()
    if approve:
        ok, err = __import__(
            "backend.approval_service", fromlist=["apply_request"]
        ).apply_request(req)
        if not ok:
            conn = sqlite3.connect(get_db_path())
            conn.execute(
                "UPDATE change_request SET status = 'failed', review_comment = ? WHERE id = ?",
                (err or "执行失败", req_id),
            )
            conn.commit()
            conn.close()
            return False, err
    return True, None
