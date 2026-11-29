#!/usr/bin/env python3
"""
Synthetic dataset generator for supply chain demand forecasting.
Generates realistic-looking data when real data is unavailable.
"""

import csv
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple
import random
import hashlib


def deterministic_hash(*args) -> float:
    """Generate deterministic value from inputs for reproducibility."""
    combined = "_".join(str(a) for a in args)
    return int(hashlib.md5(combined.encode()).hexdigest(), 16) / (2**128)


def generate_synthetic_dataset(output_dir: Path, config: dict) -> None:
    """Generate synthetic supply chain dataset matching DataCo schema."""
    np.random.seed(config['seed'])
    random.seed(config['seed'])

    n_products = config['n_products']
    n_categories = config['n_categories']
    n_departments = config['n_departments']
    n_markets = config['n_markets']
    n_factories = config['n_factories']
    n_suppliers = config['n_suppliers']
    n_weeks = config['n_weeks']

    print(f"Generating {n_products} products, {n_weeks} weeks of data...")

    # Generate IDs
    product_ids = list(range(1, n_products + 1))
    category_ids = list(range(1, n_categories + 1))
    department_ids = list(range(1, n_departments + 1))
    market_ids = list(range(1, n_markets + 1))
    factory_ids = list(range(1001, 1001 + n_factories))
    supplier_ids = list(range(2001, 2001 + n_suppliers))

    # Assign products to categories/departments
    product_category = {p: category_ids[p % n_categories] for p in product_ids}
    product_department = {p: department_ids[p % n_departments] for p in product_ids}

    # Assign products to factories (many-to-one)
    product_factory = {}
    for i, p in enumerate(product_ids):
        product_factory[p] = factory_ids[i % n_factories]

    # Assign factories to suppliers (many-to-many)
    factory_suppliers = {}
    for f in factory_ids:
        n_supp = np.random.randint(1, 4)
        factory_suppliers[f] = random.sample(supplier_ids, n_supp)

    # Demand patterns per product (base demand + seasonality + trend)
    base_demand = {p: np.random.randint(20, 100) for p in product_ids}
    trend = {p: np.random.uniform(-0.001, 0.003) for p in product_ids}  # slight growth/decline
    seasonality_amp = {p: np.random.uniform(0.1, 0.4) for p in product_ids}  # seasonal variation

    # Promotions (random weeks with increased demand)
    promotion_weeks = {}
    for p in product_ids:
        n_promos = np.random.randint(1, 4)
        promotion_weeks[p] = set(random.sample(range(n_weeks), n_promos))

    # Start date
    start_date = datetime(2020, 1, 1)

    # Generate order IDs
    order_id = 0
    rows = []

    for week in range(n_weeks):
        current_date = start_date + timedelta(weeks=week)
        # Fixed format for Python 3.15+ compatibility
        date_str = current_date.strftime("%m/%d/%Y %H:%M")

        for p in product_ids:
            # Calculate base demand with trend and seasonality
            trend_component = base_demand[p] * (1 + trend[p] * week)
            seasonal_component = seasonality_amp[p] * np.sin(2 * np.pi * week / 52) * base_demand[p]

            demand = max(0.1, trend_component + seasonal_component)  # Ensure positive

            # Add promotions
            if week in promotion_weeks[p]:
                demand *= np.random.uniform(1.5, 2.5)

            # Add noise
            noise = np.random.normal(0, demand * 0.1)
            demand = max(0, demand + noise)

            # Round to integer
            qty = int(round(demand))
            if qty == 0:
                qty = 1  # minimum order quantity

            # Generate orders (multiple orders per product per week based on demand)
            for _ in range(qty):
                order_id += 1
                row = {
                    "Order Id": order_id,
                    "Order Date": date_str,
                    "Product Id": p,
                    "Product Name": f"Product_{p}",
                    "Category Id": product_category[p],
                    "Category": f"Category_{product_category[p]}",
                    "Department": f"Dept_{product_department[p]}",
                    "Order Qty": 1,  # Each row is 1 unit, total demand = qty
                    "Order Country": "US",
                    "Order Region": f"Region_{market_ids[week % n_markets]}",
                    "Order Warehouse": f"WH_{market_ids[week % n_markets]}"
                }
                rows.append(row)

    # Shuffle rows to simulate real order data
    random.shuffle(rows)

    # Write CSV
    output_file = output_dir / "Dataset.csv"
    fieldnames = ["Order Id", "Order Date", "Product Id", "Product Name",
                   "Category Id", "Category", "Department", "Order Qty",
                   "Order Country", "Order Region", "Order Warehouse"]

    with open(output_file, 'w', newline='', encoding='latin-1') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows):,} rows to {output_file}")

    # Also write metadata
    metadata = {
        "n_products": n_products,
        "n_categories": n_categories,
        "n_departments": n_departments,
        "n_markets": n_markets,
        "n_factories": n_factories,
        "n_suppliers": n_suppliers,
        "n_weeks": n_weeks,
        "seed": config['seed'],
        "total_orders": len(rows)
    }

    with open(output_dir / "synthetic_metadata.json", 'w') as f:
        import json
        json.dump(metadata, f, indent=2)

    print(f"Wrote metadata to {output_dir / 'synthetic_metadata.json'}")


