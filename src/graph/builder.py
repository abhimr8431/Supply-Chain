#!/usr/bin/env python3
"""
Graph construction for PyTorch Geometric.
Builds Data objects from nodes.csv and edges.csv.
"""

import pandas as pd
import torch
from torch_geometric.data import Data
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


def load_graph(nodes_path: Path, edges_path: Path) -> Tuple[Data, Dict]:
    """
    Load nodes and edges from CSV files and build a PyG Data object.

    Args:
        nodes_path: Path to nodes.csv
        edges_path: Path to edges.csv

    Returns:
        Tuple of (PyG Data object, node metadata dict)
    """
    logger.info(f"Loading graph from {nodes_path} and {edges_path}")

    # Load nodes
    nodes_df = pd.read_csv(nodes_path)
    logger.info(f"Loaded {len(nodes_df)} nodes")

    # Load edges
    edges_df = pd.read_csv(edges_path)
    logger.info(f"Loaded {len(edges_df)} edges")

    # Build node index mapping (for non-sequential IDs)
    node_ids = nodes_df['id'].tolist()
    node_to_idx = {nid: i for i, nid in enumerate(node_ids)}

    # Node features - type one-hot + numeric attributes
    x = build_node_features(nodes_df, node_to_idx)

    # Edge index (make symmetric)
    edge_index = build_edge_index(edges_df, node_to_idx)

    # Edge attributes
    edge_attr = build_edge_attr(edges_df)

    data = Data(x=x, edge_index=edge_index, edge_attr=edge_attr)
    data.num_nodes = len(nodes_df)

    # Store metadata
    metadata = {
        "node_ids": node_ids,
        "node_to_idx": node_to_idx,
        "node_df": nodes_df,
        "n_nodes": len(nodes_df),
        "n_edges": edge_index.size(1),
        "edge_df": edges_df
    }

    return data, metadata


def build_node_features(nodes_df: pd.DataFrame, node_to_idx: Dict) -> torch.Tensor:
    """Build node feature matrix."""
    n = len(nodes_df)

    # Type one-hot encoding
    types = nodes_df['type'].unique()
    type_to_idx = {t: i for i, t in enumerate(sorted(types))}
    n_types = len(type_to_idx)

    # Initialize features
    features = []

    # Type one-hot
    type_onehot = torch.zeros(n, n_types)
    for i, t in enumerate(nodes_df['type']):
        type_onehot[i, type_to_idx[t]] = 1.0

    features.append(type_onehot)

    # Numeric attributes
    for col in ['capacity', 'lead_time']:
        if col in nodes_df.columns:
            values = nodes_df[col].fillna(0).values.astype(float)
            features.append(torch.tensor(values, dtype=torch.float).unsqueeze(1))

    x = torch.cat(features, dim=1)
    return x


def build_edge_index(edges_df: pd.DataFrame, node_to_idx: Dict) -> torch.Tensor:
    """Build edge index tensor, make symmetric."""
    sources = []
    targets = []

    for _, row in edges_df.iterrows():
        s = row['source']
        t = row['target']

        if s not in node_to_idx or t not in node_to_idx:
            logger.warning(f"Skipping edge {s}->{t}: node not found")
            continue

        sources.append(node_to_idx[s])
        targets.append(node_to_idx[t])

    edge_index = torch.tensor([sources, targets], dtype=torch.long)

    # Make symmetric (add reverse edges)
    if edge_index.size(1) > 0:
        reverse_edge_index = torch.stack([edge_index[1], edge_index[0]], dim=0)
        edge_index = torch.cat([edge_index, reverse_edge_index], dim=1)
        # Remove duplicates
        edge_index = torch.unique(edge_index, dim=1)

    return edge_index


def build_edge_attr(edges_df: pd.DataFrame) -> torch.Tensor:
    """Build edge attribute tensor."""
    if 'weight' in edges_df.columns:
        weights = edges_df['weight'].values.astype(float)
        edge_attr = torch.tensor(weights, dtype=torch.float)
        # Duplicate for symmetric edges
        edge_attr = torch.cat([edge_attr, edge_attr], dim=0)
        return edge_attr.unsqueeze(1)
    else:
        # Default weight of 1.0
        return torch.ones(1, 1)


def check_no_isolated_nodes(edge_index: torch.Tensor, num_nodes: int) -> List[int]:
    """Check for isolated nodes (nodes with no edges)."""
    if edge_index.size(1) == 0:
        return list(range(num_nodes))

    connected_nodes = torch.unique(edge_index)
    all_nodes = torch.arange(num_nodes)
    isolated = torch.tensor([n for n in all_nodes if n not in connected_nodes])
    return isolated.tolist()


def validate_graph(data: Data, num_nodes: int) -> bool:
    """Validate graph construction."""
    assert data.num_nodes == num_nodes, f"Node count mismatch: {data.num_nodes} vs {num_nodes}"
    assert data.x.size(0) == num_nodes, f"Feature matrix row count mismatch"
    assert data.edge_index.size(0) == 2, f"Edge index should have 2 rows"

    # Check no isolated nodes
    isolated = check_no_isolated_nodes(data.edge_index, num_nodes)
    if isolated:
        print(f"WARNING: {len(isolated)} isolated nodes found")

    # Check edge index range
    if data.edge_index.size(1) > 0:
        assert data.edge_index.max() < num_nodes, "Edge index out of bounds"

    return True


def build_graph_from_metadata(
    nodes_path: Path,
    edges_path: Path
) -> Tuple[Data, Dict]:
    """Complete graph building pipeline."""
    data, metadata = load_graph(nodes_path, edges_path)

    # Validate
    validate_graph(data, metadata["n_nodes"])

    # Check isolated nodes
    isolated = check_no_isolated_nodes(data.edge_index, data.num_nodes)
    if isolated:
        print(f"WARNING: {len(isolated)} isolated nodes found in graph")

    return data, metadata