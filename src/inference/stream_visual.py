"""
流式可视化：视频画面上叠加 4 行信息（Status / Violence Prob / Consecutive / Time），
NORMAL=绿字，WARNING=黄字，ALERT=红字+红框（可闪烁）。阈值 T=0.7，连续 K=3 触发 ALERT。
"""
import sys
import os
import cv2
import time
import torch
import numpy as np
from datetime import datetime
from pathlib import Path

# 项目根目录
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

# ====== 配置（写死） ======
T = 0.7          # 阈值
K = 3            # 连续次数
WINDOW = 32      # 窗口帧数
STRIDE = 16      # 滑动步长（越大越快）
RESIZE = 224     # 模型输入尺寸
MODEL_PATH = os.path.join(project_root, "models", "violence_cnnpool_best.pt")
OUT_DIR = os.path.join(project_root, "outputs", "demo_alert")
os.makedirs(OUT_DIR, exist_ok=True)

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# ====== 模型与推理（接入 SimpleVideoCNN） ======
_model = None

def _load_model():
    global _model
    if _model is not None:
        return _model
    if not os.path.exists(MODEL_PATH):
        print(f"[stream_visual] No model at {MODEL_PATH}, using demo mode (fixed prob=0.1)")
        return None
    from src.models.simple_cnn import SimpleVideoCNN
    checkpoint = torch.load(MODEL_PATH, map_location=DEVICE)
    _model = SimpleVideoCNN().to(DEVICE)
    _model.load_state_dict(checkpoint["model_state_dict"])
    _model.eval()
    return _model

def predict_prob(frames_32):
    """
    frames_32: list of np.ndarray (BGR), length=32
    return: float, violence probability in [0, 1]
    """
    model = _load_model()
    if model is None:
        return 0.1  # demo 占位

    # 32 帧 BGR -> RGB, resize 224, 归一化 [0,1]
    arr = []
    for f in frames_32:
        fr = cv2.resize(f, (RESIZE, RESIZE))
        fr = cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)
        arr.append(fr)
    arr = np.stack(arr, axis=0).astype(np.float32) / 255.0   # (32, H, W, 3)
    x = torch.from_numpy(arr).permute(0, 3, 1, 2).unsqueeze(0).to(DEVICE)  # (1, 32, 3, 224, 224)

    with torch.no_grad():
        logits = model(x)   # (1, 2)
        probs = torch.softmax(logits, dim=1)
        p = probs[0, 1].item()  # 暴力类概率
    return float(p)

