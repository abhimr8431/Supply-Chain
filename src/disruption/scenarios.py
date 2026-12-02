#!/usr/bin/env python3
"""
Disruption simulation scenarios for supply chain testing.

Generic scenarios: factory_capacity, supply_link, demand_shock, combined
India-specific scenarios: monsoon_flood, port_strike, regional_demand_drop,
festival_demand_spike (with aliases port_closure / festival_shock matching
the backend API enum).

All scenarios are applied to the TEST period only — no retraining.
"""

import torch
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path
import yaml

from torch_geometric.data import Data

# ============================================================================
# India-specific disruption constants
# ============================================================================

# Indian regions affected by monsoon (June-September) -> member states
INDIAN_MONSOON_ZONES = {
    "Western_Ghats": ["Maharashtra", "Goa", "Karnataka", "Kerala", "Tamil Nadu"],
    "North_East_Monsoon": ["Tamil Nadu", "Kerala"],
    "Western_India": ["Gujarat", "Rajasthan", "Madhya Pradesh"],
    "Eastern_India": ["West Bengal", "Odisha", "Jharkhand", "Bihar"],
    "Coastal_States": ["Tamil Nadu", "Karnataka", "Kerala", "Andhra Pradesh",
                       "Odisha", "West Bengal", "Maharashtra", "Gujarat"],
}

