import pandas as pd
import torch
from torch.utils.data import Dataset
from src.datasets.frame_sampler import sample_frames

class ViolenceDataset(Dataset):
    def __init__(self, csv_path):
        self.df = pd.read_csv(csv_path)

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        frames = sample_frames(row["path"])
        frames = torch.tensor(frames).permute(0, 3, 1, 2).float()
        label = torch.tensor(row["label"]).long()
        return frames, label
