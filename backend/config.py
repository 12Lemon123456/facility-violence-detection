# -*- coding: utf-8 -*-
"""Paths relative to smart_prison app root (parent of backend/)."""
import os

BUNDLE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SECRET_KEY = os.environ.get("SECRET_KEY", "smart-prison-demo-secret-change-in-production")

DATABASE_DIR = os.path.join(BUNDLE_ROOT, "database")
SQLITE_DB = os.path.join(DATABASE_DIR, "smart_prison_web.db")
UPLOAD_DIR = os.path.join(BUNDLE_ROOT, "uploads")
ALERT_SNAPSHOT_DIR = os.path.join(BUNDLE_ROOT, "uploads", "demo_alert")
MODEL_PATH = os.path.join(BUNDLE_ROOT, "models", "violence_cnnpool_best.pt")
RUNTIME_PORT_FILE = os.path.join(BUNDLE_ROOT, "config", "runtime_port.json")
LOG_DIR = os.path.join(BUNDLE_ROOT, "logs")

os.makedirs(DATABASE_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(ALERT_SNAPSHOT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

DEFAULT_THRESHOLD = 0.7
DEFAULT_CONSECUTIVE = 3
WINDOW = 32
STRIDE = 16
RESIZE = 224
