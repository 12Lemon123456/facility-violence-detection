import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.datasets.violence_dataset import ViolenceDataset

ds = ViolenceDataset("data/manifests/split_train.csv")
x, y = ds[0]
print(x.shape, y)
