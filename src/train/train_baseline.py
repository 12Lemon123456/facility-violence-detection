"""
正式训练脚本 (Baseline V1)
- 训练/验证两个dataloader
- 每个epoch记录: train loss, val loss, val acc, val f1
- 保存best checkpoint (按val F1)
- 输出config.json和训练日志
- 支持 CPU / CUDA / Kaggle TPU v5e-8 (PyTorch XLA，单设备)
"""
import sys
import os
import json
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

# 可选：Kaggle TPU v5e-8 (PyTorch XLA)
import warnings
warnings.filterwarnings("ignore", message=".*tensorflow.*conflict.*torch-xla.*")
try:
    import torch_xla
    import torch_xla.core.xla_model as xm
    _XLA_AVAILABLE = True
except ImportError:
    _XLA_AVAILABLE = False
    torch_xla = None
    xm = None


def _xla_device():
    """获取 XLA 设备，优先新 API（适配 TPU v5e-8）。"""
    if hasattr(torch_xla, "device") and callable(getattr(torch_xla, "device")):
        return torch_xla.device()
    return xm.xla_device()


def _xla_sync():
    """XLA 步同步，优先新 API。"""
    if hasattr(torch_xla, "sync") and callable(getattr(torch_xla, "sync")):
        torch_xla.sync()
    else:
        xm.mark_step()


def _get_device():
    """优先 CUDA，其次 TPU v5e-8 (XLA)，最后 CPU。"""
    if torch.cuda.is_available():
        return torch.device("cuda")
    if _XLA_AVAILABLE:
        try:
            dev = _xla_device()
            if dev is not None:
                return dev
        except Exception:
            pass
    return torch.device("cpu")


def _is_xla(device):
    return _XLA_AVAILABLE and hasattr(device, "type") and getattr(device, "type", "") == "xla"


def _device_name(device):
    """用于打印的设备名。"""
    if _is_xla(device):
        return "tpu (xla)"
    if hasattr(device, "type"):
        return str(device.type)
    return str(device)


