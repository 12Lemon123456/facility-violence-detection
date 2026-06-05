"""
误判案例分析 (Exp-6.5)
提取FP/FN top-5案例，导出关键帧截图，归类原因
"""
import sys
import os
import json
import torch
import torch.nn as nn
import numpy as np
import pandas as pd
import cv2
from pathlib import Path

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from src.datasets.violence_dataset import ViolenceDataset
from src.models.simple_cnn import SimpleVideoCNN

# ==================== 配置 ====================
MODEL_PATH = "models/violence_cnnpool_best.pt"
TEST_CSV = "data/manifests/split_test.csv"
OUTPUT_DIR = "outputs/exp06_error_cases"
BATCH_SIZE = 1  # 逐个处理以便追踪
TOP_N = 5
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

os.makedirs(f"{OUTPUT_DIR}/FP", exist_ok=True)
os.makedirs(f"{OUTPUT_DIR}/FN", exist_ok=True)

# ==================== 加载模型 ====================
print("加载模型...")
checkpoint = torch.load(MODEL_PATH, map_location=DEVICE)
model = SimpleVideoCNN().to(DEVICE)
model.load_state_dict(checkpoint["model_state_dict"])
model.eval()

# ==================== 加载测试集 ====================
print("加载测试集...")
test_dataset = ViolenceDataset(TEST_CSV)
test_loader = torch.utils.data.DataLoader(
    test_dataset, 
    batch_size=BATCH_SIZE, 
    shuffle=False,
    num_workers=0
)

# ==================== 收集所有预测结果 ====================
print("收集预测结果...")
results = []

with torch.no_grad():
    for idx, (x, y) in enumerate(test_loader):
        x = x.to(DEVICE)
        out = model(x)
        probs = torch.softmax(out, dim=1)
        pred = torch.argmax(out, dim=1).item()
        prob_violence = probs[0, 1].item()
        
        # 获取视频路径
        test_df = pd.read_csv(TEST_CSV)
        video_path = test_df.iloc[idx]["path"]
        
        results.append({
            "idx": idx,
            "video_path": video_path,
            "true_label": y.item(),
            "pred_label": pred,
            "prob_violence": prob_violence,
            "is_fp": (y.item() == 0 and pred == 1),  # 非暴力被判为暴力
            "is_fn": (y.item() == 1 and pred == 0)   # 暴力被判为非暴力
        })

results_df = pd.DataFrame(results)

# ==================== 提取FP和FN ====================
fp_cases = results_df[results_df["is_fp"]].nlargest(TOP_N, "prob_violence")
fn_cases = results_df[results_df["is_fn"]].nsmallest(TOP_N, "prob_violence")

print(f"\n找到 {len(fp_cases)} 个FP案例 (top {TOP_N})")
print(f"找到 {len(fn_cases)} 个FN案例 (top {TOP_N})")

# ==================== 提取关键帧并保存 ====================
def extract_key_frame(video_path, output_path):
    """提取视频中间帧作为关键帧"""
    cap = cv2.VideoCapture(video_path)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    mid_frame = total_frames // 2
    
    cap.set(cv2.CAP_PROP_POS_FRAMES, mid_frame)
    ret, frame = cap.read()
    cap.release()
    
    if ret:
        cv2.imwrite(output_path, frame)
        return True
    return False

case_records = []

# FP案例
print("\n处理FP案例...")
for idx, row in fp_cases.iterrows():
    video_path = row["video_path"]
    video_name = Path(video_path).stem
    output_path = f"{OUTPUT_DIR}/FP/{video_name}_fp.jpg"
    
    if extract_key_frame(video_path, output_path):
        case_records.append({
            "case_type": "FP",
            "video": video_name,
            "video_path": video_path,
            "true_label": "NonViolence",
            "pred_label": "Violence",
            "prob_violence": row["prob_violence"],
            "screenshot": output_path,
            "reason": ""  # 手动填写
        })
        print(f"  ✓ {video_name}")

# FN案例
print("\n处理FN案例...")
for idx, row in fn_cases.iterrows():
    video_path = row["video_path"]
    video_name = Path(video_path).stem
    output_path = f"{OUTPUT_DIR}/FN/{video_name}_fn.jpg"
    
    if extract_key_frame(video_path, output_path):
        case_records.append({
            "case_type": "FN",
            "video": video_name,
            "video_path": video_path,
            "true_label": "Violence",
            "pred_label": "NonViolence",
            "prob_violence": row["prob_violence"],
            "screenshot": output_path,
            "reason": ""  # 手动填写
        })
        print(f"  ✓ {video_name}")

# ==================== 保存案例表 ====================
case_df = pd.DataFrame(case_records)
case_path = f"{OUTPUT_DIR}/case_table.csv"
case_df.to_csv(case_path, index=False)
print(f"\n✓ 案例表已保存: {case_path}")

# ==================== 保存JSON ====================
case_json_path = f"{OUTPUT_DIR}/case_table.json"
with open(case_json_path, "w") as f:
    json.dump(case_records, f, indent=2)
print(f"✓ 案例JSON已保存: {case_json_path}")

print("\n" + "=" * 60)
print("误判案例分析完成!")
print(f"  FP案例: {len(fp_cases)} 个 (截图保存在 {OUTPUT_DIR}/FP/)")
print(f"  FN案例: {len(fn_cases)} 个 (截图保存在 {OUTPUT_DIR}/FN/)")
print(f"\n请手动查看截图并填写 case_table.csv 中的 'reason' 列")
print("常见原因: 体育动作/遮挡/低光/镜头抖动/人太小/快速移动等")
print("=" * 60)
