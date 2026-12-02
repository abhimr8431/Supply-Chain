#!/usr/bin/env python3
"""
Indian synthetic supply chain demand & marketing generator.
Generates weekly demand across Indian markets and SKU categories driven by:
- Trend & regional income/growth weighting
- Population scaling
- Annual seasonality
- Indian marketing & promotional campaigns (Republic Day, Holi, Eid, Independence Day,
  Big Billion / Great Indian Sale, Diwali Dhamaka, Wedding Season, Year-End)
- Wedding & festive season effects
- Spatial demand propagation along supply chain graph edges
"""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional

import numpy as np
import pandas as pd

CATEGORIES = [
    "FMCG",
    "Electronics",
    "Apparel",
    "Pharmacy",
    "Automotive",
    "Groceries",
    "Home",
    "Sports",
]

REGIONAL_GROWTH = {
    "South": 0.10,
    "West": 0.09,
    "North": 0.08,
    "East": 0.07,
    "Central": 0.06,
    "Northeast": 0.075,
}

# Week-of-year (1..52) -> (campaign_name, spend_index, discount_pct)
MARKETING_CAMPAIGNS: Dict[int, tuple] = {
    2: ("Pongal / Makar Sankranti Promo", 1.25, 12.0),
    4: ("Republic Day Mega Sale", 1.65, 25.0),
    10: ("Holi Color & Festive Offer", 1.40, 15.0),
    15: ("Eid Festive Campaign", 1.50, 18.0),
    19: ("Summer Clearance Drive", 1.35, 20.0),
    24: ("Mid-Year Retail Push", 1.30, 15.0),
    33: ("Independence Day Freedom Sale", 1.60, 25.0),
    36: ("Ganesh Chaturthi Regional Promo", 1.35, 15.0),
    40: ("Navratri / Dussehra Campaign", 1.70, 22.0),
    41: ("Big Billion / Great Indian Sale", 2.10, 35.0),
    43: ("Diwali Dhamaka Mega Campaign", 2.30, 30.0),
    48: ("Wedding Season Brand Push", 1.45, 15.0),
    52: ("Year-End Clearance", 1.55, 25.0),
}


def generate_marketing_calendar(
    n_weeks: int = 156,
    start_date: str = "2022-01-03",
    seed: int = 42,
) -> pd.DataFrame:
    """Generate weekly regional marketing spend, discount %, and campaign flags."""
    rng = np.random.default_rng(seed + 202)
    regions = list(REGIONAL_GROWTH.keys())
    base_dt = datetime.strptime(start_date, "%Y-%m-%d")
    rows = []
    for w in range(n_weeks):
        dt = base_dt + timedelta(weeks=w)
        woy = (w % 52) + 1
        camp_name, base_spend, base_disc = MARKETING_CAMPAIGNS.get(woy, ("Regular Baseline", 1.0, 5.0))
        promo_flag = int(woy in MARKETING_CAMPAIGNS)
        for reg in regions:
            reg_mult = 1.08 if reg in ("West", "South", "North") else 0.95
            spend_idx = max(0.7, float(base_spend * reg_mult + rng.normal(0.0, 0.05)))
            disc = max(0.0, min(50.0, float(base_disc + rng.normal(0.0, 1.5))))
            rows.append({
                "week": w + 1,
                "date": dt.strftime("%Y-%m-%d"),
                "region": reg,
                "marketing_spend_index": round(spend_idx, 3),
                "discount_pct": round(disc, 2),
                "promo_flag": promo_flag,
                "campaign_name": camp_name,
                "is_synthetic": True,
            })
    return pd.DataFrame(rows)


