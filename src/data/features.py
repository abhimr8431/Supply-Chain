#!/usr/bin/env python3
"""
Feature engineering for the Indian supply chain graph time series.
Builds node-level weekly demand matrix [T, N] and rich feature tensors [T, N, F]
without temporal leakage.
"""

from typing import Dict, Tuple

import networkx as nx
import numpy as np
import pandas as pd


def aggregate_node_demand(
    demand_df: pd.DataFrame,
    nodes_df: pd.DataFrame,
    edges_df: pd.DataFrame,
) -> Tuple[np.ndarray, pd.DataFrame]:
    """
    Aggregate weekly product-market demand into a node-level matrix [T, N].
    Non-market nodes (warehouses, factories, ports, suppliers) receive downstream
    propagated demand signals proportional to incoming/outgoing edge capacity_share.

    Returns:
        demand_matrix: [T, N] float32 array ordered by week (1..T) and nodes_df['id']
        weekly_meta: DataFrame indexed by week with date, festival_flag
    """
    node_ids = nodes_df["id"].tolist()
    node_to_idx = {int(nid): i for i, nid in enumerate(node_ids)}
    n_nodes = len(node_ids)

    weeks = sorted(demand_df["week"].unique())
    n_weeks = len(weeks)
    week_to_idx = {int(w): i for i, w in enumerate(weeks)}

    # Pivot market demand: sum across products per (week, market_id)
    mkt_weekly = demand_df.groupby(["week", "market_id"], as_index=False)["demand_qty"].sum()
    demand_mat = np.zeros((n_weeks, n_nodes), dtype=np.float32)

    for _, row in mkt_weekly.iterrows():
        w_idx = week_to_idx[int(row["week"])]
        n_idx = node_to_idx.get(int(row["market_id"]))
        if n_idx is not None:
            demand_mat[w_idx, n_idx] = float(row["demand_qty"])

    # Propagate market demand upstream to warehouses -> factories -> suppliers & ports
    # so every supply chain node has meaningful weekly load targets.
    upstream_adj = np.zeros((n_nodes, n_nodes), dtype=np.float32)
    for _, e in edges_df.iterrows():
        src = node_to_idx.get(int(e["source_id"]))
        dst = node_to_idx.get(int(e["target_id"]))
        if src is not None and dst is not None:
            cap = float(e.get("capacity_share", 1.0))
            upstream_adj[src, dst] += cap

    # Normalize rows for non-market nodes
    node_types = nodes_df["type"].tolist()
    for _ in range(3):  # 3 hops: market -> warehouse -> factory -> supplier
        for i, ntype in enumerate(node_types):
            if ntype != "market":
                row_sum = upstream_adj[i].sum()
                if row_sum > 0:
                    demand_mat[:, i] = (demand_mat @ (upstream_adj[i] / row_sum))

    weekly_meta = (
        demand_df.groupby("week", as_index=False)
        .agg({
            "date": "first",
            "festival_flag": "max",
            "marketing_spend_index": "mean",
            "discount_pct": "mean",
        })
        .sort_values("week")
        .reset_index(drop=True)
    )
    return demand_mat, weekly_meta


def compute_graph_topology_features(
    nodes_df: pd.DataFrame,
    edges_df: pd.DataFrame,
) -> np.ndarray:
    """
    Compute static node features [N, F_static]:
    - node type one-hot (5)
    - normalized lat, lon (2)
    - log1p population (1)
    - degree centrality, betweenness centrality, avg lead time (3)
    """
    n_nodes = len(nodes_df)
    node_ids = nodes_df["id"].tolist()
    node_to_idx = {int(nid): i for i, nid in enumerate(node_ids)}

    types = sorted(nodes_df["type"].unique())
    type_to_idx = {t: i for i, t in enumerate(types)}
    type_onehot = np.zeros((n_nodes, len(types)), dtype=np.float32)
    for i, t in enumerate(nodes_df["type"]):
        type_onehot[i, type_to_idx[t]] = 1.0

    lat_norm = ((nodes_df["lat"].values - 8.0) / 29.0).astype(np.float32).reshape(-1, 1)
    lon_norm = ((nodes_df["lon"].values - 68.0) / 29.0).astype(np.float32).reshape(-1, 1)
    pop = np.log1p(nodes_df["population"].fillna(0).values.astype(np.float32)).reshape(-1, 1)
    if pop.max() > 0:
        pop = pop / pop.max()

    g = nx.Graph()
    g.add_nodes_from(range(n_nodes))
    lead_times: Dict[int, list] = {i: [] for i in range(n_nodes)}
    for _, e in edges_df.iterrows():
        s = node_to_idx.get(int(e["source_id"]))
        t = node_to_idx.get(int(e["target_id"]))
        if s is not None and t is not None:
            g.add_edge(s, t, weight=float(e.get("distance_km", 1.0)))
            lt = float(e.get("lead_time_days", 1.0))
            lead_times[s].append(lt)
            lead_times[t].append(lt)

    deg_cent = nx.degree_centrality(g)
    bet_cent = nx.betweenness_centrality(g)
    deg_arr = np.array([deg_cent[i] for i in range(n_nodes)], dtype=np.float32).reshape(-1, 1)
    bet_arr = np.array([bet_cent[i] for i in range(n_nodes)], dtype=np.float32).reshape(-1, 1)
    lt_arr = np.array(
        [np.mean(lead_times[i]) if lead_times[i] else 1.0 for i in range(n_nodes)],
        dtype=np.float32,
    ).reshape(-1, 1)
    if lt_arr.max() > 0:
        lt_arr = lt_arr / lt_arr.max()

    return np.concatenate([type_onehot, lat_norm, lon_norm, pop, deg_arr, bet_arr, lt_arr], axis=1)


