# -*- coding: utf-8 -*-
"""Apply approved change requests to database."""
from __future__ import annotations

import json

from backend import models_db as db


def apply_request(req: dict) -> tuple[bool, str | None]:
    resource = req.get("resource_type") or ""
    action = (req.get("action") or "").lower()
    try:
        payload = json.loads(req.get("payload_json") or "{}")
    except json.JSONDecodeError:
        return False, "payload 无效"

    if resource == "alert":
        return _apply_alert(action, payload)
    if resource == "user":
        return _apply_user(action, payload)
    if resource == "audit":
        return _apply_audit(action, payload)
    if resource == "prisoner":
        return _apply_prisoner(action, payload)
    return False, f"未知资源类型: {resource}"


def _apply_alert(action: str, p: dict) -> tuple[bool, str | None]:
    if action == "create":
        ok, err = db.create_alert_manual(
            video_path=p.get("video_path"),
            alert_time=p.get("alert_time"),
            frame_idx=p.get("frame_idx"),
            prob=p.get("prob"),
            snapshot_path=p.get("snapshot_path"),
            prisoner_id=p.get("prisoner_id"),
            user_id=p.get("user_id"),
        )
        return ok, err
    aid = p.get("id")
    if action == "update":
        patch = {}
        for key in (
            "video_path",
            "alert_time",
            "frame_idx",
            "prob",
            "snapshot_path",
            "prisoner_id",
        ):
            if key in p:
                patch[key] = p[key]
        if not patch:
            return False, "无有效更新字段"
        pid = patch.get("prisoner_id")
        if pid is not None and not db.get_prisoner(int(pid)):
            return False, f"服刑人员 ID {pid} 不存在，请先在数据统计中维护或选择已有 ID（1、2…）"
        return db.update_alert(aid, **patch)
    if action == "delete":
        return db.delete_alert(aid)
    return False, "不支持的操作"


def _apply_user(action: str, p: dict) -> tuple[bool, str | None]:
    if action == "create":
        return db.create_user(p.get("username"), p.get("password"), role=p.get("role", "guard"))
    uid = p.get("id")
    if action == "update":
        return db.update_user(uid, role=p.get("role"), password=p.get("password"))
    if action == "delete":
        return db.delete_user(uid)
    return False, "不支持的操作"


def _apply_audit(action: str, p: dict) -> tuple[bool, str | None]:
    if action == "create":
        db.add_audit_log(
            user_id=p.get("user_id"),
            username=p.get("username"),
            role=p.get("role"),
            action=p.get("action_name") or p.get("action"),
            detail=p.get("detail"),
        )
        return True, None
    aid = p.get("id")
    if action == "update":
        return db.update_audit_log(
            aid,
            action=p.get("action_name") or p.get("action"),
            detail=p.get("detail"),
        )
    if action == "delete":
        return db.delete_audit_log(aid)
    return False, "不支持的操作"


def _apply_prisoner(action: str, p: dict) -> tuple[bool, str | None]:
    if action == "create":
        return db.create_prisoner(
            prisoner_code=p.get("prisoner_code"),
            name=p.get("name"),
            gender=p.get("gender"),
            unit=p.get("unit"),
            risk_level=p.get("risk_level"),
            remarks=p.get("remarks"),
        )
    pid = p.get("id")
    if action == "update":
        return db.update_prisoner(
            pid,
            prisoner_code=p.get("prisoner_code"),
            name=p.get("name"),
            gender=p.get("gender"),
            unit=p.get("unit"),
            risk_level=p.get("risk_level"),
            remarks=p.get("remarks"),
        )
    if action == "delete":
        return db.delete_prisoner(pid)
    return False, "不支持的操作"
