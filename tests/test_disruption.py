#!/usr/bin/env python3
"""Tests for disruption scenarios."""

import pytest
import torch
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.disruption.scenarios import DisruptionSimulator, DisruptionConfig
from torch_geometric.data import Data


class TestDisruptionSimulator:
    """Tests for disruption simulation."""

    @pytest.fixture
    def sample_data(self):
        """Create a simple test graph."""
        return Data(
            x=torch.randn(20, 5),
            edge_index=torch.tensor([[0, 1, 2, 3, 4, 5], [1, 2, 3, 4, 5, 6]]),
            edge_attr=torch.ones(6, 1),
            num_nodes=20
        )

    @pytest.fixture
    def simulator(self):
        return DisruptionSimulator(seed=42)

    def test_factory_capacity_reduction(self, sample_data, simulator):
        """Test factory capacity reduction modifies data."""
        modified, desc = simulator.simulate(
            sample_data, "factory_capacity", 0.5
        )

        assert "scenario" in desc
        assert desc["scenario"] == "factory_capacity"
        assert desc["severity"] == 0.5

    def test_supply_link_removal(self, sample_data, simulator):
        """Test supply link removal reduces edges."""
        original_edge_count = sample_data.edge_index.size(1)

        modified, desc = simulator.simulate(
            sample_data, "supply_link", 0.3
        )

        assert "edges_removed" in desc
        assert modified.edge_index.size(1) <= original_edge_count

    def test_demand_shock(self, sample_data, simulator):
        """Test demand shock modifies targets."""
        sample_data.y = torch.randn(20)

        modified, desc = simulator.simulate(
            sample_data, "demand_shock", 0.5, affected_nodes=[0, 1]
        )

        assert "demand_multiplier" in desc
        assert torch.all(modified.y >= sample_data.y)  # Shock increases demand

    def test_combined_scenario(self, sample_data, simulator):
        """Test combined scenario applies multiple disruptions."""
        modified, desc = simulator.simulate(
            sample_data, "combined", 0.4
        )

        assert desc["scenario"] == "combined"

    def test_invalid_scenario_raises(self, sample_data, simulator):
        """Test that invalid scenario raises error."""
        with pytest.raises(ValueError):
            simulator.simulate(sample_data, "invalid_scenario", 0.5)

    def test_reproducibility(self, simulator):
        """Test that same seed produces same results."""
        data = Data(
            x=torch.randn(10, 3),
            edge_index=torch.tensor([[0, 1, 2], [1, 2, 0]]),
            num_nodes=10
        )

        modified1, _ = simulator.simulate(data, "factory_capacity", 0.3)
        modified2, _ = simulator.simulate(data, "factory_capacity", 0.3)

        assert torch.allclose(modified1.x, modified2.x)

    def test_severity_range(self, sample_data, simulator):
        """Test edge cases for severity values."""
        # Severity 0 should not change much
        _, desc0 = simulator.simulate(sample_data, "supply_link", 0.0)

        # Severity 1.0 should remove all edges (conceptually)
        _, desc1 = simulator.simulate(sample_data, "supply_link", 1.0)

        assert desc0["severity"] == 0.0
        assert desc1["severity"] == 1.0


class TestDisruptionConfig:
    """Tests for disruption configuration."""

    def test_config_dataclass(self):
        """Test DisruptionConfig dataclass creation."""
        config = DisruptionConfig(
            scenario_type="factory_capacity",
            severity=0.5,
            affected_nodes=[1, 2, 3],
            seed=123
        )

        assert config.severity == 0.5
        assert config.affected_nodes == [1, 2, 3]
        assert config.seed == 123


if __name__ == "__main__":
    pytest.main([__file__, "-v"])