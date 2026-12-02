#!/usr/bin/env python3
"""
Phase 2: PyTorch Geometric Graph + Temporal Windowing Builder for India Supply Chain.
Builds PyG Data objects [N, F] -> [N, H] from processed Indian demand & graph files.
"""

from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import torch
from torch_geometric.data import Data

from src.data.features import aggregate_node_demand, build_temporal_feature_tensor
from src.data.splits import TemporalSplits, make_temporal_windows, split_and_scale_temporal
from src.graph.builder import check_no_isolated_nodes


def build_symmetric_edge_tensors(
    edges_df: pd.DataFrame,
    node_to_idx: Dict[int, int],
) -> Tuple[torch.Tensor, torch.Tensor]:
    """
    Build symmetric edge_index [2, E] and normalized edge_attr [E, 3]
    (distance_km, lead_time_days, capacity_share).
    """
    src_col = "source_id" if "source_id" in edges_df.columns else "source"
    dst_col = "target_id" if "target_id" in edges_df.columns else "target"

    edge_map: Dict[Tuple[int, int], List[float]] = {}
    max_dist = float(edges_df["distance_km"].max()) if "distance_km" in edges_df.columns and len(edges_df) > 0 else 1.0
    max_lt = float(edges_df["lead_time_days"].max()) if "lead_time_days" in edges_df.columns and len(edges_df) > 0 else 1.0
    max_dist = max(max_dist, 1.0)
    max_lt = max(max_lt, 1.0)

    for _, row in edges_df.iterrows():
        s = node_to_idx.get(int(row[src_col]))
        t = node_to_idx.get(int(row[dst_col]))
        if s is None or t is None or s == t:
            continue
        attr = [
            float(row.get("distance_km", 100.0)) / max_dist,
            float(row.get("lead_time_days", 1.0)) / max_lt,
            float(row.get("capacity_share", 1.0)),
        ]
        edge_map[(s, t)] = attr
        if (t, s) not in edge_map:
            edge_map[(t, s)] = attr

    if not edge_map:
        return torch.empty((2, 0), dtype=torch.long), torch.empty((0, 3), dtype=torch.float)

    pairs = list(edge_map.keys())
    attrs = [edge_map[p] for p in pairs]
    edge_index = torch.tensor(pairs, dtype=torch.long).t().contiguous()
    edge_attr = torch.tensor(attrs, dtype=torch.float)
    return edge_index, edge_attr


def load_processed_india_data(data_dir: Path = Path("data/processed")) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load nodes, edges, and weekly demand from data/processed (Parquet or CSV)."""
    nodes_pq = data_dir / "india_nodes.parquet"
    edges_pq = data_dir / "india_edges.parquet"
    demand_pq = data_dir / "india_demand.parquet"

    if nodes_pq.exists() and edges_pq.exists() and demand_pq.exists():
        nodes_df = pd.read_parquet(nodes_pq)
        edges_df = pd.read_parquet(edges_pq)
        demand_df = pd.read_parquet(demand_pq)
        return nodes_df, edges_df, demand_df

    raw_dir = data_dir.parent / "raw"
    nodes_csv = raw_dir / "india_nodes.csv"
    edges_csv = raw_dir / "india_edges.csv"
    demand_raw_pq = raw_dir / "india_demand.parquet"
    if nodes_csv.exists() and edges_csv.exists() and demand_raw_pq.exists():
        return pd.read_csv(nodes_csv), pd.read_csv(edges_csv), pd.read_parquet(demand_raw_pq)

    raise FileNotFoundError(
        f"Processed India dataset not found in {data_dir}. Run `python scripts/download_data.py` first."
    )


def build_india_pyg_windows(
    data_dir: Path = Path("data/processed"),
    window_in: int = 12,
    horizon: int = 4,
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
) -> Dict:
    """
    Build chronological train/val/test PyG Data window lists for the India supply chain graph.

    Returns dict with:
      train_data, val_data, test_data (List[Data]),
      edge_index, edge_attr, nodes_df, edges_df, weekly_meta,
      demand_mat, splits (TemporalSplits), in_dim, horizon
    """
    nodes_df, edges_df, demand_df = load_processed_india_data(data_dir)

    # Validate India geographic bounds & node IDs
    assert len(nodes_df) > 0, "Empty nodes_df"
    assert ((nodes_df["lat"] >= 8.0) & (nodes_df["lat"] <= 37.0)).all(), "Latitude out of India bounds"
    assert ((nodes_df["lon"] >= 68.0) & (nodes_df["lon"] <= 97.0)).all(), "Longitude out of India bounds"

    node_ids = nodes_df["id"].astype(int).tolist()
    node_to_idx = {nid: i for i, nid in enumerate(node_ids)}
    edge_index, edge_attr = build_symmetric_edge_tensors(edges_df, node_to_idx)

    isolated = check_no_isolated_nodes(edge_index, len(nodes_df))
    assert len(isolated) == 0, f"Found {len(isolated)} isolated nodes: {isolated}"

    demand_mat, weekly_meta = aggregate_node_demand(demand_df, nodes_df, edges_df)
    features = build_temporal_feature_tensor(
        demand_mat=demand_mat,
        weekly_meta=weekly_meta,
        nodes_df=nodes_df,
        edges_df=edges_df,
        lag_weeks=window_in,
    )

    X, y = make_temporal_windows(features, demand_mat, window_in=window_in, horizon=horizon)
    splits: TemporalSplits = split_and_scale_temporal(X, y, train_ratio=train_ratio, val_ratio=val_ratio)

    def _to_pyg_list(X_arr: np.ndarray, y_arr: np.ndarray) -> List[Data]:
        items = []
        for i in range(X_arr.shape[0]):
            d = Data(
                x=torch.tensor(X_arr[i], dtype=torch.float),
                edge_index=edge_index,
                edge_attr=edge_attr,
                y=torch.tensor(y_arr[i], dtype=torch.float),
            )
            d.num_nodes = len(nodes_df)
            items.append(d)
        return items

    return {
        "train_data": _to_pyg_list(splits.X_train, splits.y_train),
        "val_data": _to_pyg_list(splits.X_val, splits.y_val),
        "test_data": _to_pyg_list(splits.X_test, splits.y_test),
        "edge_index": edge_index,
        "edge_attr": edge_attr,
        "nodes_df": nodes_df,
        "edges_df": edges_df,
        "weekly_meta": weekly_meta,
        "demand_mat": demand_mat,
        "splits": splits,
        "in_dim": int(X.shape[2]),
        "horizon": int(horizon),
    }

