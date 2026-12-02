#!/usr/bin/env python3
"""Tests for graph construction."""

import pytest
import pandas as pd
import torch
from pathlib import Path
import tempfile
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.graph.builder import (
    load_graph, build_node_features, build_edge_index, build_edge_attr,
    check_no_isolated_nodes, validate_graph
)


class TestGraphBuilder:
    """Tests for graph construction from nodes/edges CSVs."""

    @pytest.fixture
    def temp_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def sample_nodes(self):
        return pd.DataFrame({
            'id': [1, 2, 3, 101, 102, 201],
            'type': ['product', 'product', 'product', 'factory', 'factory', 'supplier'],
            'capacity': [100, 150, 200, 500, 600, 300],
            'lead_time': [2, 3, 4, 5, 6, 7]
        })

    @pytest.fixture
    def sample_edges(self):
        return pd.DataFrame({
            'source': [1, 2, 3, 1, 101, 2, 201],
            'target': [2, 3, 1, 101, 102, 101, 101],
            'weight': [1.0, 0.5, 0.8, 0.5, 0.7, 0.3, 0.9],
            'relationship': ['co_occurrence', 'same_category', 'co_occurrence', 'manufactures', 'supplies', 'manufactures', 'supplies']
        })

    def test_build_node_features_shape(self, sample_nodes):
        """Test node feature matrix has correct shape."""
        node_to_idx = {nid: i for i, nid in enumerate(sample_nodes['id'].tolist())}
        x = build_node_features(sample_nodes, node_to_idx)

        assert x.shape[0] == len(sample_nodes)
        assert x.shape[1] > 0

    def test_build_edge_index_shape(self, sample_edges, sample_nodes):
        """Test edge index tensor has correct shape."""
        node_to_idx = {nid: i for i, nid in enumerate(sample_nodes['id'].tolist())}
        edge_index = build_edge_index(sample_edges, node_to_idx)

        assert edge_index.dim() == 2
        assert edge_index.shape[0] == 2
        # Should be symmetric (duplicate edges)
        assert edge_index.shape[1] >= sample_edges.shape[0]

    def test_build_edge_attr_shape(self, sample_edges):
        """Test edge attributes have correct shape."""
        edge_attr = build_edge_attr(sample_edges)

        assert edge_attr.dim() == 2
        assert edge_attr.shape[1] == 1  # Single weight

    def test_build_edge_index_no_self_loops_automatically(self, sample_edges, sample_nodes):
        """Test that self-loops are not added automatically."""
        node_to_idx = {nid: i for i, nid in enumerate(sample_nodes['id'].tolist())}
        edge_index = build_edge_index(sample_edges, node_to_idx)

        # Check no self-loops in original data
        # (symmetrization may add reverse edges, but not self-loops)
        for i in range(edge_index.shape[1]):
            assert edge_index[0, i] != edge_index[1, i]

    def test_load_graph_integration(self, temp_dir, sample_nodes, sample_edges):
        """Test full graph loading pipeline."""
        nodes_path = temp_dir / "nodes.csv"
        edges_path = temp_dir / "edges.csv"

        sample_nodes.to_csv(nodes_path, index=False)
        sample_edges.to_csv(edges_path, index=False)

        data, metadata = load_graph(nodes_path, edges_path)

        assert data.num_nodes == len(sample_nodes)
        assert metadata['n_nodes'] == len(sample_nodes)
        assert metadata['n_edges'] == data.edge_index.size(1)

    def test_validate_graph(self, temp_dir, sample_nodes, sample_edges):
        """Test graph validation."""
        nodes_path = temp_dir / "nodes.csv"
        edges_path = temp_dir / "edges.csv"

        sample_nodes.to_csv(nodes_path, index=False)
        sample_edges.to_csv(edges_path, index=False)

        data, metadata = load_graph(nodes_path, edges_path)
        is_valid = validate_graph(data, metadata['n_nodes'])

        assert is_valid is True

    def test_check_isolated_nodes_no_isolation(self, sample_edges, sample_nodes):
        """Test that all nodes are connected in sample data."""
        node_to_idx = {nid: i for i, nid in enumerate(sample_nodes['id'].tolist())}
        edge_index = build_edge_index(sample_edges, node_to_idx)

        isolated = check_no_isolated_nodes(edge_index, len(sample_nodes))

        # In this sample, all nodes should be connected
        assert len(isolated) == 0

    def test_node_feature_encoding(self, sample_nodes):
        """Test that node types are properly encoded in features."""
        node_to_idx = {nid: i for i, nid in enumerate(sample_nodes['id'].tolist())}
        x = build_node_features(sample_nodes, node_to_idx)

        # First 3 columns should be one-hot for 3 types (factory, product, supplier)
        # Each row should sum to 1 for the type portion
        type_portion = x[:, :3]
        assert torch.allclose(type_portion.sum(dim=1), torch.ones(len(sample_nodes)))


if __name__ == "__main__":
    pytest.main([__file__, "-v"])