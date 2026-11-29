#!/usr/bin/env python3
"""
Evaluation metrics for demand forecasting.
"""

import torch
import numpy as np
from typing import Dict, List, Tuple
from scipy import stats


def mae(y_true: torch.Tensor, y_pred: torch.Tensor) -> float:
    """Mean Absolute Error."""
    return torch.mean(torch.abs(y_true - y_pred)).item()


def rmse(y_true: torch.Tensor, y_pred: torch.Tensor) -> float:
    """Root Mean Squared Error."""
    return torch.sqrt(torch.mean((y_true - y_pred) ** 2)).item()


def mape(y_true: torch.Tensor, y_pred: torch.Tensor, epsilon: float = 1e-8) -> float:
    """Mean Absolute Percentage Error."""
    y_true = y_true.float()
    y_pred = y_pred.float()
    return torch.mean(torch.abs((y_true - y_pred) / (torch.abs(y_true) + epsilon))).item() * 100


def smape(y_true: torch.Tensor, y_pred: torch.Tensor) -> float:
    """Symmetric Mean Absolute Percentage Error."""
    y_true = y_true.float()
    y_pred = y_pred.float()
    return torch.mean(2.0 * torch.abs(y_pred - y_true) / (torch.abs(y_pred) + torch.abs(y_true) + 1e-8)).item() * 100


def huber_loss(y_true: torch.Tensor, y_pred: torch.Tensor, delta: float = 1.0) -> float:
    """Huber loss (robust to outliers)."""
    diff = torch.abs(y_true - y_pred)
    loss = torch.where(diff <= delta, 0.5 * diff ** 2, delta * (diff - 0.5 * delta))
    return torch.mean(loss).item()


def evaluate_model(
    y_true: torch.Tensor,
    y_pred: torch.Tensor,
    sample_weights: torch.Tensor = None
) -> Dict[str, float]:
    """Compute all metrics for model evaluation."""
    y_true = y_true.flatten() if y_true.dim() > 1 else y_true
    y_pred = y_pred.flatten() if y_pred.dim() > 1 else y_pred

    if sample_weights is not None:
        sample_weights = sample_weights.flatten() if sample_weights.dim() > 1 else sample_weights

    metrics = {
        "MAE": mae(y_true, y_pred),
        "RMSE": rmse(y_true, y_pred),
        "MAPE": mape(y_true, y_pred),
        "sMAPE": smape(y_true, y_pred),
        "Huber": huber_loss(y_true, y_pred)
    }

    return metrics


def compute_degradation(
    disrupted_metrics: Dict[str, float],
    normal_metrics: Dict[str, float]
) -> Dict[str, float]:
    """
    Compute degradation ratio: (disrupted - normal) / normal
    Positive values indicate worse performance under disruption.
    """
    degradation = {}
    for key in normal_metrics:
        if normal_metrics[key] != 0:
            degradation[key] = (disrupted_metrics[key] - normal_metrics[key]) / normal_metrics[key]
        else:
            degradation[key] = 0.0
    return degradation


def wilcoxon_test(
    model1_metrics: List[float],
    model2_metrics: List[float]
) -> Tuple[float, float]:
    """
    Paired Wilcoxon signed-rank test between models.

    Returns:
        (statistic, p-value)
    """
    if len(model1_metrics) != len(model2_metrics):
        raise ValueError("Metrics lists must have same length")

    if len(model1_metrics) < 2:
        return 0.0, 1.0

    statistic, p_value = stats.wilcoxon(model1_metrics, model2_metrics)
    return float(statistic), float(p_value)