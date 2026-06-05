"""
生成CSV清单文件，用于Dataset加载
生成完整的dataset_manifest.csv和70/15/15的train/val/test split
确保类别平衡（stratified split）
"""
import pandas as pd
import os
import numpy as np
from pathlib import Path

def generate_manifest():
    base_dir = Path("data/Real Life Violence Dataset")
    
    # 收集所有视频文件
    videos = []
    
    # Violence类 (label=1)
    violence_dir = base_dir / "Violence"
    if violence_dir.exists():
        for video_file in sorted(violence_dir.glob("*.mp4")):
            videos.append({
                "path": str(video_file),
                "label": 1
            })
    
    # NonViolence类 (label=0)
    nonviolence_dir = base_dir / "NonViolence"
    if nonviolence_dir.exists():
        for video_file in sorted(nonviolence_dir.glob("*.mp4")):
            videos.append({
                "path": str(video_file),
                "label": 0
            })
    
    # 创建DataFrame
    df = pd.DataFrame(videos)
    
    print(f"总样本数: {len(df)}")
    print(f"  Violence (1): {(df['label']==1).sum()}")
    print(f"  NonViolence (0): {(df['label']==0).sum()}")
    
    # 保存完整manifest
    os.makedirs("data/manifests", exist_ok=True)
    df.to_csv("data/manifests/dataset_manifest.csv", index=False)
    print(f"\n✓ 已保存完整清单: data/manifests/dataset_manifest.csv")
    
    # 使用stratified split确保类别平衡
    # 先分出train (70%)，剩下的30%再分成val (15%)和test (15%)
    np.random.seed(42)
    
    # 按类别分组
    violence_df = df[df['label'] == 1].reset_index(drop=True)
    nonviolence_df = df[df['label'] == 0].reset_index(drop=True)
    
    # 打乱每个类别
    violence_df = violence_df.sample(frac=1, random_state=42).reset_index(drop=True)
    nonviolence_df = nonviolence_df.sample(frac=1, random_state=42).reset_index(drop=True)
    
    # 计算每个split的样本数
    n_violence = len(violence_df)
    n_nonviolence = len(nonviolence_df)
    
    # 70/15/15 split
    train_v_start, train_v_end = 0, int(n_violence * 0.7)
    val_v_start, val_v_end = train_v_end, train_v_end + int(n_violence * 0.15)
    test_v_start, test_v_end = val_v_end, n_violence
    
    train_nv_start, train_nv_end = 0, int(n_nonviolence * 0.7)
    val_nv_start, val_nv_end = train_nv_end, train_nv_end + int(n_nonviolence * 0.15)
    test_nv_start, test_nv_end = val_nv_end, n_nonviolence
    
    # 创建split
    train_df = pd.concat([
        violence_df.iloc[train_v_start:train_v_end],
        nonviolence_df.iloc[train_nv_start:train_nv_end]
    ], ignore_index=True).sample(frac=1, random_state=42).reset_index(drop=True)
    
    val_df = pd.concat([
        violence_df.iloc[val_v_start:val_v_end],
        nonviolence_df.iloc[val_nv_start:val_nv_end]
    ], ignore_index=True).sample(frac=1, random_state=42).reset_index(drop=True)
    
    test_df = pd.concat([
        violence_df.iloc[test_v_start:test_v_end],
        nonviolence_df.iloc[test_nv_start:test_nv_end]
    ], ignore_index=True).sample(frac=1, random_state=42).reset_index(drop=True)
    
    # 保存split文件
    train_df.to_csv("data/manifests/split_train.csv", index=False)
    val_df.to_csv("data/manifests/split_val.csv", index=False)
    test_df.to_csv("data/manifests/split_test.csv", index=False)
    
    print(f"\n✓ 已生成70/15/15 split:")
    print(f"  训练集: {len(train_df)} 个样本")
    print(f"    Violence: {(train_df['label']==1).sum()}, NonViolence: {(train_df['label']==0).sum()}")
    print(f"  验证集: {len(val_df)} 个样本")
    print(f"    Violence: {(val_df['label']==1).sum()}, NonViolence: {(val_df['label']==0).sum()}")
    print(f"  测试集: {len(test_df)} 个样本")
    print(f"    Violence: {(test_df['label']==1).sum()}, NonViolence: {(test_df['label']==0).sum()}")
    print(f"\n保存到: data/manifests/")

if __name__ == "__main__":
    generate_manifest()
