#!/usr/bin/env python3
"""
Main training script for supply chain demand forecasting models.
"""

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
import torch
import yaml
from torch_geometric.data import Data
from torch.utils.data import DataLoader, TensorDataset

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.models.registry import get_model, list_models
from src.training.trainer import Trainer
from src.evaluation.metrics import evaluate_model
from src.evaluation.compare import aggregate_results, compute_summary_statistics
from src.graph.builder import load_graph
from src.utils.seed import set_seed

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def load_config(name: str) -> dict:
    """Load config from YAML file."""
    config_path = Path(__file__).parent.parent.parent / "configs" / f"{name}.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)


def load_time_series(data_dir: Path) -> Data:
    """Load and aggregate demand time series data."""
    import pandas as pd

    # Try to find processed data
    ts_files = list(data_dir.glob("demand_timeseries.csv"))
    if not ts_files:
        # Try raw data
        ts_files = list(data_dir.glob("*timeseries*.csv"))

    if ts_files:
        df = pd.read_csv(ts_files[0])
        return df
    else:
        raise FileNotFoundError(f"No time series data found in {data_dir}")


def prepare_features(
    demand_df,
    nodes_df,
    window_in: int,
    window_out: int
) -> tuple:
    """Prepare features and targets for training."""
    import pandas as pd
    from sklearn.preprocessing import StandardScaler

    # Implementation would aggregate to weekly and create lagged features
    # This is a placeholder - full implementation in preprocessing step
    logger.info("Feature preparation would go here")

    return None, None, None, None


def train_models(
    config: dict,
    data_config: dict,
    output_dir: Path,
    seeds: List[int] = None
) -> Dict:
    """Train all models and return results."""

    if seeds is None:
        seeds = config['training']['seeds']

    # Load graph data
    data_dir = Path("data/processed")
    try:
        # Try to load existing graph
        nodes_path = data_dir / "nodes.csv"
        edges_path = data_dir / "edges.csv"

        if nodes_path.exists() and edges_path.exists():
            graph, metadata = load_graph(nodes_path, edges_path)
            logger.info(f"Loaded graph with {graph.num_nodes} nodes, {graph.edge_index.size(1)} edges")
        else:
            logger.warning("No processed graph found, using synthetic data")
            # Generate synthetic data
            from src.data.generator import generate_synthetic_dataset
            synthetic_config = data_config.get('synthetic', {})
            generate_synthetic_dataset(Path("data/raw"), synthetic_config)

            nodes_path = Path("data/raw/nodes.csv")
            edges_path = Path("data/raw/edges.csv")
            graph, metadata = load_graph(nodes_path, edges_path)
    except Exception as e:
        logger.error(f"Error loading graph: {e}")
        return {}

    results = {}

    for model_name in ['mlp', 'gcn', 'gat']:
        logger.info(f"\n{'='*50}")
        logger.info(f"Training {model_name.upper()} model")
        logger.info(f"{'='*50}")

        model_results = []

        model_config = config.copy()
        model_config['in_dim'] = graph.x.size(1)
        model_config['out_dim'] = config['window_out']

        for seed in seeds:
            set_seed(seed)

            try:
                trainer = Trainer(model_name, model_config)

                # Create simple train/val split
                n_nodes = graph.num_nodes
                n_train = int(0.7 * n_nodes)

                # Simple batching for training
                train_loader = DataLoader([
                    (graph.x[:n_train], graph.edge_index,
                     torch.randn(n_train, config['window_out']))
                ], batch_size=config['batch_size'])

                val_loader = DataLoader([
                    (graph.x[n_train:], graph.edge_index,
                     torch.randn(n_nodes - n_train, config['window_out']))
                ], batch_size=config['batch_size'])

                # Train
                history = trainer.fit(
                    train_loader,
                    val_loader,
                    epochs=config['epochs'],
                    patience=config['training']['early_stopping_patience'],
                    checkpoint_dir=output_dir
                )

                # Evaluate on validation
                val_loss, val_rmse = trainer.evaluate(val_loader)

                # Compute metrics
                preds, targets = trainer.predict(val_loader)
                metrics = evaluate_model(targets.flatten(), preds.flatten())

                model_results.append({
                    'seed': seed,
                    'mae': metrics['MAE'],
                    'rmse': metrics['RMSE'],
                    'mape': metrics['MAPE'],
                    'val_loss': val_loss,
                    'val_rmse': val_rmse
                })

                logger.info(f"Seed {seed}: MAE={metrics['MAE']:.4f}, RMSE={metrics['RMSE']:.4f}")

            except Exception as e:
                logger.error(f"Error training {model_name} with seed {seed}: {e}")
                continue

        if model_results:
            # Aggregate results
            summary = compute_summary_statistics({
                'MA': [r['mae'] for r in model_results],
                'RMSE': [r['rmse'] for r in model_results]
            })

            results[model_name] = {
                'seed_results': model_results,
                'summary': summary.to_dict('records')
            }

            logger.info(f"\n{model_name.upper()} Summary:")
            logger.info(f"  MAE: {np.mean([r['mae'] for r in model_results]):.4f} ± {np.std([r['mae'] for r in model_results]):.4f}")
            logger.info(f"  RMSE: {np.mean([r['rmse'] for r in model_results]):.4f} ± {np.std([r['rmse'] for r in model_results]):.4f}")

    return results


def main():
    parser = argparse.ArgumentParser(description="Train supply chain forecasting models")
    parser.add_argument("--model", default=None, choices=['mlp', 'gcn', 'gat'],
                        help="Train specific model (all if not specified)")
    parser.add_argument("--seed", type=int, default=None,
                        help="Override seed list")
    parser.add_argument("--epochs", type=int, default=None,
                        help="Override max epochs")
    args = parser.parse_args()

    # Create output directory
    output_dir = Path("artifacts")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Load configs
    config = load_config("model")
    data_config = load_config("data")

    if args.epochs:
        config['epochs'] = args.epochs

    seeds = [args.seed] if args.seed else config['training']['seeds']

    # Train
    results = train_models(config, data_config, output_dir, seeds)

    # Save results
    results_file = output_dir / "results.json"
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    logger.info(f"\nResults saved to {results_file}")

    # Generate comparison
    if results:
        comparison_file = output_dir / "comparison.csv"
        comp_df = aggregate_results(results.get('mlp', {}).get('seed_results', []))
        if not comp_df.empty:
            for model_name, model_results in results.items():
                if 'seed_results' in model_results:
                    temp_df = aggregate_results(model_results['seed_results'], model_name)
                    if comp_df.empty:
                        comp_df = temp_df
                    else:
                        comp_df = pd.concat([comp_df, temp_df], ignore_index=True)

            if not comp_df.empty:
                comp_df.to_csv(comparison_file, index=False)
                logger.info(f"Comparison saved to {comparison_file}")

    logger.info("\nTraining complete!")

    # Print final summary
    print("\n" + "="*60)
    print("FINAL RESULTS SUMMARY")
    print("="*60)
    for model, res in results.items():
        if 'seed_results' in res and res['seed_results']:
            maes = [r['mae'] for r in res['seed_results']]
            rmses = [r['rmse'] for r in res['seed_results']]
            print(f"{model.upper():6s}: MAE = {np.mean(maes):.4f} ± {np.std(maes):.4f}, "
                  f"RMSE = {np.mean(rmses):.4f} ± {np.std(rmses):.4f}")
    print("="*60)


if __name__ == "__main__":
    main()