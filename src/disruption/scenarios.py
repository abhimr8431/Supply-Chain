#!/usr/bin/env python3
"""
Disruption simulation scenarios for supply chain testing.
"""

import torch
import numpy as np
from typing import Dict, List, Optional, Tuple, Callable
from dataclasses import dataclass
from pathlib import Path
import yaml
import random

from torch_geometric.data import Data


@dataclass
class DisruptionConfig:
    """Configuration for a disruption scenario."""
    scenario_type: str
    severity: float
    affected_nodes: Optional[List[int]] = None
    start_week: int = 0
    duration_weeks: int = 4
    seed: int = 42


class DisruptionSimulator:
    """
    Simulates supply chain disruptions for robustness testing.
    Applied to the TEST period only - no retraining.
    """

    def __init__(self, config: Optional[dict] = None, seed: int = 42):
        self.seed = seed
        self.config = config or {}
        self.rng = np.random.RandomState(seed)

        self.scenario_types = {
            "factory_capacity": self._apply_factory_capacity,
            "supply_link": self._apply_supply_link,
            "demand_shock": self._apply_demand_shock,
            "combined": self._apply_combined
        }

    def simulate(
        self,
        data: Data,
        scenario: str,
        severity: float,
        affected_nodes: Optional[List[int]] = None
    ) -> Tuple[Data, Dict]:
        """
        Apply disruption to the graph data.

        Returns:
            Tuple of (modified_data, disruption_info)
        """
        # Set random state
        self.rng = np.random.RandomState(self.seed)

        if scenario not in self.scenario_types:
            raise ValueError(f"Unknown scenario: {scenario}. "
                             f"Available: {list(self.scenario_types.keys())}")

        # Clone data to avoid modifying original
        modified_data = Data(
            x=data.x.clone(),
            edge_index=data.edge_index.clone(),
            edge_attr=data.edge_attr.clone() if data.edge_attr is not None else None,
            y=data.y.clone() if hasattr(data, 'y') else None,
            num_nodes=data.num_nodes
        )

        # Create description
        description = {
            "scenario": scenario,
            "severity": severity,
            "affected_nodes": affected_nodes or [],
            "seed": self.seed
        }

        # Apply disruption
        self.scenario_types[scenario](
            modified_data, severity, affected_nodes, description
        )

        return modified_data, description

    def _apply_factory_capacity(
        self,
        data: Data,
        severity: float,
        affected_nodes: Optional[List[int]],
        description: Dict
    ) -> None:
        """
        Simulate factory capacity reduction.
        Affects demand predictions for products manufactured at that factory.
        """
        # Find factory nodes
        factory_mask = data.x[:, 1:2] == 2  # Assuming type one-hot: product=0, factory=1, supplier=2, market=3
        # Actually use node type information if available

        if affected_nodes:
            # Propagate effect to connected products
            factory_nodes = affected_nodes
        else:
            # Randomly select factories
            n_factories = int(data.x[:, 1:2].sum() if data.x.size(1) > 1 else data.num_nodes // 4)
            factory_nodes = self.rng.choice(
                range(data.num_nodes),
                size=max(1, n_factories),
                replace=False
            ).tolist()

        # Apply capacity reduction to affected nodes
        reduction_factor = 1.0 - severity

        # Modify node features (capacity attribute if present)
        if data.x.size(1) > 3:  # Has capacity/lead_time columns
            capacity_idx = 3  # After type one-hot
            if data.x.size(1) > capacity_idx:
                data.x[:, capacity_idx] *= reduction_factor

        description["affected_node_indices"] = factory_nodes
        description["capacity_reduction"] = severity

    def _apply_supply_link(
        self,
        data: Data,
        severity: float,
        affected_nodes: Optional[List[int]],
        description: Dict
    ) -> None:
        """
        Remove k% of supplier->factory edges.
        """
        if data.edge_attr is not None:
            n_edges = data.edge_attr.size(0)
        else:
            n_edges = data.edge_index.size(1)

        # Determine edges to remove (random selection)
        n_remove = max(1, int(n_edges * severity * 0.5))  # 50% since we make symmetric

        # Find supplier->factory edges (simplified: remove random edges)
        all_edge_indices = list(range(n_edges // 2))  # Only original edges (before making symmetric)
        edges_to_remove = self.rng.choice(
            all_edge_indices,
            size=min(n_remove, len(all_edge_indices)),
            replace=False
        )

        # Remove edges
        keep_mask = torch.ones(n_edges // 2, dtype=torch.bool)
        for idx in edges_to_remove:
            keep_mask[idx] = False

        # Apply symmetric mask
        keep_mask = torch.cat([keep_mask, keep_mask])
        data.edge_index = data.edge_index[:, keep_mask]

        if data.edge_attr is not None and data.edge_attr.size(0) == n_edges:
            data.edge_attr = data.edge_attr[keep_mask]

        description["edges_removed"] = len(edges_to_remove)
        description["total_edges_removed"] = n_edges - data.edge_index.size(1)

    def _apply_demand_shock(
        self,
        data: Data,
        severity: float,
        affected_nodes: Optional[List[int]],
        description: Dict
    ) -> None:
        """
        Apply demand spike or drop to selected products.
        Affects target values.
        """
        if not affected_nodes:
            # Randomly select products (nodes with lower IDs, assuming products = 1..n_products)
            n_products = min(50, data.num_nodes // 2)
            affected_nodes = self.rng.choice(
                range(n_products),
                size=max(1, int(n_products * 0.3)),
                replace=False
            ).tolist()

        if hasattr(data, 'y') and data.y is not None:
            # Modify target values
            multiplier = 1.0 + severity  # Spike
            for node_idx in affected_nodes:
                if node_idx < data.y.size(0):
                    if data.y.dim() == 1:
                        data.y[node_idx] *= multiplier
                    else:
                        data.y[node_idx] *= multiplier

        description["affected_node_indices"] = affected_nodes
        description["demand_multiplier"] = 1.0 + severity

    def _apply_combined(
        self,
        data: Data,
        severity: float,
        affected_nodes: Optional[List[int]],
        description: Dict
    ) -> None:
        """
        Apply both factory capacity reduction and demand shock.
        """
        self._apply_factory_capacity(data, severity, affected_nodes, description)
        self._apply_demand_shock(data, severity * 1.5, affected_nodes, description)
        description["scenario"] = "combined"

    def load_scenarios_from_config(self, config_path: Path) -> List[Dict]:
        """Load scenario definitions from YAML config."""
        if not config_path.exists():
            return []

        with open(config_path) as f:
            config = yaml.safe_load(f)

        scenarios = []
        for name, scenario_config in config.get('scenarios', {}).items():
            for sev in scenario_config.get('severities', [0.5]):
                scenarios.append({
                    "scenario": name,
                    "severity": sev,
                    "affected_nodes": scenario_config.get('affected_nodes')
                })

        return scenarios


def generate_disruption_grid(
    simulator: DisruptionSimulator,
    data: Data,
    scenarios: List[str] = None,
    severities: List[float] = None
) -> List[Tuple[Data, Dict]]:
    """
    Generate all disruption scenarios for evaluation.

    Returns list of (modified_data, description) tuples.
    """
    if scenarios is None:
        scenarios = ["factory_capacity", "supply_link", "demand_shock"]

    if severities is None:
        severities = [0.20, 0.40, 0.60, 0.80]

    results = []

    for scenario in scenarios:
        for severity in severities:
            modified_data, desc = simulator.simulate(
                data, scenario, severity, seed=42
            )
            results.append((modified_data, desc))

    return results


if __name__ == "__main__":
    # Test the disruption simulator
    import sys
    sys.path.append("src")

    from torch_geometric.data import Data

    # Create a simple test graph
    data = Data(
        x=torch.randn(10, 5),
        edge_index=torch.tensor([[0, 1, 2, 3, 4], [1, 2, 3, 4, 5]]),
        edge_attr=torch.ones(5, 1),
        num_nodes=10
    )

    simulator = DisruptionSimulator(seed=42)

    # Test each scenario
    for scenario in ["factory_capacity", "supply_link", "demand_shock"]:
        modified, desc = simulator.simulate(data, scenario, 0.4)
        print(f"{scenario}: {desc}")

    print("\nDisruption simulation test complete.")