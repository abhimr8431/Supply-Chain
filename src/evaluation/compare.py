#!/usr/bin/env python3
"""
Model comparison and result aggregation.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional
import torch
from scipy import stats

from .metrics import evaluate_model, compute_degradation, wilcoxon_test


def aggregate_results(
    results: Dict[str, Dict[str, float]],
    run_id: str = None
) -> pd.DataFrame:
    """Aggregate results from multiple runs into a DataFrame."""
    rows = []
    for model, metrics in results.items():
        row = {"model": model}
        row.update(metrics)
        if run_id:
            row["run_id"] = run_id
        rows.append(row)
    return pd.DataFrame(rows)


def compute_summary_statistics(
    metric_values: Dict[str, List[float]],
    confidence: float = 0.95
) -> pd.DataFrame:
    """Compute mean, std, and confidence intervals for metrics."""
    rows = []
    for metric, values in metric_values.items():
        arr = np.array(values)
        mean = np.mean(arr)
        std = np.std(arr, ddof=1)
        n = len(arr)

        if n > 1:
            se = std / np.sqrt(n)
            t_val = stats.t.ppf((1 + confidence) / 2, n - 1)
            ci_low = mean - t_val * se
            ci_high = mean + t_val * se
        else:
            ci_low, ci_high = mean, mean

        rows.append({
            "metric": metric,
            "mean": mean,
            "std": std,
            "ci_low": ci_low,
            "ci_high": ci_high,
            "n": n
        })

    return pd.DataFrame(rows)


def compare_models(
    model_results: Dict[str, Dict[str, float]],
    baseline: str = "mlp"
) -> Dict[str, Dict]:
    """Compare all models against baseline."""
    if baseline not in model_results:
        raise ValueError(f"Baseline model '{baseline}' not in results")

    baseline_metrics = model_results[baseline]
    comparison = {}

    for model, metrics in model_results.items():
        if model == baseline:
            comparison[model] = {
                "relative_improvement": {"MAE": 0.0, "RMSE": 0.0},
                "absolute_difference": {k: 0.0 for k in baseline_metrics}
            }
            continue

        rel_improve = {}
        abs_diff = {}

        for metric in baseline_metrics:
            baseline_val = baseline_metrics[metric]
            model_val = metrics[metric]

            if baseline_val != 0:
                rel_improve[metric] = (baseline_val - model_val) / baseline_val * 100
            else:
                rel_improve[metric] = 0.0

            abs_diff[metric] = model_val - baseline_val

        comparison[model] = {
            "relative_improvement": rel_improve,
            "absolute_difference": abs_diff
        }

    return comparison


def significance_test(
    model_a_results: List[Dict[str, float]],
    model_b_results: List[Dict[str, float]],
    metric: str = "MAE"
) -> Dict[str, float]:
    """Perform statistical significance test between two model's results."""
    a_values = [r[metric] for r in model_a_results]
    b_values = [r[metric] for r in model_b_results]

    stat, p_val = wilcoxon_test(a_values, b_values)

    # Effect size (rank-biserial correlation)
    n = len(a_values)
    if n > 1:
        r = 1 - (2 * stat) / (n * (n - 1) * 2)  # Simplified
    else:
        r = 0.0

    return {
        "statistic": stat,
        "p_value": p_val,
        "effect_size": r,
        "significant": p_val < 0.05
    }


def disruption_analysis(
    normal_results: Dict[str, Dict[str, float]],
    disrupted_results: Dict[str, Dict[str, float]],
    severity: float,
    scenario: str
) -> pd.DataFrame:
    """Analyze model degradation under disruption."""
    rows = []

    for model in normal_results:
        if model not in disrupted_results:
            continue

        degradation = compute_degradation(
            disrupted_results[model],
            normal_results[model]
        )

        row = {
            "model": model,
            "scenario": scenario,
            "severity": severity,
            "degradation_mae": degradation.get("MAE", 0),
            "degradation_rmse": degradation.get("RMSE", 0),
            "degradation_mape": degradation.get("MAPE", 0)
        }
        rows.append(row)

    return pd.DataFrame(rows)


def create_results_table(
    seeds_results: Dict[str, List[Dict[str, float]]],
    disruption_results: Dict = None
) -> pd.DataFrame:
    """Create comprehensive results table."""
    rows = []

    for model, results_list in seeds_results.items():
        metric_names = results_list[0].keys() if results_list else []

        for metric in metric_names:
            values = [r[metric] for r in results_list]
            row = {
                "model": model,
                "metric": metric,
                "mean": np.mean(values),
                "std": np.std(values, ddof=1),
                "min": np.min(values),
                "max": np.max(values)
            }
            rows.append(row)

    return pd.DataFrame(rows)