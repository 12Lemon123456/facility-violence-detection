import torch
from torch.utils.data import DataLoader
from src.datasets.violence_dataset import ViolenceDataset
from src.models.simple_cnn import SimpleVideoCNN

ds = ViolenceDataset("data/manifests/split_train.csv")
dl = DataLoader(ds, batch_size=2, shuffle=True)

model = SimpleVideoCNN()
opt = torch.optim.Adam(model.parameters(), lr=1e-4)
loss_fn = torch.nn.CrossEntropyLoss()

for i, (x, y) in enumerate(dl):
    out = model(x)
    loss = loss_fn(out, y)
    loss.backward()
    opt.step()
    opt.zero_grad()

    print("step", i, "loss", loss.item())
    if i == 10:
        break
