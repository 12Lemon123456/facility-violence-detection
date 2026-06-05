#!/bin/bash
# 打包 Kaggle 用：代码 zip + 数据子集 zip（每类 N 个视频，体积小、上传快）
set -e
cd "$(dirname "$0")/.."
PER_CLASS=${1:-150}
WORK=/tmp/kaggle_pack_$$
mkdir -p "$WORK/data/manifests" "$WORK/data/Real Life Violence Dataset/Violence" "$WORK/data/Real Life Violence Dataset/NonViolence"
cleanup() { rm -rf "$WORK"; }; trap cleanup EXIT

echo "=============================================="
echo "打包供 Kaggle 使用（子集：每类 ${PER_CLASS} 个视频）"
echo "=============================================="

# 生成子集 CSV 并复制用到的视频到 $WORK/data
python3 << PY
import pandas as pd
import shutil
from pathlib import Path
v_dir = Path("data/Real Life Violence Dataset/Violence")
nv_dir = Path("data/Real Life Violence Dataset/NonViolence")
out = Path("$WORK/data")
per = $PER_CLASS
rows = []
for f in sorted(v_dir.glob("*.mp4"))[:per]:
    rows.append({"path": f"data/Real Life Violence Dataset/Violence/{f.name}", "label": 1})
    shutil.copy2(f, out / "Real Life Violence Dataset" / "Violence" / f.name)
for f in sorted(nv_dir.glob("*.mp4"))[:per]:
    rows.append({"path": f"data/Real Life Violence Dataset/NonViolence/{f.name}", "label": 0})
    shutil.copy2(f, out / "Real Life Violence Dataset" / "NonViolence" / f.name)
df = pd.DataFrame(rows).sample(frac=1, random_state=42).reset_index(drop=True)
n = len(df)
train_df = df[: int(n * 0.7)]
val_df = df[int(n * 0.7) : int(n * 0.85)]
test_df = df[int(n * 0.85) :]
train_df.to_csv(out / "manifests" / "split_train.csv", index=False)
val_df.to_csv(out / "manifests" / "split_val.csv", index=False)
test_df.to_csv(out / "manifests" / "split_test.csv", index=False)
print(f"  子集: train={len(train_df)}, val={len(val_df)}, test={len(test_df)}")
PY

echo "1. 打包数据子集 -> violence_data.zip"
cd "$WORK" && zip -rq violence_data.zip data && mv violence_data.zip "$OLDPWD" && cd "$OLDPWD"
echo "   已生成: violence_data.zip ($(du -h violence_data.zip | cut -f1))"

echo "2. 打包代码 -> violence_code.zip"
zip -rq violence_code.zip src scripts requirements.txt -x "*.pyc" -x "*__pycache__*" -x "*.DS_Store"
echo "   已生成: violence_code.zip ($(du -h violence_code.zip | cut -f1))"

echo ""
echo "下一步：上传 violence_data.zip、violence_code.zip 到 Kaggle -> New Dataset，然后按 docs/KAGGLE_TRAIN.md 运行 Notebook。"
echo "（全量数据可在终端执行: bash scripts/pack_for_kaggle.sh ，耗时较长）"
cleanup
