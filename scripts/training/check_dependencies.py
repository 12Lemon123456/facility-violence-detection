#!/usr/bin/env python
"""检查所有必需的依赖是否已安装"""
import sys

missing = []
try:
    import cv2
    print("✓ opencv-python")
except ImportError:
    missing.append("opencv-python")
    print("✗ opencv-python")

try:
    import torch
    print(f"✓ torch {torch.__version__}")
except ImportError:
    missing.append("torch")
    print("✗ torch")

try:
    import torchvision
    print(f"✓ torchvision {torchvision.__version__}")
except ImportError:
    missing.append("torchvision")
    print("✗ torchvision")

try:
    import pandas
    print(f"✓ pandas {pandas.__version__}")
except ImportError:
    missing.append("pandas")
    print("✗ pandas")

try:
    import numpy
    print(f"✓ numpy {numpy.__version__}")
except ImportError:
    missing.append("numpy")
    print("✗ numpy")

if missing:
    print(f"\n缺少依赖: {', '.join(missing)}")
    print("请运行: pip install " + " ".join(missing))
    sys.exit(1)
else:
    print("\n所有依赖已安装！")
