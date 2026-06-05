# Model Weights

Place the trained checkpoint here:

```
violence_cnnpool_best.pt
```

Training config: `config.json` in this directory.

The checkpoint is **not** included in this repository (file size ~128 MB, exceeds GitHub's 100 MB limit). Options:

1. Train locally: `python src/train/train_baseline.py`
2. Download from a GitHub Release (add your own)
3. Use Git LFS: `git lfs track "*.pt"`
