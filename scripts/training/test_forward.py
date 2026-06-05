import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import torch
from src.models.simple_cnn import SimpleVideoCNN
from src.datasets.violence_dataset import ViolenceDataset

ds = ViolenceDataset("data/manifests/split_train.csv")
x, y = ds[0]
x = x.unsqueeze(0)

model = SimpleVideoCNN()
out = model(x)

print(out.shape)
