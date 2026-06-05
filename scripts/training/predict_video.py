#!/usr/bin/env python
"""
单视频暴力预测：加载 Kaggle 训练的 best 模型，对指定视频做一次预测，输出暴力概率和类别。
用法: python scripts/predict_video.py --video path/to/video.mp4
"""
import sys
import os
import argparse
import torch

# 项目根目录
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.models.simple_cnn import SimpleVideoCNN
from src.datasets.frame_sampler import sample_frames

MODEL_PATH = os.path.join(project_root, "models", "violence_cnnpool_best.pt")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def predict(video_path: str) -> tuple:
    """对单个视频预测，返回 (暴力概率, 预测类别 0/1)"""
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(f"未找到模型: {MODEL_PATH}，请先从 Kaggle 下载 best.pt 到 models/")
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"未找到视频: {video_path}")

    # 加载模型
    checkpoint = torch.load(MODEL_PATH, map_location=DEVICE)
    model = SimpleVideoCNN().to(DEVICE)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    # 采样 32 帧并预处理
    frames = sample_frames(video_path, num_frames=32, resize=224)
    # (T,H,W,C) -> (1,T,C,H,W)
    x = torch.tensor(frames).permute(0, 3, 1, 2).float().unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        logits = model(x)
        probs = torch.softmax(logits, dim=1)
        prob_violence = probs[0, 1].item()
        pred = 1 if prob_violence >= 0.5 else 0

    return prob_violence, pred


def main():
    parser = argparse.ArgumentParser(description="单视频暴力预测")
    parser.add_argument("--video", "-v", type=str, required=True, help="视频文件路径")
    args = parser.parse_args()

    prob, pred = predict(args.video)
    label_str = "暴力 (Violence)" if pred == 1 else "非暴力 (NonViolence)"
    print(f"视频: {args.video}")
    print(f"暴力概率: {prob:.4f}")
    print(f"预测: {label_str}")


if __name__ == "__main__":
    main()
