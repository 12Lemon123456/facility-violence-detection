#!/usr/bin/env python
"""检查训练状态"""
import os
import json
import pandas as pd

print("=" * 60)
print("训练状态检查")
print("=" * 60)

# 检查模型文件
model_path = "models/violence_cnnpool_best.pt"
if os.path.exists(model_path):
    print(f"✓ 最佳模型已保存: {model_path}")
    try:
        import torch
        checkpoint = torch.load(model_path, map_location='cpu')
        print(f"  训练轮数: {checkpoint.get('epoch', 'N/A')}")
        print(f"  Val F1: {checkpoint.get('val_f1', 'N/A'):.4f}")
        print(f"  Val Acc: {checkpoint.get('val_acc', 'N/A'):.4f}")
    except Exception as e:
        print(f"  无法读取模型: {e}")
else:
    print(f"✗ 最佳模型尚未生成")

# 检查训练日志
log_path = "outputs/exp03_train_baseline/train_log.csv"
if os.path.exists(log_path):
    print(f"\n✓ 训练日志存在: {log_path}")
    try:
        df = pd.read_csv(log_path)
        print(f"  已完成 {len(df)} 个epoch")
        if len(df) > 0:
            last = df.iloc[-1]
            print(f"\n  最新epoch ({last['epoch']}):")
            print(f"    Train Loss: {last['train_loss']:.4f}")
            print(f"    Val Loss: {last['val_loss']:.4f}")
            print(f"    Val Acc: {last['val_acc']:.4f}")
            print(f"    Val F1: {last['val_f1']:.4f}")
    except Exception as e:
        print(f"  无法读取日志: {e}")
else:
    print(f"\n✗ 训练日志尚未生成")

# 检查配置文件
config_path = "models/config.json"
if os.path.exists(config_path):
    print(f"\n✓ 配置文件存在: {config_path}")
    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        print(f"  模型名称: {config.get('model_name', 'N/A')}")
        print(f"  批大小: {config.get('batch_size', 'N/A')}")
        print(f"  学习率: {config.get('learning_rate', 'N/A')}")
    except Exception as e:
        print(f"  无法读取配置: {e}")
else:
    print(f"\n✗ 配置文件尚未生成")

# 检查输出日志
log_file = "train_output.log"
if os.path.exists(log_file):
    print(f"\n✓ 输出日志存在: {log_file}")
    try:
        with open(log_file, 'r') as f:
            lines = f.readlines()
        print(f"  日志行数: {len(lines)}")
        if len(lines) > 0:
            print(f"\n  最后几行:")
            for line in lines[-5:]:
                print(f"    {line.strip()}")
    except Exception as e:
        print(f"  无法读取日志: {e}")

print("\n" + "=" * 60)
print("提示: 训练可能需要数小时才能完成")
print("可以使用以下命令查看实时输出:")
print("  tail -f train_output.log")
print("=" * 60)
