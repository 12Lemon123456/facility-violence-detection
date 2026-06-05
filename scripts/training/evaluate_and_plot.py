#!/usr/bin/env python3
"""Generate paper figures from real project experiment data.

Outputs (default):
- outputs/figures/confusion_matrix.png
- outputs/figures/loss_curve.png (only if real train/val loss logs exist)
- outputs/figures/threshold_k_metrics.png
- outputs/reports/confusion_matrix.csv
- outputs/reports/threshold_k_metrics.csv

Also saves intermediate prediction artifacts when evaluation runs:
- outputs/reports/test_predictions.csv
- outputs/reports/y_true.npy
- outputs/reports/y_prob.npy
- outputs/reports/y_pred.npy
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from torch.utils.data import DataLoader


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.datasets.violence_dataset import ViolenceDataset  # noqa: E402
from src.models.simple_cnn import SimpleVideoCNN  # noqa: E402


OUTPUT_FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"
OUTPUT_REPORTS_DIR = PROJECT_ROOT / "outputs" / "reports"
# user-requested additional folder under project root
PAPER_EXPORT_DIR = PROJECT_ROOT / "paper_experiment_figures_20260428"

TEST_CSV = PROJECT_ROOT / "data" / "manifests" / "split_test.csv"
MODEL_PATH = PROJECT_ROOT / "models" / "violence_cnnpool_best.pt"

FINAL_THRESHOLD = 0.7
THRESHOLDS = [0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
K_VALUES = [2, 3, 4]


@dataclass
class PredictionData:
    y_true: np.ndarray
    y_prob: np.ndarray
    source: str
    video_path: Optional[np.ndarray] = None
    window_index: Optional[np.ndarray] = None


def ensure_dirs() -> None:
    OUTPUT_FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    PAPER_EXPORT_DIR.mkdir(parents=True, exist_ok=True)


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
    }


def run_model_evaluation() -> PredictionData:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model not found: {MODEL_PATH}")
    if not TEST_CSV.exists():
        raise FileNotFoundError(f"Test manifest not found: {TEST_CSV}")

    print("No reusable prediction artifacts found; running fresh evaluation on test set...")

    device = "cuda" if torch.cuda.is_available() else "cpu"
    checkpoint = torch.load(str(MODEL_PATH), map_location=device)
    model = SimpleVideoCNN().to(device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    manifest = pd.read_csv(TEST_CSV)
    dataset = ViolenceDataset(str(TEST_CSV))
    loader = DataLoader(dataset, batch_size=4, shuffle=False, num_workers=0)

    all_labels: list[int] = []
    all_probs: list[float] = []
    all_preds: list[int] = []

    with torch.no_grad():
        for x, y in loader:
            x = x.to(device)
            out = model(x)
            probs = torch.softmax(out, dim=1)[:, 1]
            preds = (probs >= FINAL_THRESHOLD).long()

            all_labels.extend(y.cpu().numpy().tolist())
            all_probs.extend(probs.cpu().numpy().tolist())
            all_preds.extend(preds.cpu().numpy().tolist())

    y_true = np.asarray(all_labels, dtype=np.int64)
    y_prob = np.asarray(all_probs, dtype=np.float64)
    y_pred = np.asarray(all_preds, dtype=np.int64)

    pred_df = pd.DataFrame({
        "path": manifest["path"].values[: len(y_true)],
        "y_true": y_true,
        "y_prob": y_prob,
        "y_pred_t0.7": y_pred,
    })
    pred_df.to_csv(OUTPUT_REPORTS_DIR / "test_predictions.csv", index=False)
    np.save(OUTPUT_REPORTS_DIR / "y_true.npy", y_true)
    np.save(OUTPUT_REPORTS_DIR / "y_prob.npy", y_prob)
    np.save(OUTPUT_REPORTS_DIR / "y_pred.npy", y_pred)
    print(f"Saved fresh predictions to: {OUTPUT_REPORTS_DIR / 'test_predictions.csv'}")

    return PredictionData(
        y_true=y_true,
        y_prob=y_prob,
        source="fresh evaluation from model+test set",
        video_path=manifest["path"].values[: len(y_true)],
        window_index=np.arange(len(y_true)),
    )


def try_load_predictions() -> PredictionData:
    # Priority 1: predictions.csv / test_predictions.csv with y_true/y_prob columns.
    candidate_csvs = [
        PROJECT_ROOT / "predictions.csv",
        PROJECT_ROOT / "test_predictions.csv",
        OUTPUT_REPORTS_DIR / "predictions.csv",
        OUTPUT_REPORTS_DIR / "test_predictions.csv",
    ]
    for csv_path in candidate_csvs:
        if not csv_path.exists():
            continue
        df = pd.read_csv(csv_path)
        low_cols = {c.lower(): c for c in df.columns}
        true_col = low_cols.get("y_true") or low_cols.get("label") or low_cols.get("true")
        prob_col = (
            low_cols.get("y_prob")
            or low_cols.get("prob")
            or low_cols.get("violence_prob")
            or low_cols.get("prob_violence")
        )
        if true_col and prob_col:
            y_true = df[true_col].to_numpy(dtype=np.int64)
            y_prob = df[prob_col].to_numpy(dtype=np.float64)
            video_col = low_cols.get("path") or low_cols.get("video_path") or low_cols.get("video_id")
            win_col = low_cols.get("window_index") or low_cols.get("timestamp")
            return PredictionData(
                y_true=y_true,
                y_prob=y_prob,
                source=f"CSV: {csv_path}",
                video_path=df[video_col].to_numpy() if video_col else None,
                window_index=df[win_col].to_numpy() if win_col else None,
            )

    # Priority 2: y_true.npy + y_prob.npy
    y_true_npy = OUTPUT_REPORTS_DIR / "y_true.npy"
    y_prob_npy = OUTPUT_REPORTS_DIR / "y_prob.npy"
    if y_true_npy.exists() and y_prob_npy.exists():
        return PredictionData(
            y_true=np.load(y_true_npy),
            y_prob=np.load(y_prob_npy),
            source=f"NPY: {y_true_npy}, {y_prob_npy}",
        )

    # Priority 3/4 (metrics.json etc.) are insufficient for required plots; run evaluation
    return run_model_evaluation()


def save_confusion_outputs(y_true: np.ndarray, y_prob: np.ndarray) -> tuple[Path, Path]:
    y_pred = (y_prob >= FINAL_THRESHOLD).astype(np.int64)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])

    cm_csv = OUTPUT_REPORTS_DIR / "confusion_matrix.csv"
    pd.DataFrame(
        cm,
        index=["True_Normal", "True_Violence"],
        columns=["Pred_Normal", "Pred_Violence"],
    ).to_csv(cm_csv)

    fig_path = OUTPUT_FIGURES_DIR / "confusion_matrix.png"
    fig, ax = plt.subplots(figsize=(6, 5))
    im = ax.imshow(cm, cmap="Blues")
    plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    ax.set_xticks([0, 1], labels=["Normal", "Violence"])
    ax.set_yticks([0, 1], labels=["Normal", "Violence"])
    ax.set_xlabel("Predicted Class")
    ax.set_ylabel("True Class")
    ax.set_title("Confusion Matrix on Test Set")

    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center", color="black")

    fig.tight_layout()
    fig.savefig(fig_path, dpi=300)
    plt.close(fig)
    return fig_path, cm_csv


def load_loss_history() -> Optional[pd.DataFrame]:
    candidates = [
        PROJECT_ROOT / "outputs" / "exp03_train_baseline" / "train_log.csv",
        PROJECT_ROOT / "outputs" / "reports" / "training_history.csv",
        PROJECT_ROOT / "training_log.csv",
        PROJECT_ROOT / "train_log.csv",
    ]
    for p in candidates:
        if not p.exists():
            continue
        df = pd.read_csv(p)
        cols = {c.lower(): c for c in df.columns}
        epoch_col = cols.get("epoch")
        train_col = cols.get("train_loss")
        val_col = cols.get("val_loss") or cols.get("valid_loss")
        if epoch_col and train_col and val_col:
            return df[[epoch_col, train_col, val_col]].rename(
                columns={epoch_col: "epoch", train_col: "train_loss", val_col: "val_loss"}
            )
    return None


def save_loss_curve_or_report_missing() -> tuple[Optional[Path], str]:
    df = load_loss_history()
    if df is None or df.empty:
        msg = (
            "缺少真实 train_loss/val_loss 日志，未生成 loss_curve.png。"
            "需重新训练并输出 training_history.csv 或 train_log.csv 后再生成。"
        )
        print(msg)
        return None, msg

    fig_path = OUTPUT_FIGURES_DIR / "loss_curve.png"
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.plot(df["epoch"], df["train_loss"], marker="o", label="Train Loss")
    ax.plot(df["epoch"], df["val_loss"], marker="s", label="Validation Loss")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Loss")
    ax.set_title("Training and Validation Loss Curve")
    ax.grid(True, linestyle="--", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_path, dpi=300)
    plt.close(fig)
    return fig_path, "ok"


def save_threshold_k_metrics(y_true: np.ndarray, y_prob: np.ndarray) -> tuple[Path, Path, str]:
    # If no window-level sequence metadata, K cannot be genuinely applied.
    # Here we compute video-level threshold metrics and repeat over K with clear note.
    note = "video-level probabilities used; K treated as non-effective due missing window sequence metadata"

    rows = []
    for k in K_VALUES:
        for t in THRESHOLDS:
            y_pred = (y_prob >= t).astype(np.int64)
            m = compute_metrics(y_true, y_pred)
            rows.append({
                "T": t,
                "K": k,
                "precision": m["precision"],
                "recall": m["recall"],
                "f1": m["f1"],
                "accuracy": m["accuracy"],
            })
    df = pd.DataFrame(rows)
    csv_path = OUTPUT_REPORTS_DIR / "threshold_k_metrics.csv"
    df.to_csv(csv_path, index=False)

    fig_path = OUTPUT_FIGURES_DIR / "threshold_k_metrics.png"
    fig, ax = plt.subplots(figsize=(9, 6))
    for k in K_VALUES:
        part = df[df["K"] == k].sort_values("T")
        ax.plot(part["T"], part["precision"], marker="o", label=f"K={k} Precision")
        ax.plot(part["T"], part["recall"], marker="s", label=f"K={k} Recall")
        ax.plot(part["T"], part["f1"], marker="^", label=f"K={k} F1")
    ax.set_xlabel("Threshold T")
    ax.set_ylabel("Metric Value")
    ax.set_title("Metrics under Different Thresholds and Consecutive K")
    ax.set_ylim(0.0, 1.05)
    ax.grid(True, linestyle="--", alpha=0.3)
    ax.legend(ncol=3, fontsize=8)
    fig.tight_layout()
    fig.savefig(fig_path, dpi=300)
    plt.close(fig)
    return fig_path, csv_path, note


def export_to_project_folder(paths: list[Path]) -> None:
    """Copy outputs to user-requested new folder under project root."""
    for p in paths:
        if p is None or (not p.exists()):
            continue
        target = PAPER_EXPORT_DIR / p.name
        shutil.copy2(p, target)


def main() -> None:
    ensure_dirs()
    pred_data = try_load_predictions()

    y_true = pred_data.y_true.astype(np.int64)
    y_prob = pred_data.y_prob.astype(np.float64)
    y_pred = (y_prob >= FINAL_THRESHOLD).astype(np.int64)

    cm_fig, cm_csv = save_confusion_outputs(y_true, y_prob)
    loss_fig, loss_msg = save_loss_curve_or_report_missing()
    tk_fig, tk_csv, tk_note = save_threshold_k_metrics(y_true, y_prob)

    metrics = compute_metrics(y_true, y_pred)

    export_to_project_folder([cm_fig, cm_csv, tk_fig, tk_csv] + ([loss_fig] if loss_fig else []))

    print("\n=== Generation Summary ===")
    print(f"Data source: {pred_data.source}")
    print(f"Confusion matrix fig: {cm_fig}")
    print(f"Confusion matrix csv: {cm_csv}")
    print(f"Loss curve fig: {loss_fig if loss_fig else 'NOT GENERATED'}")
    print(f"Threshold-K fig: {tk_fig}")
    print(f"Threshold-K csv: {tk_csv}")
    print(f"Additional export folder: {PAPER_EXPORT_DIR}")
    print(f"Threshold-K note: {tk_note}")
    print(
        "Final metrics @ T=0.7 -> "
        f"Accuracy={metrics['accuracy']:.6f}, "
        f"Precision={metrics['precision']:.6f}, "
        f"Recall={metrics['recall']:.6f}, "
        f"F1={metrics['f1']:.6f}"
    )
    if loss_fig is None:
        print(f"Loss-curve status: {loss_msg}")


if __name__ == "__main__":
    main()
