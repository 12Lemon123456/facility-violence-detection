"""
测试评估脚本 (Exp-6.2)
在test集上输出:
- Accuracy, Precision, Recall, F1
- Confusion Matrix (保存图片)
"""
import sys
import os
import json
import torch
import torch.nn as nn
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from torch.utils.data import DataLoader
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report
)

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from src.datasets.violence_dataset import ViolenceDataset
from src.models.simple_cnn import SimpleVideoCNN

# ==================== 配置 ====================
MODEL_PATH = "models/violence_cnnpool_best.pt"
TEST_CSV = "data/manifests/split_test.csv"
OUTPUT_DIR = "outputs/exp03_train_baseline"
BATCH_SIZE = 4
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ==================== 加载模型 ====================
print("加载模型...")
checkpoint = torch.load(MODEL_PATH, map_location=DEVICE)
config = checkpoint.get("config", {})

model = SimpleVideoCNN().to(DEVICE)
model.load_state_dict(checkpoint["model_state_dict"])
model.eval()

print(f"模型已加载: {MODEL_PATH}")
print(f"训练时的最佳指标: Val F1={checkpoint.get('val_f1', 'N/A'):.4f}")

# ==================== 加载测试集 ====================
print("\n加载测试集...")
test_dataset = ViolenceDataset(TEST_CSV)
test_loader = DataLoader(
    test_dataset, 
    batch_size=BATCH_SIZE, 
    shuffle=False,
    num_workers=0
)
print(f"测试集: {len(test_dataset)} 个样本")

# ==================== 推理 ====================
print("\n开始推理...")
all_preds = []
all_labels = []
all_probs = []

with torch.no_grad():
    for x, y in test_loader:
        x = x.to(DEVICE)
        y = y.to(DEVICE)
        
        out = model(x)
        probs = torch.softmax(out, dim=1)
        preds = torch.argmax(out, dim=1)
        
        all_preds.extend(preds.cpu().numpy())
        all_labels.extend(y.cpu().numpy())
        all_probs.extend(probs[:, 1].cpu().numpy())  # 暴力类别的概率

# ==================== 计算指标 ====================
print("\n计算指标...")
accuracy = accuracy_score(all_labels, all_preds)
precision = precision_score(all_labels, all_preds, zero_division=0)
recall = recall_score(all_labels, all_preds, zero_division=0)
f1 = f1_score(all_labels, all_preds, zero_division=0)

metrics = {
    "accuracy": float(accuracy),
    "precision": float(precision),
    "recall": float(recall),
    "f1_score": float(f1),
    "num_samples": len(all_labels),
    "num_violence": int(sum(all_labels)),
    "num_nonviolence": int(len(all_labels) - sum(all_labels))
}

print("\n" + "=" * 60)
print("测试集指标:")
print(f"  Accuracy:  {accuracy:.4f}")
print(f"  Precision: {precision:.4f}")
print(f"  Recall:    {recall:.4f}")
print(f"  F1-Score:  {f1:.4f}")
print("=" * 60)

# ==================== 保存指标 ====================
metrics_path = f"{OUTPUT_DIR}/test_metrics.json"
with open(metrics_path, "w") as f:
    json.dump(metrics, f, indent=2)
print(f"\n✓ 指标已保存: {metrics_path}")

# ==================== 混淆矩阵 ====================
cm = confusion_matrix(all_labels, all_preds)
print("\n混淆矩阵:")
print(cm)

# 绘制混淆矩阵
plt.figure(figsize=(8, 6))
sns.heatmap(
    cm, 
    annot=True, 
    fmt="d", 
    cmap="Blues",
    xticklabels=["NonViolence", "Violence"],
    yticklabels=["NonViolence", "Violence"]
)
plt.title("Confusion Matrix (Test Set)")
plt.ylabel("True Label")
plt.xlabel("Predicted Label")
plt.tight_layout()

cm_path = f"{OUTPUT_DIR}/confusion_matrix.png"
plt.savefig(cm_path, dpi=150, bbox_inches="tight")
print(f"✓ 混淆矩阵已保存: {cm_path}")

# ==================== 分类报告 ====================
print("\n分类报告:")
print(classification_report(all_labels, all_preds, target_names=["NonViolence", "Violence"]))

print("\n测试评估完成!")
