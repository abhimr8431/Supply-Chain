#!/usr/bin/env python3
"""Tests for evaluation metrics."""

import pytest
import torch
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.evaluation.metrics import (
    mae, rmse, mape, smape, evaluate_model,
    compute_degradation, wilcoxon_test
)


class TestMetrics:
    """Tests for evaluation metrics."""

    def test_mae_identical(self):
        """MAE should be 0 for identical predictions."""
        y_true = torch.tensor([1.0, 2.0, 3.0])
        y_pred = torch.tensor([1.0, 2.0, 3.0])
        assert mae(y_true, y_pred) == pytest.approx(0.0)

    def test_mae_known_values(self):
        """MAE calculation for known values."""
        y_true = torch.tensor([1.0, 2.0, 3.0])
        y_pred = torch.tensor([2.0, 2.0, 2.0])
        assert mae(y_true, y_pred) == pytest.approx((1 + 0 + 1) / 3)

    def test_rmse_identical(self):
        """RMSE should be 0 for identical predictions."""
        y_true = torch.tensor([1.0, 2.0, 3.0])
        y_pred = torch.tensor([1.0, 2.0, 3.0])
        assert rmse(y_true, y_pred) == pytest.approx(0.0)

    def test_rmse_known_values(self):
        """RMSE calculation for known values."""
        y_true = torch.tensor([0.0, 0.0, 0.0])
        y_pred = torch.tensor([3.0, 4.0, 0.0])
        assert rmse(y_true, y_pred) == pytest.approx((25.0 / 3.0) ** 0.5)

    def test_mape_identical(self):
        """MAPE should be 0 for identical predictions."""
        y_true = torch.tensor([10.0, 20.0, 30.0])
        y_pred = torch.tensor([10.0, 20.0, 30.0])
        assert mape(y_true, y_pred) == pytest.approx(0.0)

    def test_smape_identical(self):
        """sMAPE should be 0 for identical predictions."""
        y_true = torch.tensor([10.0, 20.0, 30.0])
        y_pred = torch.tensor([10.0, 20.0, 30.0])
        assert smape(y_true, y_pred) == pytest.approx(0.0)

    def test_evaluate_model(self):
        """Test evaluate_model returns all metrics."""
        y_true = torch.tensor([1.0, 2.0, 3.0, 4.0])
        y_pred = torch.tensor([1.5, 1.8, 3.2, 3.5])

        metrics = evaluate_model(y_true, y_pred)

        assert "MAE" in metrics
        assert "RMSE" in metrics
        assert "MAPE" in metrics
        assert "sMAPE" in metrics
        assert all(v >= 0 for v in metrics.values())

    def test_compute_degradation(self):
        """Test degradation computation."""
        normal = {"MAE": 1.0, "RMSE": 2.0}
        disrupted = {"MAE": 2.0, "RMSE": 3.0}

        degradation = compute_degradation(disrupted, normal)

        assert degradation["MAE"] == pytest.approx(1.0)
        assert degradation["RMSE"] == pytest.approx(0.5)

    def test_wilcoxon_test(self):
        """Test Wilcoxon signed-rank test."""
        model_a = [1.0, 1.5, 2.0, 1.8, 1.2]
        model_b = [1.1, 1.4, 1.9, 1.7, 1.3]

        stat, p_value = wilcoxon_test(model_a, model_b)

        assert p_value >= 0.0
        assert p_value <= 1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])