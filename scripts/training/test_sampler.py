import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.datasets.frame_sampler import sample_frames

video = "data/Real Life Violence Dataset/Violence/V_1.mp4"
frames = sample_frames(video)

print(frames.shape)
print(frames.min(), frames.max())
