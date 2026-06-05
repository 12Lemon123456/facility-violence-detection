#!/bin/bash
# 打包供 Kaggle 使用的数据和代码（两个 zip）
set -e
cd "$(dirname "$0")/.."

echo "=============================================="
echo "打包供 Kaggle 使用"
echo "=============================================="

# 1. 数据 zip（manifests + 视频）
if [ ! -d "data/manifests" ] || [ ! -d "data/Real Life Violence Dataset" ]; then
  echo "错误: 需要 data/manifests 和 data/Real Life Violence Dataset"
  exit 1
fi
echo "1. 打包数据 -> violence_data.zip"
zip -r violence_data.zip data/manifests "data/Real Life Violence Dataset" -x "*.DS_Store"
echo "   已生成: violence_data.zip ($(du -h violence_data.zip | cut -f1))"

# 2. 代码 zip
echo "2. 打包代码 -> violence_code.zip"
zip -r violence_code.zip src scripts requirements.txt -x "*.pyc" -x "*__pycache__*" -x "*.DS_Store"
echo "   已生成: violence_code.zip ($(du -h violence_code.zip | cut -f1))"

echo ""
echo "下一步："
echo "  1. 上传 violence_data.zip 到 Kaggle -> New Dataset（记下数据集名）"
echo "  2. 上传 violence_code.zip 到 Kaggle -> New Dataset（记下数据集名）"
echo "  3. 新建 Notebook，添加两个数据集，开启 GPU，按 docs/KAGGLE_TRAIN.md 运行"