def build_temporal_feature_tensor(
    demand_mat: np.ndarray,
    weekly_meta: pd.DataFrame,
    nodes_df: pd.DataFrame,
    edges_df: pd.DataFrame,
    lag_weeks: int = 12,
) -> np.ndarray:
    """
    Build [T, N, F] feature tensor for all weeks and nodes:
    - Lagged demand (lag_weeks)
    - Rolling mean (4w, 12w) and rolling std (4w, 12w)
    - Festival flag, week-of-year sin/cos, month sin/cos, normalized rainfall
    - Static topology + geo + node-type features
    """
    n_weeks, n_nodes = demand_mat.shape
    static_feats = compute_graph_topology_features(nodes_df, edges_df)  # [N, F_s]
    f_static = static_feats.shape[1]

    # Dynamic features: lag_weeks + 4 rolling + 7 calendar/marketing = lag_weeks + 11
    f_dyn = lag_weeks + 11
    feats = np.zeros((n_weeks, n_nodes, f_dyn + f_static), dtype=np.float32)

    spend = weekly_meta["marketing_spend_index"].values.astype(np.float32)
    spend_norm = spend / (spend.max() if spend.max() > 0 else 1.0)
    disc = weekly_meta["discount_pct"].values.astype(np.float32) / 100.0
    fest = weekly_meta["festival_flag"].values.astype(np.float32)
    dates = pd.to_datetime(weekly_meta["date"])
    woy = ((weekly_meta["week"].values - 1) % 52) + 1
    months = dates.dt.month.values

    for t in range(n_weeks):
        # Lags (t-1 .. t-lag_weeks), padded with t=0 value at start
        for lag in range(1, lag_weeks + 1):
            src_t = max(0, t - lag)
            feats[t, :, lag - 1] = demand_mat[src_t, :]

        # Rolling stats over past window (strictly <= t)
        w4_start = max(0, t - 3)
        w12_start = max(0, t - 11)
        win4 = demand_mat[w4_start : t + 1, :]
        win12 = demand_mat[w12_start : t + 1, :]
        feats[t, :, lag_weeks] = win4.mean(axis=0)
        feats[t, :, lag_weeks + 1] = win4.std(axis=0)
        feats[t, :, lag_weeks + 2] = win12.mean(axis=0)
        feats[t, :, lag_weeks + 3] = win12.std(axis=0)

        # Calendar & marketing
        feats[t, :, lag_weeks + 4] = fest[t]
        feats[t, :, lag_weeks + 5] = np.sin(2 * np.pi * woy[t] / 52.0)
        feats[t, :, lag_weeks + 6] = np.cos(2 * np.pi * woy[t] / 52.0)
        feats[t, :, lag_weeks + 7] = np.sin(2 * np.pi * months[t] / 12.0)
        feats[t, :, lag_weeks + 8] = np.cos(2 * np.pi * months[t] / 12.0)
        feats[t, :, lag_weeks + 9] = spend_norm[t]
        feats[t, :, lag_weeks + 10] = disc[t]

        # Static node features
        feats[t, :, f_dyn:] = static_feats

    return np.nan_to_num(feats, nan=0.0, posinf=0.0, neginf=0.0)
