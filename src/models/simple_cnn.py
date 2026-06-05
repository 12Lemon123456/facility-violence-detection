import torch
import torch.nn as nn
import torchvision.models as models

class SimpleVideoCNN(nn.Module):
    def __init__(self, use_pretrained=True):
        super().__init__()
        # Use weights='DEFAULT' for newer torchvision, fallback to pretrained=True for older versions
        if use_pretrained:
            try:
                base = models.resnet18(weights='DEFAULT')
            except (TypeError, PermissionError, Exception) as e:
                try:
                    base = models.resnet18(pretrained=True)
                except (TypeError, PermissionError, Exception) as e:
                    # If download fails, use untrained model
                    print(f"Warning: Could not load pretrained weights ({e}), using untrained model")
                    base = models.resnet18(weights=None)
        else:
            base = models.resnet18(weights=None)
        self.cnn = nn.Sequential(*list(base.children())[:-1])
        self.fc = nn.Linear(512, 2)

    def forward(self, x):
        # x: (B, T, C, H, W)
        B, T, C, H, W = x.shape
        x = x.view(B*T, C, H, W)
        feat = self.cnn(x).squeeze(-1).squeeze(-1)
        feat = feat.view(B, T, -1).mean(dim=1)  # temporal avg
        return self.fc(feat)
