# -*- coding: utf-8 -*-
"""智慧监狱智能视频分析系统 — API 服务（smart_prison 应用根目录）。"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import secrets
import sys
from functools import wraps

from flask import Flask, g, jsonify, request, send_from_directory, session
from flask_cors import CORS
from werkzeug.utils import secure_filename

BUNDLE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BUNDLE_ROOT not in sys.path:
    sys.path.insert(0, BUNDLE_ROOT)

from backend import config as app_config
from backend.models_db import (
    add_alert_with_prisoner_id,
    add_audit_log,
    count_rows,
    count_pending_change_requests,
    count_pending_for_requester,
    get_pending_for_requester,
    create_alert_manual,
    create_change_request,
    create_prisoner,
    create_user,
    delete_alert,
    delete_audit_log,
    delete_prisoner,
    delete_user,
    get_alert,
    get_change_request,
    get_config,
    get_prisoner_id_by_video_key,
    get_user_by_username,
    init_db,
    list_alerts,
    list_audit_logs,
    list_change_requests,
    list_distinct_units,
    list_prisoners,
    list_users,
    list_video_prisoner_mappings,
    review_change_request,
    set_config,
    set_video_prisoner_mapping,
    update_alert,
    update_audit_log,
    update_prisoner,
    update_user,
)

LOG_FILE = os.path.join(app_config.LOG_DIR, "backend.log")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("smart_prison")

TOKENS: dict[str, dict] = {}

ALLOWED_EXT = {"mp4", "avi", "mov", "mkv"}


def _cors_origins():
    try:
        p = app_config.RUNTIME_PORT_FILE
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            fe = d.get("frontend_port") or d.get("frontend")
            if fe:
                return [
                    f"http://127.0.0.1:{fe}",
                    f"http://localhost:{fe}",
                ]
    except Exception as e:
        log.warning("cors origins fallback: %s", e)
    return ["http://127.0.0.1:5173", "http://localhost:5173"]


def create_app():
    init_db()
    app = Flask(__name__)
    app.secret_key = app_config.SECRET_KEY
    app.config["MAX_CONTENT_LENGTH"] = 200 * 1024 * 1024
    CORS(
        app,
        supports_credentials=True,
        origins=_cors_origins(),
        allow_headers=["Content-Type", "Authorization"],
        expose_headers=["Content-Type"],
    )

    @app.before_request
    def _auth_context():
        g.user_id = None
        g.username = None
        g.role = None
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            row = TOKENS.get(auth[7:].strip())
            if row:
                g.user_id = row["user_id"]
                g.username = row["username"]
                g.role = row["role"]
                return
        if session.get("user_id"):
            g.user_id = session.get("user_id")
            g.username = session.get("username")
            g.role = session.get("role")

    def require_login(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if g.user_id is None:
                return jsonify({"error": "未登录"}), 401
            return f(*args, **kwargs)

        return wrapped

    def require_admin(f):
        @wraps(f)
        @require_login
        def wrapped(*args, **kwargs):
            if g.role != "admin":
                return jsonify({"error": "仅管理员可操作"}), 403
            return f(*args, **kwargs)

        return wrapped

    RESOURCE_LABELS = {
        "alert": "报警记录",
        "user": "用户权限",
        "audit": "系统日志",
        "prisoner": "服刑人员统计",
    }

    def allowed_file(filename):
        return "." in filename and filename.rsplit(".", 1)[-1].lower() in ALLOWED_EXT

    @app.get("/api/health")
    def health():
        return jsonify({"ok": True, "service": "smart-prison-api"})

    @app.post("/api/auth/login")
    def api_auth_login():
        data = request.get_json() or {}
        username = (data.get("username") or "").strip()
        password = data.get("password") or ""
        captcha = (data.get("captcha") or data.get("code") or "").strip()
        if not username or not password:
            return jsonify({"ok": False, "msg": "用户名或密码为空"})
        row = get_user_by_username(username)
        if not row:
            return jsonify({"ok": False, "msg": "用户不存在"})
        _uid, _u, password_hash, role = row
        if hashlib.sha256(password.encode()).hexdigest() != password_hash:
            return jsonify({"ok": False, "msg": "密码错误"})
        if role == "admin" and captcha != "123456":
            return jsonify({"ok": False, "msg": "管理员登录验证码为 123456"})
        token = secrets.token_urlsafe(48)
        TOKENS[token] = {"user_id": row[0], "username": username, "role": role}
        session["user_id"] = row[0]
        session["username"] = username
        session["role"] = role
        add_audit_log(
            user_id=row[0],
            username=username,
            role=role,
            action="login",
            detail="api token login",
        )
        return jsonify({"ok": True, "token": token, "role": role, "username": username})

    @app.post("/api/auth/logout")
    @require_login
    def api_auth_logout():
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            TOKENS.pop(auth[7:].strip(), None)
        session.clear()
        return jsonify({"ok": True})

    @app.post("/api/auth/register")
    def api_auth_register():
        data = request.get_json() or {}
        username = (data.get("username") or "").strip()
        password = data.get("password") or ""
        confirm = data.get("confirm_password") or data.get("confirm") or ""
        if not username or not password:
            return jsonify({"ok": False, "msg": "用户名或密码为空"})
        if password != confirm:
            return jsonify({"ok": False, "msg": "两次密码不一致"})
        ok, err = create_user(username, password, role="guard")
        if not ok:
            return jsonify({"ok": False, "msg": err})
        return jsonify({"ok": True, "msg": "注册成功，请登录"})

    @app.get("/api/config")
    @require_login
    def api_get_config():
        cfg = get_config()
        return jsonify(
            {
                "threshold": float(cfg.get("threshold", 0.7)),
                "consecutive": int(cfg.get("consecutive", 3)),
            }
        )

    @app.post("/api/config")
    @require_login
    def api_set_config():
        if g.role != "admin":
            return jsonify({"error": "仅管理员可修改配置"}), 403
        data = request.get_json() or {}
        t = data.get("threshold")
        k = data.get("consecutive")
        if t is not None:
            set_config("threshold", float(t))
        if k is not None:
            set_config("consecutive", int(k))
        add_audit_log(
            user_id=g.user_id,
            username=g.username,
            role=g.role,
            action="config_update",
            detail=str({"threshold": t, "consecutive": k}),
        )
        return jsonify({"ok": True})

    @app.post("/api/analyze")
    @require_login
    def api_analyze():
        if "video" not in request.files:
            video_path = (request.form.get("video_path") or "").strip()
            if not video_path:
                return jsonify({"error": "请上传视频或提供 video_path"}), 400
            full_path = (
                os.path.normpath(os.path.join(BUNDLE_ROOT, video_path))
                if not os.path.isabs(video_path)
                else video_path
            )
            bundle_norm = os.path.normpath(BUNDLE_ROOT) + os.sep
            if not full_path.startswith(bundle_norm):
                return jsonify({"error": "路径非法"}), 400
            if not os.path.isfile(full_path):
                return jsonify({"error": "视频文件不存在"}), 400
        else:
            f = request.files["video"]
            if f.filename == "" or not allowed_file(f.filename):
                return jsonify({"error": "请选择有效的视频文件（mp4/avi/mov/mkv）"}), 400
            filename = secure_filename(f.filename)
            full_path = os.path.join(app_config.UPLOAD_DIR, filename)
            f.save(full_path)

        cfg = get_config()
        threshold = float(cfg.get("threshold", 0.7))
        consecutive = int(cfg.get("consecutive", 3))

        from backend.services.inference_service import run_analysis

        result = run_analysis(
            full_path,
            threshold=threshold,
            consecutive=consecutive,
            snapshot_dir=app_config.ALERT_SNAPSHOT_DIR,
            save_snapshots=True,
        )
        if result.get("error"):
            return jsonify(result), 500

        video_key = os.path.basename(full_path)
        prisoner_id = get_prisoner_id_by_video_key(video_key)

        try:
            for a in result.get("alerts") or []:
                add_alert_with_prisoner_id(
                    video_path=full_path,
                    alert_time=a["time"],
                    frame_idx=a.get("frame_idx"),
                    prob=a.get("prob"),
                    snapshot_path=a.get("snapshot_path"),
                    prisoner_id=prisoner_id,
                    user_id=g.user_id,
                )
            add_audit_log(
                user_id=g.user_id,
                username=g.username,
                role=g.role,
                action="video_analyze",
                detail=str(
                    {
                        "video_key": video_key,
                        "alert_count": len(result.get("alerts") or []),
                    }
                ),
            )
        except Exception as exc:
            app.logger.exception("analyze save failed user_id=%s", g.user_id)
            return (
                jsonify(
                    {
                        "error": f"分析已完成但写入数据库失败：{exc}。请重试或联系管理员。",
                        "stats": result.get("stats"),
                        "alerts": [],
                    }
                ),
                500,
            )

        return jsonify(result)

    @app.get("/api/alerts")
    @require_login
    def api_alerts():
        limit = request.args.get("limit", 100, type=int)
        items = list_alerts(limit=limit)
        return jsonify({"alerts": items})

    @app.get("/api/prisoners")
    @require_login
    def api_prisoners_get():
        items = list_prisoners(limit=500)
        return jsonify({"prisoners": items})

    @app.post("/api/prisoners")
    @require_login
    def api_prisoners_post():
        if g.role != "admin":
            return jsonify({"error": "仅管理员可新增服刑人员"}), 403
        data = request.get_json() or {}
        ok, err = create_prisoner(
            prisoner_code=data.get("prisoner_code"),
            name=data.get("name"),
            gender=data.get("gender"),
            unit=data.get("unit"),
            risk_level=data.get("risk_level"),
            remarks=data.get("remarks"),
        )
        if not ok:
            return jsonify({"error": err}), 400
        add_audit_log(
            user_id=g.user_id,
            username=g.username,
            role=g.role,
            action="prisoner_create",
            detail=str({"prisoner_code": data.get("prisoner_code"), "name": data.get("name")}),
        )
        return jsonify({"ok": True})

    @app.get("/api/video-mappings")
    @require_login
    def api_video_mappings_get():
        items = list_video_prisoner_mappings(limit=500)
        return jsonify({"mappings": items})

    @app.post("/api/video-mappings")
    @require_login
    def api_video_mappings_post():
        if g.role != "admin":
            return jsonify({"error": "仅管理员可维护视频对应关系"}), 403
        data = request.get_json() or {}
        ok, err = set_video_prisoner_mapping(
            video_key=data.get("video_key"),
            prisoner_id=data.get("prisoner_id"),
        )
        if not ok:
            return jsonify({"error": err}), 400
        add_audit_log(
            user_id=g.user_id,
            username=g.username,
            role=g.role,
            action="video_mapping_set",
            detail=str({"video_key": data.get("video_key"), "prisoner_id": data.get("prisoner_id")}),
        )
        return jsonify({"ok": True})

    @app.get("/api/audit")
    @require_login
    def api_audit_logs():
        limit = request.args.get("limit", 200, type=int)
        items = list_audit_logs(limit=limit)
        return jsonify({"audit": items})

    @app.get("/api/unit-options")
    @require_login
    def api_unit_options():
        units = list_distinct_units()
        return jsonify({"units": units})

    @app.get("/api/me")
    @require_login
    def api_me():
        return jsonify(
            {
                "user_id": g.user_id,
                "username": g.username,
                "role": g.role,
            }
        )

    @app.get("/api/users")
    @require_login
    def api_users():
        if g.role != "admin":
            return jsonify({"error": "仅管理员可访问用户管理"}), 403
        return jsonify({"users": list_users()})

    @app.get("/api/stats/summary")
    @require_login
    def api_stats_summary():
        return jsonify(
            {
                "alerts": count_rows("alert"),
                "prisoners": count_rows("prisoner"),
                "users": count_rows("user"),
                "audit": count_rows("audit_log"),
            }
        )

    @app.get("/api/model/status")
    @require_login
    def api_model_status():
        ok = os.path.isfile(app_config.MODEL_PATH)
        size = os.path.getsize(app_config.MODEL_PATH) if ok else 0
        return jsonify(
            {
                "loaded_path": app_config.MODEL_PATH,
                "exists": ok,
                "size_bytes": size,
            }
        )

    @app.get("/api/uploads/demo_alert/<path:filename>")
    @require_login
    def alert_snapshot(filename):
        folder = app_config.ALERT_SNAPSHOT_DIR
        return send_from_directory(folder, filename)

    # --- Change requests (guard apply, admin approve) ---

    @app.get("/api/change-requests/pending-count")
    @require_admin
    def api_pending_count():
        return jsonify({"count": count_pending_change_requests()})

    @app.get("/api/change-requests/submit-status")
    @require_login
    def api_change_request_submit_status():
        if g.role == "admin":
            return jsonify({"can_submit": True, "pending_count": 0, "pending_request": None})
        pending = get_pending_for_requester(g.user_id)
        n = count_pending_for_requester(g.user_id)
        can = n == 0
        msg = None
        if not can and pending:
            msg = (
                f"您有待审批申请（编号 #{pending['id']}：{pending.get('resource_label') or pending['resource_type']} / "
                f"{pending.get('action')}）。请等待管理员通过或驳回后，再提交新申请或进行其他写操作。"
            )
        return jsonify(
            {
                "can_submit": can,
                "pending_count": n,
                "pending_request": pending,
                "message": msg,
            }
        )

    @app.get("/api/change-requests")
    @require_login
    def api_list_change_requests():
        status = request.args.get("status")
        if g.role == "admin":
            items = list_change_requests(
                limit=request.args.get("limit", 200, type=int),
                status=status or None,
            )
        else:
            items = list_change_requests(
                limit=request.args.get("limit", 200, type=int),
                status=status or None,
                requester_id=g.user_id,
            )
        return jsonify({"requests": items})

    @app.post("/api/change-requests")
    @require_login
    def api_create_change_request():
        if g.role == "admin":
            return jsonify({"error": "管理员请直接修改，无需申请"}), 400
        data = request.get_json() or {}
        resource_type = (data.get("resource_type") or "").strip()
        action = (data.get("action") or "").strip().lower()
        payload = data.get("payload") or {}
        if resource_type not in RESOURCE_LABELS:
            return jsonify({"error": "无效资源类型"}), 400
        if resource_type == "user":
            return jsonify({"error": "狱警无权申请用户权限变更"}), 403
        if action not in ("create", "update", "delete"):
            return jsonify({"error": "无效操作"}), 400
        pending = get_pending_for_requester(g.user_id)
        if pending:
            return (
                jsonify(
                    {
                        "error": (
                            f"已有待审批申请（编号 #{pending['id']}），管理员通过或驳回前不可提交新申请。"
                        ),
                        "pending_request": pending,
                        "can_submit": False,
                    }
                ),
                409,
            )
        if resource_type == "alert" and "prisoner_id" in payload and payload.get("prisoner_id") is not None:
            from backend.models_db import get_prisoner

            try:
                pid = int(payload["prisoner_id"])
            except (TypeError, ValueError):
                return jsonify({"error": "服刑人员 ID 须为整数"}), 400
            if not get_prisoner(pid):
                return jsonify({"error": f"服刑人员 ID {pid} 不存在，请选择系统中已有的服刑人员"}), 400
            payload["prisoner_id"] = pid

        label = data.get("resource_label") or RESOURCE_LABELS.get(resource_type, resource_type)
        rid = create_change_request(
            g.user_id,
            g.username,
            g.role,
            resource_type,
            action,
            payload,
            resource_label=label,
        )
        add_audit_log(
            g.user_id,
            g.username,
            g.role,
            "change_request_submit",
            detail=str({"request_id": rid, "resource": resource_type, "action": action}),
        )
        return jsonify({"ok": True, "id": rid, "msg": "已提交，等待管理员审批"})

    @app.post("/api/change-requests/<int:req_id>/approve")
    @require_admin
    def api_approve_request(req_id):
        data = request.get_json() or {}
        ok, err = review_change_request(
            req_id,
            g.user_id,
            g.username,
            approve=True,
            comment=data.get("comment"),
        )
        if not ok:
            return jsonify({"error": err}), 400
        add_audit_log(
            g.user_id,
            g.username,
            g.role,
            "change_request_approve",
            detail=str({"request_id": req_id}),
        )
        return jsonify({"ok": True})

    @app.post("/api/change-requests/<int:req_id>/reject")
    @require_admin
    def api_reject_request(req_id):
        data = request.get_json() or {}
        ok, err = review_change_request(
            req_id,
            g.user_id,
            g.username,
            approve=False,
            comment=data.get("comment") or "已驳回",
        )
        if not ok:
            return jsonify({"error": err}), 400
        add_audit_log(
            g.user_id,
            g.username,
            g.role,
            "change_request_reject",
            detail=str({"request_id": req_id}),
        )
        return jsonify({"ok": True})

    # --- Admin direct CRUD: alerts ---

    @app.post("/api/alerts")
    @require_admin
    def api_alerts_create():
        data = request.get_json() or {}
        ok, err = create_alert_manual(
            video_path=data.get("video_path"),
            alert_time=data.get("alert_time"),
            frame_idx=data.get("frame_idx"),
            prob=data.get("prob"),
            snapshot_path=data.get("snapshot_path"),
            prisoner_id=data.get("prisoner_id"),
            user_id=data.get("user_id") or g.user_id,
        )
        if not ok:
            return jsonify({"error": err}), 400
        add_audit_log(g.user_id, g.username, g.role, "alert_create", detail=str(data))
        return jsonify({"ok": True})

    @app.put("/api/alerts/<int:alert_id>")
    @require_admin
    def api_alerts_update(alert_id):
        data = request.get_json() or {}
        ok, err = update_alert(alert_id, **data)
        if not ok:
            return jsonify({"error": err}), 400
        add_audit_log(g.user_id, g.username, g.role, "alert_update", detail=str({"id": alert_id, **data}))
        return jsonify({"ok": True})

    @app.delete("/api/alerts/<int:alert_id>")
    @require_admin
    def api_alerts_delete(alert_id):
        ok, err = delete_alert(alert_id)
        if not ok:
            return jsonify({"error": err}), 400
        add_audit_log(g.user_id, g.username, g.role, "alert_delete", detail=str({"id": alert_id}))
        return jsonify({"ok": True})

    # --- Admin direct CRUD: users ---

    @app.post("/api/users")
    @require_admin
    def api_users_create():
        data = request.get_json() or {}
        ok, err = create_user(
            data.get("username"),
            data.get("password"),
            role=data.get("role", "guard"),
        )
        if not ok:
            return jsonify({"error": err}), 400
        add_audit_log(g.user_id, g.username, g.role, "user_create", detail=str({"username": data.get("username")}))
        return jsonify({"ok": True})

    @app.put("/api/users/<int:user_id>")
    @require_admin
    def api_users_update(user_id):
        data = request.get_json() or {}
        ok, err = update_user(user_id, role=data.get("role"), password=data.get("password"))
        if not ok:
            return jsonify({"error": err}), 400
        add_audit_log(g.user_id, g.username, g.role, "user_update", detail=str({"id": user_id}))
        return jsonify({"ok": True})

    @app.delete("/api/users/<int:user_id>")
    @require_admin
    def api_users_delete(user_id):
        ok, err = delete_user(user_id)
        if not ok:
            return jsonify({"error": err}), 400
        add_audit_log(g.user_id, g.username, g.role, "user_delete", detail=str({"id": user_id}))
        return jsonify({"ok": True})

    # --- Admin direct CRUD: audit ---

    @app.post("/api/audit")
    @require_admin
    def api_audit_create():
        data = request.get_json() or {}
        action_name = data.get("action") or data.get("action_name")
        if not action_name:
            return jsonify({"error": "动作不能为空"}), 400
        add_audit_log(
            user_id=data.get("user_id") or g.user_id,
            username=data.get("username") or g.username,
            role=data.get("role") or g.role,
            action=action_name,
            detail=data.get("detail"),
        )
        return jsonify({"ok": True})

    @app.put("/api/audit/<int:log_id>")
    @require_admin
    def api_audit_update(log_id):
        data = request.get_json() or {}
        ok, err = update_audit_log(
            log_id,
            action=data.get("action") or data.get("action_name"),
            detail=data.get("detail"),
        )
        if not ok:
            return jsonify({"error": err}), 400
        return jsonify({"ok": True})

    @app.delete("/api/audit/<int:log_id>")
    @require_admin
    def api_audit_delete(log_id):
        ok, err = delete_audit_log(log_id)
        if not ok:
            return jsonify({"error": err}), 400
        return jsonify({"ok": True})

    # --- Admin direct CRUD: prisoners (数据统计) ---

    @app.put("/api/prisoners/<int:prisoner_id>")
    @require_admin
    def api_prisoners_update(prisoner_id):
        data = request.get_json() or {}
        ok, err = update_prisoner(prisoner_id, **data)
        if not ok:
            return jsonify({"error": err}), 400
        add_audit_log(g.user_id, g.username, g.role, "prisoner_update", detail=str({"id": prisoner_id}))
        return jsonify({"ok": True})

    @app.delete("/api/prisoners/<int:prisoner_id>")
    @require_admin
    def api_prisoners_delete(prisoner_id):
        ok, err = delete_prisoner(prisoner_id)
        if not ok:
            return jsonify({"error": err}), 400
        add_audit_log(g.user_id, g.username, g.role, "prisoner_delete", detail=str({"id": prisoner_id}))
        return jsonify({"ok": True})

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    log.info("Dev server http://127.0.0.1:%s", port)
    app.run(host="0.0.0.0", port=port, debug=False)
