#!/usr/bin/env python3
"""
估算训练时间
"""
import sys
import os

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

import torch
import time
import pandas as pd
from src.datasets.violence_dataset import ViolenceDataset
from src.models.simple_cnn import SimpleVideoCNN
from torch.utils.data import DataLoader
import torch.nn as nn

# 配置
CONFIG = {
    "num_frames": 32,
    "resize": 224,
    "batch_size": 4,
    "num_epochs": 3,
    "device": "cuda" if torch.cuda.is_available() else "cpu"
}

print("=" * 60)
print("训练时间估算")
print("=" * 60)
print(f"设备: {CONFIG['device']}")
print(f"训练集大小: 1365 个样本")
print(f"验证集大小: 292 个样本")
print(f"Batch Size: {CONFIG['batch_size']}")
print(f"Epochs: {CONFIG['num_epochs']}")
print(f"每样本帧数: {CONFIG['num_frames']}")
print()

# 加载数据集
print("加载数据集...")
train_dataset = ViolenceDataset("data/manifests/split_train.csv")
val_dataset = ViolenceDataset("data/manifests/split_val.csv")

train_loader = DataLoader(train_dataset, batch_size=CONFIG["batch_size"], shuffle=False, num_workers=0)
val_loader = DataLoader(val_dataset, batch_size=CONFIG["batch_size"], shuffle=False, num_workers=0)

print(f"训练batch数: {len(train_loader)}")
print(f"验证batch数: {len(val_loader)}")
print()

# 创建模型
model = SimpleVideoCNN().to(CONFIG["device"])
optimizer = torch.optim.Adam(model.parameters(), lr=1e-4)
loss_fn = nn.CrossEntropyLoss()

# 测试几个batch的时间
print("测试单个batch的处理时间...")
print("-" * 60)

# 测试训练batch
model.train()
train_times = []
for i, (x, y) in enumerate(train_loader):
    if i >= 3:  # 只测试前3个batch
        break
    
    x = x.to(CONFIG["device"])
    y = y.to(CONFIG["device"])
    
    start_time = time.time()
    optimizer.zero_grad()
    out = model(x)
    loss = loss_fn(out, y)
    loss.backward()
    optimizer.step()
    elapsed = time.time() - start_time
    train_times.append(elapsed)
    print(f"训练batch {i+1}: {elapsed:.2f}秒")

avg_train_batch_time = sum(train_times) / len(train_times)
print(f"平均训练batch时间: {avg_train_batch_time:.2f}秒")
print()

# 测试验证batch
model.eval()
val_times = []
with torch.no_grad():
    for i, (x, y) in enumerate(val_loader):
        if i >= 3:  # 只测试前3个batch
            break
        
        x = x.to(CONFIG["device"])
        y = y.to(CONFIG["device"])
        
        start_time = time.time()
        out = model(x)
        loss = loss_fn(out, y)
        elapsed = time.time() - start_time
        val_times.append(elapsed)
        print(f"验证batch {i+1}: {elapsed:.2f}秒")

avg_val_batch_time = sum(val_times) / len(val_times)
print(f"平均验证batch时间: {avg_val_batch_time:.2f}秒")
print()

# 计算总时间
print("-" * 60)
print("时间估算:")
print("-" * 60)

train_batches_per_epoch = len(train_loader)
val_batches_per_epoch = len(val_loader)

# 每个epoch的时间（包括数据加载开销，假设增加20%）
train_time_per_epoch = avg_train_batch_time * train_batches_per_epoch * 1.2
val_time_per_epoch = avg_val_batch_time * val_batches_per_epoch * 1.2
total_time_per_epoch = train_time_per_epoch + val_time_per_epoch

print(f"每个epoch训练时间: {train_time_per_epoch/60:.2f}分钟 ({train_time_per_epoch:.0f}秒)")
print(f"每个epoch验证时间: {val_time_per_epoch/60:.2f}分钟 ({val_time_per_epoch:.0f}秒)")
print(f"每个epoch总时间: {total_time_per_epoch/60:.2f}分钟 ({total_time_per_epoch:.0f}秒)")
print()

# 总训练时间
total_training_time = total_time_per_epoch * CONFIG["num_epochs"]
hours = int(total_training_time // 3600)
minutes = int((total_training_time % 3600) // 60)
seconds = int(total_training_time % 60)

print("=" * 60)
print(f"总训练时间 ({CONFIG['num_epochs']} epochs):")
print(f"  {hours}小时 {minutes}分钟 {seconds}秒")
print(f"  ({total_training_time/60:.2f}分钟)")
print("=" * 60)

# 如果改为50 epochs
if CONFIG["num_epochs"] < 50:
    total_50_epochs = total_time_per_epoch * 50
    hours_50 = int(total_50_epochs // 3600)
    minutes_50 = int((total_50_epochs % 3600) // 60)
    print()
    print(f"如果训练50 epochs:")
    print(f"  {hours_50}小时 {minutes_50}分钟")
    print(f"  ({total_50_epochs/60:.2f}分钟)")
