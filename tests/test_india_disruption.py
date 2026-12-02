#!/usr/bin/env python3
"""
Tests for India-specific disruption scenarios (TDD — written before impl).
Scenarios: monsoon_flood, port_strike, regional_demand_drop, festival_demand_spike.
"""

import pytest
import torch
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from src.disruption.scenarios import DisruptionSimulator
from torch_geometric.data import Data

class TestIndiaDisruptionScenarios:
    @pytest.fixture
    def sample_data(self):
        ei = torch.randint(0, 20, (2, 40))
        return Data(
            x=torch.rand(20, 5),
            edge_index=ei,
            edge_attr=torch.ones(40, 1),
            y=torch.ones(20) * 10.0,
            num_nodes=20,
        )

    @pytest.fixture
    def simulator(self):
        return DisruptionSimulator(seed=42)

    # --- scenario registration ---

    def test_monsoon_flood_registered(self, simulator):
        assert "monsoon_flood" in simulator.scenario_types

    def test_port_strike_registered(self, simulator):
        assert "port_strike" in simulator.scenario_types

    def test_regional_demand_drop_registered(self, simulator):
        assert "regional_demand_drop" in simulator.scenario_types

    def test_festival_spike_registered(self, simulator):
        assert "festival_demand_spike" in simulator.scenario_types

    # --- monsoon_flood ---

    def test_monsoon_flood_reduces_demand(self, sample_data, simulator):
        modified, desc = simulator.simulate(sample_data, "monsoon_flood", 0.3)
        assert desc["scenario"] == "monsoon_flood"
        assert modified.y.max() <= sample_data.y.max() + 1e-6, (
            "Monsoon flood must reduce (not increase) demand"
        )

    def test_monsoon_flood_reproducible(self, simulator):
        data = Data(x=torch.rand(10, 3), edge_index=torch.tensor([[0, 1], [1, 0]]),
                    y=torch.ones(10) * 5.0, num_nodes=10)
        m1, _ = simulator.simulate(data, "monsoon_flood", 0.3)
        m2, _ = simulator.simulate(data, "monsoon_flood", 0.3)
        assert torch.allclose(m1.y, m2.y)

    # --- port_strike ---

    def test_port_strike_reduces_edges(self, sample_data, simulator):
        original_edges = sample_data.edge_index.size(1)
        modified, desc = simulator.simulate(
            sample_data, "port_strike", 0.5, affected_nodes=[1, 2]
        )
        assert modified.edge_index.size(1) <= original_edges
        assert "ports_affected" in desc

    # --- regional_demand_drop ---

    def test_regional_demand_drop_reduces_demand(self, sample_data, simulator):
        modified, desc = simulator.simulate(
            sample_data, "regional_demand_drop", 0.4, affected_nodes=list(range(10))
        )
        assert desc["scenario"] == "regional_demand_drop"
        assert modified.y[:10].mean() < sample_data.y[:10].mean()

    # --- festival_demand_spike ---

    def test_festival_spike_increases_demand(self, sample_data, simulator):
        modified, desc = simulator.simulate(
            sample_data, "festival_demand_spike", 0.5, affected_nodes=list(range(5))
        )
        assert desc["demand_spike"] > 1.0
        assert modified.y[:5].mean() > sample_data.y[:5].mean()

    # --- generic sanity ---

    def test_invalid_scenario_raises(self, sample_data, simulator):
        with pytest.raises(ValueError):
            simulator.simulate(sample_data, "nonexistent_scenario", 0.5)

    def test_original_data_not_mutated(self, sample_data, simulator):
        y_before = sample_data.y.clone()
        simulator.simulate(sample_data, "monsoon_flood", 0.5)
        assert torch.allclose(sample_data.y, y_before), "Original data was mutated"

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
