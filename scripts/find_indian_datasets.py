#!/usr/bin/env python3
"""
Search for Indian supply chain datasets.
Tests multiple sources and falls back to synthetic Indian data.
"""

import requests
import json
from pathlib import Path
import sys
import csv
import numpy as np
from datetime import datetime, timedelta
import random

PROJECT_ROOT = Path(__file__).parent.parent
DATA_RAW = PROJECT_ROOT / "data" / "raw"

# Known Indian datasets for supply chain
INDIAN_KAGGLE_DATASETS = [
    "sanjoyc/ecommerce-orders-india",
    "shashwatwork/indian-e-commerce-orders",
]

def check_kaggle_dataset(slug: str) -> bool:
    """Check if a Kaggle dataset exists (requires credentials for download)."""
    try:
        import kaggle
        return True
    except:
        return False

def download_kaggle_dataset(slug: str) -> bool:
    """Try to download dataset via Kaggle API."""
    try:
        import kaggle
        print(f"Attempting download: {slug}")
        dataset_files = kaggle.api.dataset_download_files(slug, path=str(DATA_RAW), unzip=True)
        print(f"Downloaded: {dataset_files}")
        return True
    except Exception as e:
        print(f"Failed: {e}")
        return False

def generate_indian_synthetic_data():
    """Generate synthetic Indian supply chain data."""
    print("Generating synthetic Indian supply chain data...")

    np.random.seed(42)
    random.seed(42)

    # Indian-specific parameters
    n_products = 100
    n_categories = 8  # Indian product categories
    n_departments = 4
    n_markets = 7  # Major Indian cities/regions
    n_factories = 10
    n_suppliers = 20
    n_weeks = 52

    # Indian regions
    regions = [
        "Mumbai", "Delhi", "Bangalore", "Chennai", "Hyderabad", "Kolkata", "Pune"
    ]

    # Indian categories (typical grocery/pharmacy/supermarket)
    categories = ["Groceries", "Pharmacy", "Electronics", "Clothing",
                  "Machinery", "Books", "Sports", "Home"]

    departments = ["Consumer", "Healthcare", "Electronics", "General"]

    # Generate IDs
    product_ids = list(range(1, n_products + 1))
    category_ids = list(range(1, n_categories + 1))
    department_ids = list(range(1, n_departments + 1))
    market_ids = list(range(1, n_markets + 1))
    factory_ids = list(range(1001, 1001 + n_factories))
    supplier_ids = list(range(2001, 2001 + n_suppliers))

    # Assign products
    product_category = {p: category_ids[p % n_categories] for p in product_ids}
    product_department = {p: department_ids[p % n_departments] for p in product_ids}
    product_factory = {p: factory_ids[i % n_factories] for i, p in enumerate(product_ids)}

    # Indian festivals (impact on demand)
    festivals = {
        10: 1.5,  # Diwali
        12: 1.3,  # Christmas
        2: 2.0,   # Valentine's (urban markets)
        8: 1.2,   # Independence Day
        11: 1.4,  # Guru Nanak Jayanti
    }

    # Demand patterns
    base_demand = {p: np.random.randint(30, 80) for p in product_ids}
    trend = {p: np.random.uniform(-0.002, 0.002) for p in product_ids}
    seasonality_amp = {p: np.random.uniform(0.1, 0.3) for p in product_ids}

    start_date = datetime(2020, 1, 1)
    order_id = 0
    rows = []

    for week in range(n_weeks):
        current_date = start_date + timedelta(weeks=week)
        date_str = current_date.strftime("%m/%d/%Y %H:%M")

        for p in product_ids:
            # Base demand with trend
            trend_component = base_demand[p] * (1 + trend[p] * week)
            seasonal_component = seasonality_amp[p] * np.sin(2 * np.pi * week / 52) * base_demand[p]
            demand = max(0.1, trend_component + seasonal_component)

            # Festival boost
            if week in festivals:
                demand *= festivals[week]

            # Add noise
            noise = np.random.normal(0, demand * 0.15)
            demand = max(0, demand + noise)
            qty = max(1, int(round(demand)))

            # Generate orders
            for _ in range(qty):
                order_id += 1
                row = {
                    "Order Id": order_id,
                    "Order Date": date_str,
                    "Product Id": p,
                    "Product Name": f"Product_{p}",
                    "Category Id": product_category[p],
                    "Category": categories[product_category[p] - 1],
                    "Department": departments[product_department[p] - 1],
                    "Order Qty": 1,
                    "Order Country": "India",
                    "Order Region": regions[market_ids[week % n_markets] - 1],
                    "Order Warehouse": f"WH_{market_ids[week % n_markets]}"
                }
                rows.append(row)

    # Write CSV
    random.shuffle(rows)
    output_file = DATA_RAW / "Dataset.csv"
    fieldnames = ["Order Id", "Order Date", "Product Id", "Product Name",
                  "Category Id", "Category", "Department", "Order Qty",
                  "Order Country", "Order Region", "Order Warehouse"]

    with open(output_file, 'w', newline='', encoding='latin-1') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows):,} rows to {output_file}")

    # Write metadata
    metadata = {
        "n_products": n_products,
        "n_categories": n_categories,
        "n_departments": n_departments,
        "n_markets": n_markets,
        "n_factories": n_factories,
        "n_suppliers": n_suppliers,
        "n_weeks": n_weeks,
        "seed": 42,
        "total_orders": len(rows),
        "dataset_source": "synthetic_indian",
        "festival_impact": festivals
    }

    with open(DATA_RAW / "synthetic_metadata.json", 'w') as f:
        json.dump(metadata, f, indent=2)

    print("Wrote metadata")
    return True

def main():
    DATA_RAW.mkdir(parents=True, exist_ok=True)

    # Try Kaggle first
    for slug in INDIAN_KAGGLE_DATASETS:
        if download_kaggle_dataset(slug):
            print(f"Successfully downloaded from Kaggle: {slug}")
            return

    # Fallback to synthetic Indian data
    print("Falling back to synthetic Indian data generation")
    generate_indian_synthetic_data()

if __name__ == "__main__":
    main()