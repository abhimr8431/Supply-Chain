#!/usr/bin/env python3
"""
Strict chronological 70/15/15 temporal train/val/test split with leak-free scaling.
Scalers are fit ONLY on the training split.
"""

from dataclasses import dataclass
from typing import Tuple

import numpy as np
from sklearn.preprocessing import StandardScaler


@dataclass
class TemporalSplits:
    """Container for scaled temporal splits."""
    X_train: np.ndarray
    y_train: np.ndarray
    X_val: np.ndarray
    y_val: np.ndarray
    X_test: np.ndarray
    y_test: np.ndarray
    feature_scaler: StandardScaler
    target_mean: float
    target_std: float
    train_end: int
    val_end: int


def make_temporal_windows(
    features: np.ndarray,
    demand_mat: np.ndarray,
    window_in: int = 12,
    horizon: int = 4,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Create sliding forecast windows without shuffling:
    - Input X[s]: features[t] at forecast origin t (which already embeds 12w lags)
    - Target y[s]: demand_mat[t+1 : t+1+horizon]^T -> [N, H]
    """
    n_weeks, n_nodes, n_feats = features.shape
    samples_x = []
    samples_y = []

    for t in range(window_in - 1, n_weeks - horizon):
        samples_x.append(features[t])  # [N, F]
        samples_y.append(demand_mat[t + 1 : t + 1 + horizon].T)  # [N, H]

    return np.stack(samples_x, axis=0), np.stack(samples_y, axis=0)


def split_and_scale_temporal(
    X: np.ndarray,
    y: np.ndarray,
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
) -> TemporalSplits:
    """
    Split [S, N, F] and [S, N, H] chronologically (70/15/15).
    Fits StandardScaler on X_train only.
    """
    n_samples = X.shape[0]
    train_end = int(n_samples * train_ratio)
    val_end = int(n_samples * (train_ratio + val_ratio))

    X_train, y_train = X[:train_end], y[:train_end]
    X_val, y_val = X[train_end:val_end], y[train_end:val_end]
    X_test, y_test = X[val_end:], y[val_end:]

    scaler = StandardScaler()
    n_tr, n_nodes, n_feats = X_train.shape
    scaler.fit(X_train.reshape(-1, n_feats))

    X_train_s = scaler.transform(X_train.reshape(-1, n_feats)).reshape(n_tr, n_nodes, n_feats).astype(np.float32)
    X_val_s = scaler.transform(X_val.reshape(-1, n_feats)).reshape(X_val.shape[0], n_nodes, n_feats).astype(np.float32)
    X_test_s = scaler.transform(X_test.reshape(-1, n_feats)).reshape(X_test.shape[0], n_nodes, n_feats).astype(np.float32)

    return TemporalSplits(
        X_train=X_train_s,
        y_train=y_train.astype(np.float32),
        X_val=X_val_s,
        y_val=y_val.astype(np.float32),
        X_test=X_test_s,
        y_test=y_test.astype(np.float32),
        feature_scaler=scaler,
        target_mean=float(y_train.mean()),
        target_std=float(y_train.std() if y_train.std() > 0 else 1.0),
        train_end=train_end,
        val_end=val_end,
    )
