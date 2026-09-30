"""Train the MNIST digit recogniser used by the clock analyser (saves ml/artifacts/digit_cnn.pt).

Augmentation (rotation, scale, thicker/thinner strokes) makes it more robust to clock numbers, which are
often small, rotated around the dial and drawn with a finger.
"""
import sys
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader
from torchvision import transforms
from torchvision.datasets import MNIST

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from neurolens_ml import config  # noqa: E402
from neurolens_ml.clock.digits import WEIGHTS, _net  # noqa: E402

torch.manual_seed(config.RANDOM_STATE)
root = config.DATA_ROOT / "data" / "raw" / "mnist"
norm = transforms.Normalize((0.1307,), (0.3081,))
train_tf = transforms.Compose([
    transforms.RandomAffine(degrees=25, translate=(0.1, 0.1), scale=(0.8, 1.15), shear=10),
    transforms.ToTensor(),
    transforms.RandomApply([transforms.Lambda(lambda t: torch.nn.functional.max_pool2d(t[None], 3, 1, 1)[0])], p=0.3),
    norm,
])
train = DataLoader(MNIST(root, train=True, transform=train_tf), batch_size=128, shuffle=True, num_workers=0)
test = DataLoader(MNIST(root, train=False, transform=transforms.Compose([transforms.ToTensor(), norm])), batch_size=512)

net = _net()
opt = torch.optim.Adam(net.parameters(), 1e-3)
sched = torch.optim.lr_scheduler.StepLR(opt, 2, 0.3)
for epoch in range(4):
    net.train()
    for i, (x, y) in enumerate(train):
        opt.zero_grad()
        loss = torch.nn.functional.cross_entropy(net(x), y)
        loss.backward()
        opt.step()
    sched.step()
    net.eval()
    correct = 0
    with torch.inference_mode():
        for x, y in test:
            correct += (net(x).argmax(1) == y).sum().item()
    print(f"epoch {epoch + 1}: test accuracy {correct / 10000:.4f}", flush=True)
torch.save(net.state_dict(), WEIGHTS)
print("saved", WEIGHTS, WEIGHTS.stat().st_size // 1024, "KB")
