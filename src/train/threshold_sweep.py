"""
阈值扫描脚本 (Exp-6.2/6.4)
在val集上扫描阈值T，选择最佳阈值和连续判决K
"""
import sys
import os
import json
import torch
import torch.nn as nn
import numpy as np
import pandas as pd
from torch.utils.data import DataLoader
from sklearn.metrics import precision_score, recall_score, f1_score

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from src.datasets.violence_dataset import ViolenceDataset
from src.models.simple_cnn import SimpleVideoCNN

# ==================== 配置 ====================
MODEL_PATH = "models/violence_cnnpool_best.pt"
VAL_CSV = "data/manifests/split_val.csv"
OUTPUT_DIR = "outputs/exp04_threshold"
BATCH_SIZE = 4
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
THRESHOLDS = np.arange(0.3, 0.85, 0.05)  # 0.3到0.8，步长0.05

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ==================== 加载模型 ====================
print("加载模型...")
checkpoint = torch.load(MODEL_PATH, map_location=DEVICE)
model = SimpleVideoCNN().to(DEVICE)
model.load_state_dict(checkpoint["model_state_dict"])
model.eval()

# ==================== 加载验证集 ====================
print("加载验证集...")
val_dataset = ViolenceDataset(VAL_CSV)
val_loader = DataLoader(
    val_dataset, 
    batch_size=BATCH_SIZE, 
    shuffle=False,
    num_workers=0
)

# ==================== 获取所有预测概率 ====================
print("获取预测概率...")
all_probs = []
all_labels = []

with torch.no_grad():
    for x, y in val_loader:
        x = x.to(DEVICE)
        out = model(x)
        probs = torch.softmax(out, dim=1)
        all_probs.extend(probs[:, 1].cpu().numpy())  # 暴力类别的概率
        all_labels.extend(y.numpy())

all_probs = np.array(all_probs)
all_labels = np.array(all_labels)

# ==================== 阈值扫描 ====================
print("\n扫描阈值...")
results = []

for threshold in THRESHOLDS:
    # 单窗口判决
    preds = (all_probs >= threshold).astype(int)
    
    precision = precision_score(all_labels, preds, zero_division=0)
    recall = recall_score(all_labels, preds, zero_division=0)
    f1 = f1_score(all_labels, preds, zero_division=0)
    
    results.append({
        "threshold": float(threshold),
        "precision": float(precision),
        "recall": float(recall),
        "f1_score": float(f1)
    })
    
    print(f"T={threshold:.2f}: Precision={precision:.4f}, Recall={recall:.4f}, F1={f1:.4f}")

# ==================== 保存结果 ====================
results_df = pd.DataFrame(results)
results_path = f"{OUTPUT_DIR}/threshold_sweep.csv"
results_df.to_csv(results_path, index=False)
print(f"\n✓ 阈值扫描结果已保存: {results_path}")

# ==================== 选择最佳阈值 ====================
# 对于监狱场景，建议低误报（高precision），选择T=0.7
best_idx = results_df["f1_score"].idxmax()
best_threshold = results_df.loc[best_idx, "threshold"]
best_f1 = results_df.loc[best_idx, "f1_score"]

print("\n" + "=" * 60)
print("阈值扫描结果:")
print(f"  最佳F1阈值: T={best_threshold:.2f} (F1={best_f1:.4f})")
print(f"  推荐阈值 (低误报): T=0.70")
print("=" * 60)

# ==================== 更新config.json ====================
config_path = "models/config.json"
if os.path.exists(config_path):
    with open(config_path, "r") as f:
        config = json.load(f)
else:
    config = {}

config["threshold"] = 0.70  # 推荐阈值
config["consecutive"] = 3  # 连续K个窗口才报警

with open(config_path, "w") as f:
    json.dump(config, f, indent=2)
print(f"\n✓ 配置已更新: {config_path}")
print(f"  阈值: {config['threshold']}")
print(f"  连续判决: K={config['consecutive']}")

print("\n阈值扫描完成!")