def put_overlay(frame, status, prob, consec, k, tstamp, alert=False, frame_idx=None):
    """
    在画面上叠加 4 行：
    1. Status: NORMAL / WARNING / ALERT
    2. Violence Prob: 0.xx
    3. Consecutive: c/K
    4. Time: hh:mm:ss（或帧号）
    NORMAL=绿字，WARNING=黄字，ALERT=红字+红框（可闪烁）
    """
    h, w = frame.shape[:2]
    y0 = 30
    dy = 28

    text1 = f"Status: {status}"
    text2 = f"Violence Prob: {prob:.2f}"
    text3 = f"Consecutive: {consec}/{k}"
    text4 = f"Time: {tstamp}" if frame_idx is None else f"Time: {tstamp}  Frame: {frame_idx}"

    # 颜色：NORMAL=绿，WARNING=黄，ALERT=红
    if status == "ALERT":
        color = (0, 0, 255)   # BGR red
    elif status == "WARNING":
        color = (0, 255, 255) # BGR yellow
    else:
        color = (0, 255, 0)   # BGR green

    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.8
    thick = 2
    cv2.putText(frame, text1, (20, y0), font, scale, color, thick)
    cv2.putText(frame, text2, (20, y0 + dy), font, scale, color, thick)
    cv2.putText(frame, text3, (20, y0 + 2 * dy), font, scale, color, thick)
    cv2.putText(frame, text4, (20, y0 + 3 * dy), font, scale, color, thick)

    # ALERT 时红框（约 0.5s 闪烁一次）
    if alert:
        thickness = 6
        if int(time.time() * 2) % 2 == 0:
            cv2.rectangle(frame, (5, 5), (w - 5, h - 5), (0, 0, 255), thickness)
    return frame

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Stream visual: 4-line overlay, T=0.7, K=3")
    parser.add_argument("--video", type=str, default=None, help="Video path")
    parser.add_argument("--camera", type=int, default=None, help="Camera ID")
    parser.add_argument("--output", "-o", type=str, default=None, help="Save annotated video to this path (e.g. outputs/demo_alert/annotated.mp4)")
    args = parser.parse_args()

    if args.video:
        video_path = os.path.join(project_root, args.video) if not os.path.isabs(args.video) else args.video
        cap = cv2.VideoCapture(video_path)
    elif args.camera is not None:
        cap = cv2.VideoCapture(args.camera)
        video_path = f"CAM{args.camera}"
    else:
        # 默认测试视频
        default = "data/Real Life Violence Dataset/Violence/V_444.mp4"
        video_path = os.path.join(project_root, default)
        if not os.path.exists(video_path):
            print("Usage: python stream_visual.py --video <path> or --camera <id>")
            return
        cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    out_writer = None
    if args.output:
        out_path = os.path.join(project_root, args.output) if not os.path.isabs(args.output) else args.output
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        out_writer = cv2.VideoWriter(out_path, fourcc, fps, (w, h))
        print("Saving annotated video to:", out_path)

    buffer = []
    consec = 0
    last_prob = 0.0
    last_infer_frame_idx = -999999
    frame_idx = 0
    alerted = False

    log_path = os.path.join(OUT_DIR, "events.log")
    f_log = open(log_path, "a", encoding="utf-8")

    win_name = "Violence Detection Demo"
    cv2.namedWindow(win_name, cv2.WINDOW_NORMAL)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        buffer.append(frame.copy())
        if len(buffer) > WINDOW:
            buffer.pop(0)

        # 仅当 buffer 满且到达 stride 时推理一次
        if len(buffer) == WINDOW and (frame_idx - last_infer_frame_idx) >= STRIDE:
            last_infer_frame_idx = frame_idx
            last_prob = float(predict_prob(buffer))

            if last_prob >= T:
                consec += 1
            else:
                consec = 0

            if consec >= K and not alerted:
                alerted = True
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                snap_path = os.path.join(OUT_DIR, f"ALERT_{ts}.jpg")
                cv2.imwrite(snap_path, frame)
                f_log.write(f"{ts}\tALERT\tprob={last_prob:.3f}\tT={T}\tK={K}\tsnap={snap_path}\n")
                f_log.flush()
                print(f"ALERT @ frame {frame_idx} prob={last_prob:.3f} -> {snap_path}")

        # 状态分级
        if consec >= K:
            status = "ALERT"
            alert_flag = True
        elif last_prob >= T:
            status = "WARNING"
            alert_flag = False
        else:
            status = "NORMAL"
            alert_flag = False

        tstamp = datetime.now().strftime("%H:%M:%S")
        vis = frame.copy()
        vis = put_overlay(vis, status, last_prob, consec, K, tstamp, alert=alert_flag, frame_idx=frame_idx)

        if out_writer is not None:
            out_writer.write(vis)

        cv2.imshow(win_name, vis)
        key = cv2.waitKey(1) & 0xFF
        if key == 27:  # ESC
            break
        if key == ord("q"):
            break

        frame_idx += 1

    f_log.close()
    cap.release()
    if out_writer is not None:
        out_writer.release()
        print("Annotated video saved to:", out_path)
    cv2.destroyAllWindows()
    print("Done. Logs saved to:", log_path)

if __name__ == "__main__":
    main()