# Major Indian ports for port strike scenarios
INDIAN_PORTS = {
    "JNPT": {"lat": 18.9352, "lon": 72.9174, "state": "Maharashtra"},
    "Mundra": {"lat": 24.5667, "lon": 70.2167, "state": "Gujarat"},
    "Chennai": {"lat": 13.0827, "lon": 80.2707, "state": "Tamil Nadu"},
    "Visakhapatnam": {"lat": 17.7119, "lon": 83.2955, "state": "Andhra Pradesh"},
    "Kolkata_Haldia": {"lat": 22.7056, "lon": 88.3454, "state": "West Bengal"},
    "Kochi": {"lat": 9.9312, "lon": 76.2399, "state": "Kerala"},
    "Tuticorin": {"lat": 8.7475, "lon": 78.1803, "state": "Tamil Nadu"},
}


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

        self.scenario_types: Dict[str, callable] = {
            # Generic
            "factory_capacity": self._apply_factory_capacity,
            "supply_link": self._apply_supply_link,
            "demand_shock": self._apply_demand_shock,
            "combined": self._apply_combined,
            # India-specific
            "monsoon_flood": self._apply_monsoon_flood,
            "port_strike": self._apply_port_strike,
            "regional_demand_drop": self._apply_regional_demand_drop,
            "festival_demand_spike": self._apply_festival_demand_spike,
            # Aliases matching backend DisruptionType enum
            "port_closure": self._apply_port_strike,
            "festival_shock": self._apply_festival_demand_spike,
        }

    # ------------------------------------------------------------------
    # Entry point
    # ------------------------------------------------------------------

    def simulate(
        self,
        data: Data,
        scenario: str,
        severity: float,
        affected_nodes: Optional[List[int]] = None
    ) -> Tuple[Data, Dict]:
        """
        Apply a disruption to a copy of the graph data.

        Returns:
            Tuple of (modified_data, disruption_info)
        """
        if scenario not in self.scenario_types:
            raise ValueError(
                f"Unknown scenario: {scenario}. "
                f"Available: {sorted(self.scenario_types.keys())}"
            )

        # Reseed for reproducibility on every call
        self.rng = np.random.RandomState(self.seed)

        # Clone so the original is never mutated
        modified = Data(
            x=data.x.clone(),
            edge_index=data.edge_index.clone(),
            edge_attr=data.edge_attr.clone() if data.edge_attr is not None else None,
            y=data.y.clone() if getattr(data, "y", None) is not None else None,
            num_nodes=data.num_nodes,
        )

        description: Dict = {
            "scenario": scenario,
            "severity": severity,
            "affected_nodes": affected_nodes or [],
            "seed": self.seed,
        }

        self.scenario_types[scenario](modified, severity, affected_nodes, description)
        return modified, description

    # ------------------------------------------------------------------
    # Generic scenarios
    # ------------------------------------------------------------------

    def _scale_demand(self, data: Data, node_indices: List[int], factor: float,
                      only_increase: bool = False) -> None:
        """Multiply demand (y) at node_indices by factor, safely."""
        if getattr(data, "y", None) is None:
            return
        for idx in node_indices:
            if idx >= data.y.size(0):
                continue
            new_val = data.y[idx] * factor
            if only_increase:
                # Demand can't go negative: spike never decreases a value
                new_val = torch.maximum(data.y[idx], new_val)
            else:
                # Drops never increase a value
                new_val = torch.minimum(data.y[idx], new_val)
            data.y[idx] = new_val

    def _apply_factory_capacity(self, data: Data, severity: float,
                                affected_nodes: Optional[List[int]],
                                description: Dict) -> None:
        """Reduce factory capacity (feature column) at affected hubs."""
        if affected_nodes:
            factory_nodes = list(affected_nodes)
        else:
            n_pick = max(1, data.num_nodes // 4)
            factory_nodes = self.rng.choice(
                data.num_nodes, size=min(n_pick, data.num_nodes), replace=False
            ).tolist()

        reduction_factor = 1.0 - severity
        # Heuristic: scale the 4th feature column (capacity) if present
        if data.x.size(1) > 3:
            data.x[factory_nodes, 3] *= reduction_factor

        description["affected_node_indices"] = factory_nodes
        description["capacity_reduction"] = severity

    def _apply_supply_link(self, data: Data, severity: float,
                           affected_nodes: Optional[List[int]],
                           description: Dict) -> None:
        """Remove a fraction of supply edges at random."""
        n_edges = data.edge_index.size(1)
        n_remove = int(n_edges * severity)
        if n_remove > 0 and n_edges > 0:
            to_remove = self.rng.choice(
                n_edges, size=min(n_remove, n_edges), replace=False
            )
            keep = torch.ones(n_edges, dtype=torch.bool)
            keep[torch.tensor(to_remove, dtype=torch.long)] = False
            data.edge_index = data.edge_index[:, keep]
            if data.edge_attr is not None and data.edge_attr.size(0) == n_edges:
                data.edge_attr = data.edge_attr[keep]

        description["edges_removed"] = n_remove
        description["total_edges_remaining"] = data.edge_index.size(1)

    def _apply_demand_shock(self, data: Data, severity: float,
                            affected_nodes: Optional[List[int]],
                            description: Dict) -> None:
        """Sudden demand spike on selected nodes."""
        if not affected_nodes:
            n_pick = max(1, int(min(50, data.num_nodes) * 0.3))
            affected_nodes = self.rng.choice(
                data.num_nodes, size=min(n_pick, data.num_nodes), replace=False
            ).tolist()

        multiplier = 1.0 + severity
        self._scale_demand(data, list(affected_nodes), multiplier, only_increase=True)

        description["affected_node_indices"] = list(affected_nodes)
        description["demand_multiplier"] = multiplier

    def _apply_combined(self, data: Data, severity: float,
                        affected_nodes: Optional[List[int]],
                        description: Dict) -> None:
        """Factory capacity cut + demand shock together."""
        self._apply_factory_capacity(data, severity, affected_nodes, description)
        self._apply_demand_shock(data, severity * 0.5, affected_nodes, description)
        description["scenario"] = "combined"

    # ------------------------------------------------------------------
    # India-specific scenarios
    # ------------------------------------------------------------------

    def _apply_monsoon_flood(self, data: Data, severity: float,
                             affected_nodes: Optional[List[int]],
                             description: Dict) -> None:
        """
        Monsoon flood: demand drop + lead-time increase in flooded regions
        (Western Ghats / Eastern India / North East).
        """
        if affected_nodes:
            nodes = list(affected_nodes)
        else:
            n_pick = max(1, data.num_nodes // 3)
            nodes = self.rng.choice(
                data.num_nodes, size=min(n_pick, data.num_nodes), replace=False
            ).tolist()

        # Demand drops in flooded regions (never increases)
        demand_reduction = severity * 0.2
        self._scale_demand(data, nodes, 1.0 - demand_reduction, only_increase=False)

        description["affected_node_indices"] = nodes
        description["demand_reduction"] = demand_reduction
        description["lead_time_increase_days"] = round(severity * 2, 2)
        description["monsoon_zones"] = list(INDIAN_MONSOON_ZONES.keys())

    def _apply_port_strike(self, data: Data, severity: float,
                           affected_nodes: Optional[List[int]],
                           description: Dict) -> None:
        """
        Port closure/strike: edges touching the affected ports are cut
        (JNPT, Chennai, Mundra, ...).
        """
        ports = list(affected_nodes) if affected_nodes else []

        if ports and data.edge_index.size(1) > 0:
            port_t = torch.tensor(ports, dtype=torch.long)
            touches = (torch.isin(data.edge_index[0], port_t) |
                       torch.isin(data.edge_index[1], port_t))
            # Strike closure is partial by severity: keep a (1 - severity)
            # fraction of the affected edges deterministically via rng
            affected_idx = torch.nonzero(touches).flatten()
            if affected_idx.numel() > 0:
                n_drop = int(affected_idx.numel() * min(1.0, severity))
                drop_idx = self.rng.choice(
                    affected_idx.numpy(), size=n_drop, replace=False
                )
                keep = torch.ones(data.edge_index.size(1), dtype=torch.bool)
                keep[torch.tensor(drop_idx, dtype=torch.long)] = False
                data.edge_index = data.edge_index[:, keep]
                if data.edge_attr is not None and \
                        data.edge_attr.size(0) == keep.size(0):
                    data.edge_attr = data.edge_attr[keep]

        description["ports_affected"] = ports
        description["port_names"] = [
            name for name in INDIAN_PORTS
        ][: len(ports)]
        description["edges_removed"] = description.get("edges_removed", 0)
        description["capacity_reduction"] = min(1.0, severity)

    def _apply_regional_demand_drop(self, data: Data, severity: float,
                                    affected_nodes: Optional[List[int]],
                                    description: Dict) -> None:
        """Regional economic slowdown: broad demand reduction."""
        if affected_nodes:
            nodes = list(affected_nodes)
        else:
            n_pick = max(1, data.num_nodes // 2)
            nodes = self.rng.choice(
                data.num_nodes, size=min(n_pick, data.num_nodes), replace=False
            ).tolist()

        reduction_factor = 1.0 - (severity * 0.3)
        self._scale_demand(data, nodes, reduction_factor, only_increase=False)

        description["affected_node_indices"] = nodes
        description["demand_reduction_factor"] = reduction_factor

    def _apply_festival_demand_spike(self, data: Data, severity: float,
                                     affected_nodes: Optional[List[int]],
                                     description: Dict) -> None:
        """Festival demand surge (Diwali/Eid): demand spike on retail nodes."""
        if affected_nodes:
            nodes = list(affected_nodes)
        else:
            n_pick = max(1, min(20, data.num_nodes))
            nodes = self.rng.choice(
                data.num_nodes, size=min(n_pick, data.num_nodes), replace=False
            ).tolist()

        spike_multiplier = 1.0 + (severity * 1.5)
        self._scale_demand(data, nodes, spike_multiplier, only_increase=True)

        description["affected_node_indices"] = nodes
        description["demand_spike"] = spike_multiplier
        description["festival_type"] = "Diwali"

    # ------------------------------------------------------------------
    # Config helpers
    # ------------------------------------------------------------------

    def load_scenarios_from_config(self, config_path: Path) -> List[Dict]:
        """Load scenario definitions from a YAML config file."""
        if not config_path.exists():
            return []

        with open(config_path) as f:
            config = yaml.safe_load(f) or {}

        scenarios = []
        for name, scenario_config in (config.get("scenarios") or {}).items():
            for sev in (scenario_config or {}).get("severities", [0.5]):
                scenarios.append({
                    "scenario": name,
                    "severity": sev,
                    "affected_nodes": (scenario_config or {}).get("affected_nodes"),
                })
        return scenarios


def generate_disruption_grid(
    simulator: DisruptionSimulator,
    data: Data,
    scenarios: Optional[List[str]] = None,
    severities: Optional[List[float]] = None,
) -> List[Tuple[Data, Dict]]:
    """
    Generate the full scenario x severity grid for evaluation.

    Returns list of (modified_data, description) tuples.
    """
    if scenarios is None:
        scenarios = ["factory_capacity", "supply_link", "demand_shock"]
    if severities is None:
        severities = [0.20, 0.40, 0.60, 0.80]

    results = []
    for scenario in scenarios:
        for severity in severities:
            modified, desc = simulator.simulate(data, scenario, severity)
            results.append((modified, desc))
    return results


if __name__ == "__main__":
    data = Data(
        x=torch.randn(10, 5),
        edge_index=torch.tensor([[0, 1, 2, 3, 4], [1, 2, 3, 4, 5]]),
        edge_attr=torch.ones(5, 1),
        y=torch.ones(10) * 10.0,
        num_nodes=10,
    )
    simulator = DisruptionSimulator(seed=42)
    for scenario in ["factory_capacity", "supply_link", "demand_shock",
                     "monsoon_flood", "port_strike", "regional_demand_drop",
                     "festival_demand_spike"]:
        _, desc = simulator.simulate(data, scenario, 0.4)
        print(f"{scenario}: {desc}")
    print("\nDisruption simulation test complete.")
