#!/usr/bin/env python
"""验证所有步骤是否完成并可以运行"""
import sys
import os

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

print("=" * 60)
print("步骤验证脚本")
print("=" * 60)

# Step 0: 环境检查
print("\n[Step 0] 环境检查")
print("-" * 60)
try:
    import sys
    version = sys.version_info
    print(f"✓ Python {version.major}.{version.minor}.{version.micro}")
    if version.major >= 3 and version.minor >= 9:
        print("  Python版本符合要求 (≥3.9)")
    else:
        print("  ⚠ Python版本可能过低")
except Exception as e:
    print(f"✗ Python检查失败: {e}")

try:
    import torch
    print(f"✓ torch {torch.__version__}")
except ImportError:
    print("✗ torch 未安装")

# Step 1: 检查文件存在性
print("\n[Step 1] 文件存在性检查")
print("-" * 60)

files_to_check = [
    ("scripts/check_video_io.py", "视频IO检查脚本"),
    ("src/datasets/frame_sampler.py", "帧采样器"),
    ("scripts/test_sampler.py", "采样器测试脚本"),
    ("src/datasets/violence_dataset.py", "数据集类"),
    ("scripts/test_dataset.py", "数据集测试脚本"),
    ("src/models/simple_cnn.py", "简单CNN模型"),
    ("scripts/test_forward.py", "前向传播测试脚本"),
    ("src/train/train_minimal.py", "最小训练脚本"),
]

all_exist = True
for filepath, desc in files_to_check:
    if os.path.exists(filepath):
        print(f"✓ {filepath} - {desc}")
    else:
        print(f"✗ {filepath} - {desc} (缺失)")
        all_exist = False

# Step 2: 检查代码导入
print("\n[Step 2] 代码导入检查")
print("-" * 60)

imports_to_check = [
    ("src.datasets.frame_sampler", "sample_frames"),
    ("src.datasets.violence_dataset", "ViolenceDataset"),
    ("src.models.simple_cnn", "SimpleVideoCNN"),
]

all_imports_ok = True
for module_name, attr_name in imports_to_check:
    try:
        module = __import__(module_name, fromlist=[attr_name])
        attr = getattr(module, attr_name)
        print(f"✓ {module_name}.{attr_name}")
    except Exception as e:
        print(f"✗ {module_name}.{attr_name} - {e}")
        all_imports_ok = False

# Step 3: 检查数据文件
print("\n[Step 3] 数据文件检查")
print("-" * 60)

data_files = [
    ("data/manifests/split_train.csv", "训练集CSV"),
    ("data/manifests/split_val.csv", "验证集CSV"),
]

all_data_ok = True
for filepath, desc in data_files:
    if os.path.exists(filepath):
        print(f"✓ {filepath} - {desc}")
        # 检查CSV格式
        try:
            import pandas as pd
            df = pd.read_csv(filepath)
            if 'path' in df.columns and 'label' in df.columns:
                print(f"  CSV格式正确，共{len(df)}条记录")
            else:
                print(f"  ⚠ CSV格式可能不正确，缺少path或label列")
        except Exception as e:
            print(f"  ⚠ 无法读取CSV: {e}")
    else:
        print(f"✗ {filepath} - {desc} (缺失)")
        all_data_ok = False

# 检查视频文件示例
video_dirs = [
    "data/Real Life Violence Dataset/Violence",
    "data/Real Life Violence Dataset/NonViolence",
]

print("\n视频文件检查:")
for vdir in video_dirs:
    if os.path.exists(vdir):
        mp4_files = [f for f in os.listdir(vdir) if f.endswith('.mp4')]
        print(f"✓ {vdir}: {len(mp4_files)} 个MP4文件")
    else:
        print(f"✗ {vdir}: 目录不存在")

# 总结
print("\n" + "=" * 60)
print("总结")
print("=" * 60)

if all_exist and all_imports_ok and all_data_ok:
    print("✓ 所有文件都存在且代码可以导入")
    print("\n下一步:")
    print("1. 安装缺失的依赖: pip install opencv-python pandas numpy")
    print("2. 运行测试脚本验证各步骤")
else:
    print("⚠ 部分文件或导入存在问题，请检查上述输出")

print("\n建议的测试顺序:")
print("1. python scripts/check_video_io.py <video_path>")
print("2. python scripts/test_sampler.py")
print("3. python scripts/test_dataset.py")
print("4. python scripts/test_forward.py")
print("5. python -m src.train.train_minimal")