def generate_graph_nodes(config: dict) -> Tuple[List[Dict], List[Dict]]:
    """Generate product and synthetic graph nodes."""
    np.random.seed(config['seed'] + 100)

    nodes = []
    product_ids = list(range(1, config['n_products'] + 1))
    factory_ids = list(range(1001, 1001 + config['n_factories']))
    supplier_ids = list(range(2001, 2001 + config['n_suppliers']))
    market_ids = list(range(101, 101 + config['n_markets']))

    # Product nodes
    for p in product_ids:
        nodes.append({
            "id": p,
            "type": "product",
            "category_id": (p % config['n_categories']) + 1,
            "department_id": (p % config['n_departments']) + 1,
            "name": f"Product_{p}",
            "capacity": np.random.randint(50, 200),
            "lead_time": np.random.randint(1, 5)
        })

    # Factory nodes (synthetic)
    for f in factory_ids:
        nodes.append({
            "id": f,
            "type": "factory",
            "name": f"Factory_{f}",
            "capacity": np.random.randint(500, 2000),
            "lead_time": np.random.randint(2, 7)
        })

    # Supplier nodes (synthetic)
    for s in supplier_ids:
        nodes.append({
            "id": s,
            "type": "supplier",
            "name": f"Supplier_{s}",
            "capacity": np.random.randint(100, 1000),
            "lead_time": np.random.randint(3, 14)
        })

    # Market nodes
    for m in market_ids:
        nodes.append({
            "id": m,
            "type": "market",
            "name": f"Market_{m}",
            "capacity": None,
            "lead_time": None
        })

    return nodes, (factory_ids, supplier_ids, market_ids)


def generate_edges(config: dict, product_factory: Dict, factory_suppliers: Dict,
                   product_category: Dict) -> List[Dict]:
    """Generate graph edges with weights."""
    np.random.seed(config['seed'] + 200)

    edges = []
    product_ids = list(range(1, config['n_products'] + 1))
    category_ids = list(range(1, config['n_categories'] + 1))
    department_ids = list(range(1, config['n_departments'] + 1))

    # Product-Factory edges (from synthetic overlay)
    for p, f in product_factory.items():
        edges.append({
            "source": p,
            "target": f,
            "weight": 1.0,
            "relationship": "manufactures"
        })

    # Factory-Supplier edges (from synthetic overlay)
    for f, suppliers in factory_suppliers.items():
        for s in suppliers:
            edges.append({
                "source": f,
                "target": s,
                "weight": 0.8,
                "relationship": "supplies"
            })

    # Product-Product edges (same category)
    cat_products = {}
    for p in product_ids:
        c = product_category[p]
        if c not in cat_products:
            cat_products[c] = []
        cat_products[c].append(p)

    for c, prods in cat_products.items():
        # Connect products in same category
        for i in range(len(prods)):
            for j in range(i+1, len(prods)):
                edges.append({
                    "source": prods[i],
                    "target": prods[j],
                    "weight": 0.5,
                    "relationship": "same_category"
                })

    # Product-Product edges (co-occurrence - connect nearby products)
    sorted_products = sorted(product_ids)
    for i in range(len(sorted_products) - 1):
        p1, p2 = sorted_products[i], sorted_products[i+1]
        edges.append({
            "source": p1,
            "target": p2,
            "weight": 0.3,
            "relationship": "co_occurrence"
        })

    return edges


if __name__ == "__main__":
    import yaml
    import json

    # Load config
    config_path = Path("configs/data.yaml")
    with open(config_path) as f:
        config = yaml.safe_load(f)

    synthetic_config = config['synthetic']

    # Create output directory
    output_dir = Path("data/raw")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate main dataset
    generate_synthetic_dataset(output_dir, synthetic_config)

    # Generate graph metadata
    nodes, (factory_ids, supplier_ids, market_ids) = generate_graph_nodes(synthetic_config)

    # Save nodes
    import csv
    nodes_file = output_dir / "nodes.csv"
    with open(nodes_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=["id", "type", "name", "category_id", "department_id", "capacity", "lead_time"])
        writer.writeheader()
        for node in nodes:
            row = {k: v for k, v in node.items() if k in ["id", "type", "name", "category_id", "department_id", "capacity", "lead_time"]}
            writer.writerow(row)
    print(f"Wrote {len(nodes)} nodes to {nodes_file}")

    # Generate edges
    product_factory = {}
    for i, p in enumerate(range(1, synthetic_config['n_products'] + 1)):
        product_factory[p] = factory_ids[i % len(factory_ids)]

    factory_suppliers = {}
    for f in factory_ids:
        n_supp = np.random.randint(1, 4)
        factory_suppliers[f] = random.sample(supplier_ids, min(n_supp, len(supplier_ids)))

    product_category = {p: (p % synthetic_config['n_categories']) + 1 for p in range(1, synthetic_config['n_products'] + 1)}

    edges = generate_edges(synthetic_config, product_factory, factory_suppliers, product_category)

    edges_file = output_dir / "edges.csv"
    with open(edges_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=["source", "target", "weight", "relationship"])
        writer.writeheader()
        writer.writerows(edges)
    print(f"Wrote {len(edges)} edges to {edges_file}")

    print("\nSynthetic data generation complete!")