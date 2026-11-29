#!/usr/bin/env python3
"""
Data aggregation and preprocessing for supply chain forecasting.
Aggregates order-level data to weekly demand time series.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple
from datetime import datetime
import yaml


def load_config() -> dict:
    """Load data configuration."""
    config_path = Path("configs/data.yaml")
    if config_path.exists():
        with open(config_path) as f:
            return yaml.safe_load(f)
    return {
        'dataset': {
            'expected_filename': 'Dataset.csv',
            'file_encoding': 'latin-1'
        },
        'synthetic': {
            'window_in': 12,
            'window_out': 4
        }
    }


def aggregate_to_weekly(
    orders_df: pd.DataFrame,
    date_col: str = "Order Date",
    product_col: str = "Product Id"
) -> pd.DataFrame:
    """
    Aggregate order-level data to weekly demand per product.

    Args:
        orders_df: DataFrame with order-level data
        date_col: Name of date column
        product_col: Name of product ID column

    Returns:
        DataFrame with columns: [product_id, week, demand, year, month]
    """
    # Parse dates
    dates = pd.to_datetime(orders_df[date_col], format="%m/%d/%Y %H:%M", errors="coerce")

    # Create week column (ISO week)
    orders_df['year'] = dates.dt.year
    orders_df['week'] = dates.dt.isocalendar().week
    orders_df['date'] = dates

    # Aggregate demand
    weekly = orders_df.groupby([product_col, 'year', 'week']).agg({
        'Order Qty': 'sum'
    }).reset_index()

    weekly.columns = ['product_id', 'year', 'week', 'demand']

    # Sort
    weekly = weekly.sort_values(['product_id', 'year', 'week'])

    return weekly


def create_feature_matrix(
    weekly_df: pd.DataFrame,
    window_in: int = 12,
    window_out: int = 4
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Create feature matrix and targets from weekly time series.

    Uses sliding windows:
    - Input: past W weeks (features)
    - Target: next H weeks (demand)

    Returns:
        X: Features [N, F] or [N, window_in, F]
        y: Targets [N, window_out]
        mask: Sample weights for training
    """
    products = weekly_df['product_id'].unique()

    X_list = []
    y_list = []

    for product in products:
        product_df = weekly_df[weekly_df['product_id'] == product].sort_values(['year', 'week'])
        demands = product_df['demand'].values

        if len(demands) < window_in + window_out:
            continue

        # Generate sliding windows
        for i in range(len(demands) - window_in - window_out + 1):
            window_in_data = demands[i:i + window_in]
            window_out_data = demands[i + window_in:i + window_in + window_out]

            X_list.append(window_in_data)
            y_list.append(window_out_data)

    X = np.array(X_list, dtype=np.float32)
    y = np.array(y_list, dtype=np.float32)

    return X, y, products


def handle_missing_weeks(
    weekly_df: pd.DataFrame,
    fill_method: str = "interpolate"
) -> pd.DataFrame:
    """
    Handle missing weeks in time series.

    fill_method: 'zero', 'interpolate', 'ffill'
    """
    all_weeks = []

    for product in weekly_df['product_id'].unique():
        prod_df = weekly_df[weekly_df['product_id'] == product].copy()

        if prod_df.empty:
            continue

        # Create complete week range
        start = prod_df['year'].min() * 100 + prod_df['week'].min()
        end = prod_df['year'].max() * 100 + prod_df['week'].max()

        # Fill missing
        if fill_method == "zero":
            prod_df = prod_df.set_index(['year', 'week']).reindex(
                pd.MultiIndex.from_product(
                    [range(prod_df['year'].min(), prod_df['year'].max() + 1)],
                    range(1, 54)
                ),
                fill_value=0
            ).reset_index()
            prod_df.columns = ['year', 'week', 'product_id', 'demand']
            prod_df['product_id'] = product
        elif fill_method == "interpolate":
            prod_df = prod_df.set_index(['year', 'week'])
            prod_df = prod_df.reindex(
                pd.MultiIndex.from_product(
                    [range(prod_df.index.get_level_values(0).min(),
                           prod_df.index.get_level_values(0).max() + 1)],
                    range(1, 54)
                )
            )
            prod_df = prod_df.interpolate().fillna(0).reset_index()
            prod_df['product_id'] = product

    return weekly_df  # Simplified - full implementation would merge


