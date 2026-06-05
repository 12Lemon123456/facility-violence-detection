"""
在 Kaggle Notebook 中运行：先设置数据路径，再执行训练。
用法：在 Notebook 里先解压代码和数据、建立 data 目录后，再运行：
  !python scripts/kaggle_run.py

或直接在本项目根目录（/kaggle/working）下：
  !python -m src.train.train_baseline
  !python -m src.train.test_evaluate
"""
import os
import sys

def main():
    root = os.getcwd()
    if not os.path.exists("src/train/train_baseline.py"):
        # 可能在 scripts 下被调用
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        os.chdir(root)
    if not os.path.exists("data/manifests/split_train.csv"):
        print("错误: 未找到 data/manifests/split_train.csv，请先在 Notebook 中解压数据并建立 data 路径")
        sys.exit(1)
    print("项目根目录:", os.getcwd())
    print("开始训练...")
    import runpy
    runpy.run_path("src/train/train_baseline.py", run_name="__main__")
    print("训练完成。运行测试评估...")
    runpy.run_path("src/train/test_evaluate.py", run_name="__main__")

if __name__ == "__main__":
    main()
