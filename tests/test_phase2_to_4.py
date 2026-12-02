#!/usr/bin/env python3
"""
Tests for Phase 2 (PyG windowing), Phase 3 (MLP/GCN/GAT interface),
and Phase 4 (no-random-target check & temporal training).
"""

import sys
from pathlib import Path

import pytest
import torch

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.graph.pyg_india import build_india_pyg_windows
from src.models.registry import get_model


class TestPhase2PyGWindowing:
    """Tests for PyG graph + temporal windowing on India data."""

    def test_pyg_windows_structure_and_symmetry(self):
        bundle = build_india_pyg_windows(
            data_dir=PROJECT_ROOT / "data" / "processed",
            window_in=12,
            horizon=4,
        )
        train_data = bundle["train_data"]
        val_data = bundle["val_data"]
        test_data = bundle["test_data"]

        assert len(train_data) > 0 and len(val_data) > 0 and len(test_data) > 0
        sample = train_data[0]
        n_nodes = len(bundle["nodes_df"])
        assert sample.x.shape == (n_nodes, bundle["in_dim"])
        assert sample.y.shape == (n_nodes, 4)
        assert sample.edge_index.dim() == 2 and sample.edge_index.size(0) == 2

        # Check edge_index symmetry
        edges = set(zip(sample.edge_index[0].tolist(), sample.edge_index[1].tolist()))
        for u, v in list(edges)[:50]:
            assert (v, u) in edges, f"Missing reverse edge ({v}, {u})"

    def test_targets_are_real_sliding_windows_not_random(self):
        """Fail if targets are random noise instead of real sliding weekly windows."""
        train_src = (PROJECT_ROOT / "src" / "training" / "train.py").read_text(encoding="utf-8")
        assert "torch.randn" not in train_src, "train.py must NOT use torch.randn placeholder targets"

        bundle = build_india_pyg_windows(
            data_dir=PROJECT_ROOT / "data" / "processed",
            window_in=12,
            horizon=4,
        )
        y0 = bundle["train_data"][0].y
        y1 = bundle["train_data"][1].y
        # Consecutive windows overlap on weeks t+2..t+4
        assert torch.allclose(y0[:, 1:], y1[:, :-1], atol=1e-4), (
            "Consecutive window targets must overlap deterministically (not random)"
        )


class TestPhase3Models:
    """Tests for MLP, GCN, GAT shared forward interface and attention weights."""

    @pytest.mark.parametrize("model_name", ["mlp", "gcn", "gat"])
    def test_shared_forward_interface_2d_and_3d(self, model_name):
        in_dim, out_dim, n_nodes = 28, 4, 20
        model = get_model(model_name, in_dim=in_dim, out_dim=out_dim)
        x_2d = torch.randn(n_nodes, in_dim)
        x_3d = torch.randn(2, n_nodes, in_dim)
        edge_index = torch.tensor([[0, 1, 2, 1], [1, 2, 0, 0]], dtype=torch.long)
        edge_attr = torch.ones(edge_index.size(1), 3)

        out_2d = model(x_2d, edge_index, edge_attr)
        out_3d = model(x_3d, edge_index, edge_attr)

        assert out_2d.shape == (n_nodes, out_dim)
        assert out_3d.shape == (2, n_nodes, out_dim)

    def test_gat_returns_attention_weights(self):
        model = get_model("gat", in_dim=28, out_dim=4)
        x = torch.randn(10, 28)
        edge_index = torch.tensor([[0, 1, 2, 1], [1, 2, 0, 0]], dtype=torch.long)
        out, attn = model(x, edge_index, return_attention_weights=True)
        assert out.shape == (10, 4)
        att_ei, alpha = attn
        assert att_ei.size(0) == 2
        assert alpha.size(0) == att_ei.size(1)

    def test_comparable_parameter_counts(self):
        in_dim, out_dim = 28, 4
        counts = {
            name: get_model(name, in_dim=in_dim, out_dim=out_dim).count_parameters()
            for name in ("mlp", "gcn", "gat")
        }
        assert min(counts.values()) > 5_000
        assert max(counts.values()) / min(counts.values()) < 4.0