def _state_dict_to_cpu(obj):
    """将 state_dict（可能含嵌套 tensor）中所有 tensor 转到 CPU。"""
    if isinstance(obj, torch.Tensor):
        return obj.cpu().clone()
    if isinstance(obj, dict):
        return {k: _state_dict_to_cpu(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return type(obj)(_state_dict_to_cpu(v) for v in obj)
    return obj

# 尝试导入tqdm，如果没有则使用简单的print
try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False
    def tqdm(iterable, desc="", **kwargs):
        return iterable

# 尝试导入sklearn，如果没有则手动实现指标
try:
    from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False
    # 手动实现基本指标
    def accuracy_score(y_true, y_pred):
        return sum(y_true == y_pred) / len(y_true)
    def precision_score(y_true, y_pred, zero_division=0):
        tp = sum((y_true == 1) & (y_pred == 1))
        fp = sum((y_true == 0) & (y_pred == 1))
        if tp + fp == 0:
            return zero_division
        return tp / (tp + fp)
    def recall_score(y_true, y_pred, zero_division=0):
        tp = sum((y_true == 1) & (y_pred == 1))
        fn = sum((y_true == 1) & (y_pred == 0))
        if tp + fn == 0:
            return zero_division
        return tp / (tp + fn)
    def f1_score(y_true, y_pred, zero_division=0):
        p = precision_score(y_true, y_pred, zero_division)
        r = recall_score(y_true, y_pred, zero_division)
        if p + r == 0:
            return zero_division
        return 2 * p * r / (p + r)

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)

from src.datasets.violence_dataset import ViolenceDataset
from src.models.simple_cnn import SimpleVideoCNN

# ==================== 配置 ====================
DEVICE = _get_device()
CONFIG = {
    "model_name": "violence_cnnpool",
    "num_frames": 32,
    "resize": 224,
    "batch_size": 4,
    "learning_rate": 1e-4,
    "num_epochs": 15,
    "patience": 5,  # 早停patience
    "seed": 42,
    "split_ratio": "70/15/15",
    "device": DEVICE,
}

# 设置随机种子
torch.manual_seed(CONFIG["seed"])
if torch.cuda.is_available():
    torch.cuda.manual_seed_all(CONFIG["seed"])

# ==================== 创建输出目录 ====================
output_dir = f"outputs/exp03_train_baseline"
models_dir = "models"
os.makedirs(output_dir, exist_ok=True)
os.makedirs(models_dir, exist_ok=True)

# ==================== 数据加载 ====================
print("加载数据集...")
train_dataset = ViolenceDataset("data/manifests/split_train.csv")
val_dataset = ViolenceDataset("data/manifests/split_val.csv")

train_loader = DataLoader(
    train_dataset, 
    batch_size=CONFIG["batch_size"], 
    shuffle=True,
    num_workers=0  # 设为0避免多进程问题
)
val_loader = DataLoader(
    val_dataset, 
    batch_size=CONFIG["batch_size"], 
    shuffle=False,
    num_workers=0
)

print(f"训练集: {len(train_dataset)} 个样本")
print(f"验证集: {len(val_dataset)} 个样本")

# ==================== 模型 ====================
model = SimpleVideoCNN().to(CONFIG["device"])
optimizer = torch.optim.Adam(model.parameters(), lr=CONFIG["learning_rate"])
loss_fn = nn.CrossEntropyLoss()

# ==================== 训练循环 ====================
best_val_f1 = 0.0
patience_counter = 0
train_logs = []

print(f"\n开始训练 (设备: {_device_name(CONFIG['device'])})...")
print("=" * 60)

for epoch in range(CONFIG["num_epochs"]):
    # ========== 训练阶段 ==========
    model.train()
    train_loss = 0.0
    train_count = 0
    
    train_iter = tqdm(train_loader, desc=f"Epoch {epoch+1}/{CONFIG['num_epochs']} [Train]")
    for batch_idx, (x, y) in enumerate(train_iter):
        x = x.to(CONFIG["device"])
        y = y.to(CONFIG["device"])
        
        optimizer.zero_grad()
        out = model(x)
        loss = loss_fn(out, y)
        loss.backward()
        optimizer.step()
        if _is_xla(CONFIG["device"]):
            _xla_sync()

        train_loss += loss.item()
        train_count += 1
        if HAS_TQDM and batch_idx % 10 == 0:
            train_iter.set_postfix({"loss": f"{loss.item():.4f}"})
        elif not HAS_TQDM and batch_idx % 50 == 0:
            print(f"  Batch {batch_idx}/{len(train_loader)}, Loss: {loss.item():.4f}")
    
    avg_train_loss = train_loss / train_count
    
    # ========== 验证阶段 ==========
    model.eval()
    val_loss = 0.0
    val_preds = []
    val_labels = []
    
    with torch.no_grad():
        val_iter = tqdm(val_loader, desc=f"Epoch {epoch+1}/{CONFIG['num_epochs']} [Val]")
        for x, y in val_iter:
            x = x.to(CONFIG["device"])
            y = y.to(CONFIG["device"])

            out = model(x)
            loss = loss_fn(out, y)
            if _is_xla(CONFIG["device"]):
                _xla_sync()
            val_loss += loss.item()

            preds = torch.argmax(out, dim=1).cpu().numpy()
            val_preds.extend(preds)
            val_labels.extend(y.cpu().numpy())
    
    avg_val_loss = val_loss / len(val_loader)
    val_acc = accuracy_score(val_labels, val_preds)
    val_precision = precision_score(val_labels, val_preds, zero_division=0)
    val_recall = recall_score(val_labels, val_preds, zero_division=0)
    val_f1 = f1_score(val_labels, val_preds, zero_division=0)
    
    # ========== 记录日志 ==========
    log_entry = {
        "epoch": epoch + 1,
        "train_loss": avg_train_loss,
        "val_loss": avg_val_loss,
        "val_acc": val_acc,
        "val_precision": val_precision,
        "val_recall": val_recall,
        "val_f1": val_f1
    }
    train_logs.append(log_entry)

    # 每个 epoch 输出完整结果
    print(f"\n[Epoch {epoch+1}/{CONFIG['num_epochs']}] "
          f"Train Loss={avg_train_loss:.4f} | "
          f"Val Loss={avg_val_loss:.4f} | Val Acc={val_acc:.4f} | "
          f"Val P={val_precision:.4f} R={val_recall:.4f} F1={val_f1:.4f}")
    if val_f1 > best_val_f1:
        print(f"  → 当前最佳 Val F1，已保存模型")
    sys.stdout.flush()

    # ========== 保存best模型 ==========
    if val_f1 > best_val_f1:
        best_val_f1 = val_f1
        patience_counter = 0

        # 保存 best checkpoint（TPU 上需将 state_dict 转到 CPU 再保存）
        model_sd = model.state_dict()
        opt_sd = optimizer.state_dict()
        if _is_xla(CONFIG["device"]):
            model_sd = _state_dict_to_cpu(model_sd)
            opt_sd = _state_dict_to_cpu(opt_sd)
        config_ser = dict(CONFIG)
        config_ser["device"] = _device_name(CONFIG["device"])
        checkpoint = {
            "epoch": epoch + 1,
            "model_state_dict": model_sd,
            "optimizer_state_dict": opt_sd,
            "val_f1": val_f1,
            "val_acc": val_acc,
            "config": config_ser,
        }
        best_model_path = f"{models_dir}/{CONFIG['model_name']}_best.pt"
        torch.save(checkpoint, best_model_path)
        print(f"  ✓ 保存best模型 (Val F1={val_f1:.4f}): {best_model_path}")
    else:
        patience_counter += 1
    
    # ========== 早停检查 ==========
    if patience_counter >= CONFIG["patience"]:
        print(f"\n早停触发 (patience={CONFIG['patience']})")
        break

# ==================== 最终结果保存到 outputs ====================
# 训练日志
log_df = pd.DataFrame(train_logs)
log_path = f"{output_dir}/train_log.csv"
log_df.to_csv(log_path, index=False)
print(f"\n✓ 训练日志已保存: {log_path}")

# 配置（同时写 models 与 outputs）
config_for_json = {k: (_device_name(v) if k == "device" else v) for k, v in CONFIG.items()}
config_path = f"{models_dir}/config.json"
with open(config_path, "w") as f:
    json.dump(config_for_json, f, indent=2)
print(f"✓ 配置已保存: {config_path}")
with open(f"{output_dir}/config.json", "w") as f:
    json.dump(config_for_json, f, indent=2)

# 最终结果摘要（outputs 中）
best_epoch = max(train_logs, key=lambda x: x["val_f1"])["epoch"] if train_logs else 0
final_summary = {
    "best_val_f1": best_val_f1,
    "best_epoch": best_epoch,
    "best_model_path": f"{models_dir}/{CONFIG['model_name']}_best.pt",
    "total_epochs_run": len(train_logs),
    "config": config_for_json,
}
summary_path = f"{output_dir}/final_summary.json"
with open(summary_path, "w") as f:
    json.dump(final_summary, f, indent=2, ensure_ascii=False)
print(f"✓ 最终结果摘要已保存: {summary_path}")

print("\n" + "=" * 60)
print("训练完成! 最终结果均在 outputs 中:")
print(f"  {output_dir}/train_log.csv")
print(f"  {output_dir}/config.json")
print(f"  {output_dir}/final_summary.json")
print(f"Best Val F1: {best_val_f1:.4f}, Best模型: {final_summary['best_model_path']}")
