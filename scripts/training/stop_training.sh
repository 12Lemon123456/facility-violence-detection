#!/bin/bash
# 停止训练脚本

echo "正在停止训练进程..."

# 尝试多种方式停止训练
pkill -f "train_baseline" 2>/dev/null
pkill -f "python.*train" 2>/dev/null

# 等待一下
sleep 2

echo "训练进程已停止"
echo ""
echo "当前状态："
python scripts/check_training_status.py 2>/dev/null || echo "无法检查状态"