def generate_india_demand(
    nodes_df: pd.DataFrame,
    edges_df: pd.DataFrame,
    n_products: int = 150,
    n_weeks: int = 156,
    start_date: str = "2022-01-03",
    seed: int = 42,
    marketing_path: Optional[Path] = None,
) -> pd.DataFrame:
    """
    Generate synthetic weekly demand for all Indian market nodes x products
    driven by marketing campaigns, discounts, regional growth, and edge propagation.
    """
    rng = np.random.default_rng(seed)
    markets = nodes_df[nodes_df["type"] == "market"].copy().reset_index(drop=True)
    n_markets = len(markets)

    if marketing_path is not None and marketing_path.exists():
        mkt_df = pd.read_csv(marketing_path)
    else:
        mkt_df = generate_marketing_calendar(n_weeks=n_weeks, start_date=start_date, seed=seed)

    mkt_lookup = {
        (int(r["week"]), r["region"]): (
            float(r["marketing_spend_index"]),
            float(r["discount_pct"]),
            int(r["promo_flag"]),
            str(r["campaign_name"]),
        )
        for _, r in mkt_df.iterrows()
    }

    base_dt = datetime.strptime(start_date, "%Y-%m-%d")
    weeks = np.arange(n_weeks)
    dates = [(base_dt + timedelta(weeks=int(w))).strftime("%Y-%m-%d") for w in weeks]
    months = [(base_dt + timedelta(weeks=int(w))).month for w in weeks]

    pops = markets["population"].fillna(1_000_000).values.astype(float)
    pop_scale = np.sqrt(pops / np.median(pops))

    prod_ids = np.arange(1, n_products + 1)
    prod_cats = [CATEGORIES[p % len(CATEGORIES)] for p in prod_ids]
    prod_base = rng.uniform(30.0, 140.0, size=n_products)
    prod_amp = rng.uniform(0.10, 0.35, size=n_products)

    # Category elasticity to marketing promotions (Electronics/Apparel respond most)
    cat_promo_elasticity = np.array([
        1.15 if c in ("Electronics", "Apparel") else (1.05 if c in ("FMCG", "Home") else 0.90)
        for c in prod_cats
    ])

    market_ids = markets["id"].tolist()
    m_id_to_idx = {mid: i for i, mid in enumerate(market_ids)}
    adj = np.eye(n_markets, dtype=float)
    if edges_df is not None and len(edges_df) > 0:
        for _, e in edges_df.iterrows():
            s, t = int(e["source_id"]), int(e["target_id"])
            if s in m_id_to_idx and t in m_id_to_idx:
                i, j = m_id_to_idx[s], m_id_to_idx[t]
                adj[i, j] = 0.15
                adj[j, i] = 0.15
    adj = adj / adj.sum(axis=1, keepdims=True)

    demand = np.zeros((n_weeks, n_markets, n_products), dtype=float)

    for w in range(n_weeks):
        month = months[w]
        wedding_mult = 1.12 if month in (1, 2, 4, 5, 11, 12) else 1.0

        for m_idx in range(n_markets):
            reg = markets.loc[m_idx, "region"]
            growth = REGIONAL_GROWTH.get(reg, 0.08)
            spend_idx, disc_pct, _, _ = mkt_lookup.get((w + 1, reg), (1.0, 5.0, 0, "Regular Baseline"))

            promo_lift = 1.0 + (spend_idx - 1.0) * 0.65 * cat_promo_elasticity + (disc_pct / 100.0) * 0.45
            trend = 1.0 + growth * (w / 52.0)
            season = 1.0 + prod_amp * np.sin(2.0 * np.pi * w / 52.0)
            base = prod_base * pop_scale[m_idx] * trend * season * wedding_mult * promo_lift
            noise = rng.normal(0.0, base * 0.07)
            demand[w, m_idx, :] = np.maximum(1.0, base + noise)

        demand[w] = adj @ demand[w]

    w_grid, m_grid, p_grid = np.meshgrid(weeks, np.arange(n_markets), np.arange(n_products), indexing="ij")
    w_flat = w_grid.ravel()
    m_flat = m_grid.ravel()
    p_flat = p_grid.ravel()

    m_regions = markets["region"].values[m_flat]
    spend_arr = np.array([mkt_lookup.get((int(w) + 1, r), (1.0, 5.0, 0, ""))[0] for w, r in zip(w_flat, m_regions)])
    disc_arr = np.array([mkt_lookup.get((int(w) + 1, r), (1.0, 5.0, 0, ""))[1] for w, r in zip(w_flat, m_regions)])
    promo_arr = np.array([mkt_lookup.get((int(w) + 1, r), (1.0, 5.0, 0, ""))[2] for w, r in zip(w_flat, m_regions)])
    camp_arr = [mkt_lookup.get((int(w) + 1, r), (1.0, 5.0, 0, ""))[3] for w, r in zip(w_flat, m_regions)]

    return pd.DataFrame({
        "week": w_flat + 1,
        "date": [dates[int(w)] for w in w_flat],
        "market_id": markets["id"].values[m_flat].astype(int),
        "market_name": markets["name"].values[m_flat],
        "state": markets["state"].values[m_flat],
        "region": m_regions,
        "product_id": prod_ids[p_flat],
        "category": [prod_cats[int(p)] for p in p_flat],
        "demand_qty": np.round(demand.ravel(), 2),
        "marketing_spend_index": np.round(spend_arr, 3),
        "discount_pct": np.round(disc_arr, 2),
        "festival_flag": promo_arr,
        "campaign_name": camp_arr,
        "is_synthetic": True,
    })
