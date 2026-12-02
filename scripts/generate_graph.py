#!/usr/bin/env python3
"""Generate graph nodes and edges for training."""

import csv
import numpy as np
import random
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data.generator import generate_synthetic_dataset, generate_graph_nodes, generate_edges
import yaml


def main():
    # Load config
    config_path = Path("configs/data.yaml")
    with open(config_path) as f:
        config = yaml.safe_load(f)

    synthetic_config = config.get('synthetic', {})
    output_dir = Path("data/raw")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate main dataset
    generate_synthetic_dataset(output_dir, synthetic_config)

    # Set seeds for reproducibility
    seed = synthetic_config.get('seed', 42)
    np.random.seed(seed)
    random.seed(seed)

    # Generate graph nodes
    print("Generating graph nodes...")
    nodes, _ = generate_graph_nodes(synthetic_config)

    # Save nodes
    nodes_file = output_dir / 'nodes.csv'
    with open(nodes_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['id', 'type', 'name', 'category_id', 'department_id', 'capacity', 'lead_time'])
        writer.writeheader()
        for node in nodes:
            row = {k: v for k, v in node.items() if k in ['id', 'type', 'name', 'category_id', 'department_id', 'capacity', 'lead_time']}
            writer.writerow(row)
    print(f"Wrote {len(nodes)} nodes to {nodes_file}")

    # Generate edges
    print("Generating edges...")
    product_ids = list(range(1, synthetic_config['n_products'] + 1))
    factory_ids = list(range(1001, 1001 + synthetic_config['n_factories']))
    supplier_ids = list(range(2001, 2001 + synthetic_config['n_suppliers']))
    n_categories = synthetic_config['n_categories']

    # Assign products to factories
    product_factory = {}
    for i, p in enumerate(product_ids):
        product_factory[p] = factory_ids[i % len(factory_ids)]

    # Assign factories to suppliers
    factory_suppliers = {}
    for f in factory_ids:
        n_supp = np.random.randint(1, 4)
        factory_suppliers[f] = random.sample(supplier_ids, min(n_supp, len(supplier_ids)))

    # Assign products to categories
    product_category = {p: (p % n_categories) + 1 for p in product_ids}

    edges = generate_edges(synthetic_config, product_factory, factory_suppliers, product_category)

    # Save edges
    edges_file = output_dir / 'edges.csv'
    with open(edges_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['source', 'target', 'weight', 'relationship'])
        writer.writeheader()
        writer.writerows(edges)
    print(f"Wrote {len(edges)} edges to {edges_file}")

    print(f"\nGraph generation complete!")
    print(f"Nodes: {len(nodes)}, Edges: {len(edges)}")

    # Also copy to processed dir
    processed_dir = Path("data/processed")
    processed_dir.mkdir(parents=True, exist_ok=True)

    import shutil
    shutil.copy(nodes_file, processed_dir / 'nodes.csv')
    shutil.copy(edges_file, processed_dir / 'edges.csv')
    print(f"Copied to {processed_dir}")


if __name__ == "__main__":
    main()