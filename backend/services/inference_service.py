# -*- coding: utf-8 -*-
"""
Video analysis: violence model + alert state machine.
BUNDLE_ROOT is smart_prison app root (parent of backend/).
"""
import os
import sys
import cv2
import torch
from datetime import datetime

BUNDLE_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, BUNDLE_ROOT)


def _load_model(model_path, device="cpu"):
    if not os.path.exists(model_path):
        return None
    from src.models.simple_cnn import SimpleVideoCNN

    try:
        checkpoint = torch.load(model_path, map_location=device, weights_only=False)
    except TypeError:
        checkpoint = torch.load(model_path, map_location=device)
    model = SimpleVideoCNN().to(device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()
    return model


def predict_prob(model, frames_32, device, resize=224):
    import numpy as np

    arr = []
    for f in frames_32:
        fr = cv2.resize(f, (resize, resize))
        fr = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
        arr.append(fr)
    arr = np.stack(arr, axis=0).astype(np.float32) / 255.0
    x = torch.from_numpy(arr).permute(0, 3, 1, 2).unsqueeze(0).to(device)
    with torch.no_grad():
        logits = model(x)
        probs = torch.softmax(logits, dim=1)
        p = probs[0, 1].item()
    return float(p)


def run_analysis(
    video_path,
    threshold=0.7,
    consecutive=3,
    window=32,
    stride=16,
    model_path=None,
    snapshot_dir=None,
    save_snapshots=True,
):
    from backend.config import MODEL_PATH as DEFAULT_MODEL

    if model_path is None:
        model_path = DEFAULT_MODEL
    if snapshot_dir is None:
        from backend.config import ALERT_SNAPSHOT_DIR

        snapshot_dir = ALERT_SNAPSHOT_DIR
    os.makedirs(snapshot_dir, exist_ok=True)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = _load_model(model_path, device)
    if model is None:
        cap = cv2.VideoCapture(video_path)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
        cap.release()
        return {
            "alerts": [],
            "stats": {"total_frames": total, "alert_count": 0, "max_prob": 0.0, "model_loaded": False},
        }

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return {"alerts": [], "stats": {}, "error": "无法打开视频"}

    alerts = []
    buffer = []
    consec = 0
    last_prob = 0.0
    last_infer_idx = -99999
    frame_idx = 0
    max_prob = 0.0
    alerted = False

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        buffer.append(frame.copy())
        if len(buffer) > window:
            buffer.pop(0)

        if len(buffer) == window and (frame_idx - last_infer_idx) >= stride:
            last_infer_idx = frame_idx
            last_prob = predict_prob(model, buffer, device, resize=224)
            max_prob = max(max_prob, last_prob)

            if last_prob >= threshold:
                consec += 1
            else:
                consec = 0
                alerted = False

            if consec >= consecutive and not alerted:
                alerted = True
                ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                snap_path = None
                if save_snapshots:
                    fname = f"ALERT_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{frame_idx}.jpg"
                    snap_path = os.path.join(snapshot_dir, fname)
                    cv2.imwrite(snap_path, frame)
                    snap_path = os.path.relpath(snap_path, BUNDLE_ROOT)
                alerts.append(
                    {
                        "time": ts,
                        "frame_idx": frame_idx,
                        "prob": round(last_prob, 4),
                        "snapshot_path": snap_path,
                    }
                )
        else:
            if last_prob < threshold:
                consec = 0
                alerted = False

        frame_idx += 1

    total_frames = frame_idx
    cap.release()

    return {
        "alerts": alerts,
        "stats": {
            "total_frames": total_frames,
            "alert_count": len(alerts),
            "max_prob": round(max_prob, 4),
            "model_loaded": True,
        },
    }
