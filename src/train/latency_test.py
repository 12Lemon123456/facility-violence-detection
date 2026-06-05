"""
实时滑窗推理延迟测试 (Exp-6.3)
测试mean/P95延迟和吞吐量
"""
import sys
import os
import json
import time
import torch
import torch.nn as nn
import numpy as np
import pandas as pd
import cv2
from pathlib import Path

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from src.datasets.frame_sampler import sample_frames
from src.models.simple_cnn import SimpleVideoCNN

# ==================== 配置 ====================
MODEL_PATH = "models/violence_cnnpool_best.pt"
OUTPUT_DIR = "outputs/exp05_latency"
WINDOW_SIZE = 32
STRIDE = 16
NUM_VIDEOS = 30  # 15暴力 + 15非暴力
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ==================== 加载模型 ====================
print("加载模型...")
checkpoint = torch.load(MODEL_PATH, map_location=DEVICE)
model = SimpleVideoCNN().to(DEVICE)
model.load_state_dict(checkpoint["model_state_dict"])
model.eval()

# ==================== 选择测试视频 ====================
print("选择测试视频...")
violence_dir = Path("data/Real Life Violence Dataset/Violence")
nonviolence_dir = Path("data/Real Life Violence Dataset/NonViolence")

violence_videos = sorted(list(violence_dir.glob("*.mp4")))[:15]
nonviolence_videos = sorted(list(nonviolence_dir.glob("*.mp4")))[:15]
test_videos = [(str(v), 1) for v in violence_videos] + [(str(v), 0) for v in nonviolence_videos]

print(f"选择了 {len(test_videos)} 个视频 ({len(violence_videos)} 暴力 + {len(nonviolence_videos)} 非暴力)")

# ==================== 延迟测试 ====================
print("\n开始延迟测试...")
latency_records = []

for video_path, label in test_videos:
    print(f"处理: {Path(video_path).name}")
    
    # 读取视频
    cap = cv2.VideoCapture(video_path)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    
    # 生成滑窗
    windows = []
    for start in range(0, total_frames - WINDOW_SIZE + 1, STRIDE):
        windows.append((start, start + WINDOW_SIZE))
    
    # 对每个窗口测试延迟
    for win_start, win_end in windows:
        # 解码时间
        t0 = time.time()
        frames = sample_frames(video_path, num_frames=WINDOW_SIZE, resize=224)
        decode_time = time.time() - t0
        
        # 预处理时间
        t0 = time.time()
        frames_tensor = torch.tensor(frames).permute(0, 3, 1, 2).float()
        frames_tensor = frames_tensor.unsqueeze(0).to(DEVICE)
        preprocess_time = time.time() - t0
        
        # 推理时间
        t0 = time.time()
        with torch.no_grad():
            out = model(frames_tensor)
            probs = torch.softmax(out, dim=1)
        infer_time = time.time() - t0
        
        total_time = decode_time + preprocess_time + infer_time
        
        latency_records.append({
            "video": Path(video_path).name,
            "label": label,
            "window_start": win_start,
            "window_end": win_end,
            "decode_time": decode_time * 1000,  # ms
            "preprocess_time": preprocess_time * 1000,
            "infer_time": infer_time * 1000,
            "total_time": total_time * 1000
        })

# ==================== 保存原始数据 ====================
latency_df = pd.DataFrame(latency_records)
raw_path = f"{OUTPUT_DIR}/latency_raw.csv"
latency_df.to_csv(raw_path, index=False)
print(f"\n✓ 原始延迟数据已保存: {raw_path}")

# ==================== 计算统计信息 ====================
summary = {
    "num_videos": len(test_videos),
    "num_windows": len(latency_records),
    "window_size": WINDOW_SIZE,
    "stride": STRIDE,
    "device": DEVICE,
    "decode_time": {
        "mean_ms": float(latency_df["decode_time"].mean()),
        "p95_ms": float(latency_df["decode_time"].quantile(0.95)),
        "p99_ms": float(latency_df["decode_time"].quantile(0.99))
    },
    "preprocess_time": {
        "mean_ms": float(latency_df["preprocess_time"].mean()),
        "p95_ms": float(latency_df["preprocess_time"].quantile(0.95)),
        "p99_ms": float(latency_df["preprocess_time"].quantile(0.99))
    },
    "infer_time": {
        "mean_ms": float(latency_df["infer_time"].mean()),
        "p95_ms": float(latency_df["infer_time"].quantile(0.95)),
        "p99_ms": float(latency_df["infer_time"].quantile(0.99))
    },
    "total_time": {
        "mean_ms": float(latency_df["total_time"].mean()),
        "p95_ms": float(latency_df["total_time"].quantile(0.95)),
        "p99_ms": float(latency_df["total_time"].quantile(0.99))
    },
    "windows_per_sec": {
        "mean": float(1000 / latency_df["total_time"].mean()),
        "p95": float(1000 / latency_df["total_time"].quantile(0.95))
    }
}

# ==================== 打印结果 ====================
print("\n" + "=" * 60)
print("延迟测试结果:")
print(f"  总窗口数: {len(latency_records)}")
print(f"\n  解码时间:")
print(f"    Mean: {summary['decode_time']['mean_ms']:.2f} ms")
print(f"    P95:  {summary['decode_time']['p95_ms']:.2f} ms")
print(f"\n  预处理时间:")
print(f"    Mean: {summary['preprocess_time']['mean_ms']:.2f} ms")
print(f"    P95:  {summary['preprocess_time']['p95_ms']:.2f} ms")
print(f"\n  推理时间:")
print(f"    Mean: {summary['infer_time']['mean_ms']:.2f} ms")
print(f"    P95:  {summary['infer_time']['p95_ms']:.2f} ms")
print(f"\n  总时间:")
print(f"    Mean: {summary['total_time']['mean_ms']:.2f} ms")
print(f"    P95:  {summary['total_time']['p95_ms']:.2f} ms")
print(f"\n  吞吐量:")
print(f"    Mean: {summary['windows_per_sec']['mean']:.2f} windows/sec")
print(f"    P95:  {summary['windows_per_sec']['p95']:.2f} windows/sec")
print("=" * 60)

# ==================== 保存汇总 ====================
summary_path = f"{OUTPUT_DIR}/latency_summary.json"
with open(summary_path, "w") as f:
    json.dump(summary, f, indent=2)
print(f"\n✓ 延迟汇总已保存: {summary_path}")

print("\n延迟测试完成!")