def time_based_split(
    X: np.ndarray,
    y: np.ndarray,
    train_ratio: float = 0.7,
    val_ratio: float = 0.15
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Time-based train/val/test split (no shuffling).

    Returns:
        X_train, X_val, X_test, y_train, y_val, y_test
    """
    n_samples = len(X)

    train_end = int(n_samples * train_ratio)
    val_end = int(n_samples * (train_ratio + val_ratio))

    X_train = X[:train_end]
    X_val = X[train_end:val_end]
    X_test = X[val_end:]

    y_train = y[:train_end]
    y_val = y[train_end:val_end]
    y_test = y[val_end:]

    return X_train, X_val, X_test, y_train, y_val, y_test


def fit_scaler(X_train: np.ndarray):
    """Fit standard scaler on training data."""
    from sklearn.preprocessing import StandardScaler

    n_samples = X_train.shape[0]
    n_features = X_train.shape[-1]

    # Reshape for fitting
    X_flat = X_train.reshape(n_samples, -1)

    scaler = StandardScaler()
    scaler.fit(X_flat)

    return scaler


def transform_features(X: np.ndarray, scaler) -> np.ndarray:
    """Transform features using fitted scaler."""
    n_samples = X.shape[0]
    original_shape = X.shape

    X_flat = X.reshape(n_samples, -1)
    X_scaled = scaler.transform(X_flat)

    return X_scaled.reshape(original_shape)


def preprocess_pipeline(
    raw_path: Path,
    output_dir: Path,
    config: dict
) -> Dict:
    """
    Full preprocessing pipeline.

    Returns:
        Dictionary with paths to processed files
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    # Load raw data
    config_cfg = config.get('dataset', {})
    encoding = config_cfg.get('file_encoding', 'latin-1')
    filename = config_cfg.get('expected_filename', 'Dataset.csv')

    raw_file = raw_path / filename
    if not raw_file.exists():
        raise FileNotFoundError(f"Raw data not found: {raw_file}")

    logger = __import__('logging').getLogger(__name__)
    logger.info(f"Loading {raw_file}")

    orders_df = pd.read_csv(raw_file, encoding=encoding)
    logger.info(f"Loaded {len(orders_df)} orders")

    # Aggregate to weekly
    weekly_df = aggregate_to_weekly(orders_df)
    logger.info(f"Aggregated to {len(weekly_df)} weekly observations")

    # Get window sizes
    window_in = config.get('window_in', 12)
    window_out = config.get('window_out', 4)

    # Create features
    X, y, products = create_feature_matrix(weekly_df, window_in, window_out)
    logger.info(f"Created {len(X)} samples with {X.shape[-1]} features")

    # Time-based split
    X_train, X_val, X_test, y_train, y_val, y_test = time_based_split(X, y)
    logger.info(f"Split: {len(X_train)} train, {len(X_val)} val, {len(X_test)} test")

    # Fit scalers
    scaler_X = fit_scaler(X_train)
    scaler_y = fit_scaler(y_train.reshape(-1, 1))

    # Transform
    X_train_scaled = transform_features(X_train, scaler_X)
    X_val_scaled = transform_features(X_val, scaler_X)
    X_test_scaled = transform_features(X_test, scaler_X)

    # Save processed data
    np.savez(
        output_dir / "features.npz",
        X_train=X_train_scaled,
        X_val=X_val_scaled,
        X_test=X_test_scaled,
        y_train=y_train,
        y_val=y_val,
        y_test=y_test,
        scaler_X_mean=scaler_X.mean_,
        scaler_X_scale=scaler_X.scale_,
        scaler_y_mean=scaler_y.mean_[0],
        scaler_y_scale=scaler_y.scale_[0]
    )

    # Save weekly data
    weekly_df.to_csv(output_dir / "demand_timeseries.csv", index=False)

    logger.info(f"Saved processed data to {output_dir}")

    return {
        "processed": True,
        "n_products": len(products),
        "n_train": len(X_train),
        "n_val": len(X_val),
        "n_test": len(X_test)
    }


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)

    config = load_config()

    result = preprocess_pipeline(
        Path("data/raw"),
        Path("data/processed"),
        config.get('model', {})
    )

    print(f"\nPreprocessing complete: {result}")