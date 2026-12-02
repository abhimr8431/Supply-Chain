#!/usr/bin/env python3
"""
Phase 4: Temporal Training Pipeline for India Supply Chain Demand Forecasting.
Trains MLP, GCN, and GAT on chronological 70/15/15 weekly demand windows
across 5 seeds [42..46] with early stopping and LR scheduling.
"""

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
import yaml

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.evaluation.metrics import evaluate_model, wilcoxon_test
from src.graph.pyg_india import build_india_pyg_windows
from src.models.registry import get_model
from src.training.trainer import EarlyStopping
from src.utils.seed import set_seed

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def load_yaml_config(path: Path) -> dict:
    """Load YAML configuration file."""
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _train_single_seed(
    model_name: str,
    model_kwargs: dict,
    train_data: list,
    val_data: list,
    test_data: list,
    target_mean: float,
    target_std: float,
    lr: float,
    weight_decay: float,
    epochs: int,
    patience: int,
    seed: int,
    device: torch.device,
) -> Tuple[dict, nn.Module, dict]:
    """Train one model for one seed and evaluate on held-out test windows."""
    set_seed(seed)
    model = get_model(model_name, **model_kwargs).to(device)
    criterion = nn.HuberLoss(delta=1.0)
    optimizer = optim.Adam(model.parameters(), lr=lr, weight_decay=weight_decay)
    scheduler = optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode="min", factor=0.5, patience=5
    )
    early_stopping = EarlyStopping(patience=patience)

    train_losses: List[float] = []
    val_losses: List[float] = []

    for epoch in range(1, epochs + 1):
        model.train()
        ep_loss = 0.0
        for data in train_data:
            x = data.x.to(device)
            ei = data.edge_index.to(device)
            ea = data.edge_attr.to(device) if data.edge_attr is not None else None
            y_scaled = (data.y.to(device) - target_mean) / target_std

            optimizer.zero_grad()
            pred_scaled = model(x, ei, ea)
            loss = criterion(pred_scaled, y_scaled)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
            optimizer.step()
            ep_loss += float(loss.item())

        train_loss = ep_loss / max(len(train_data), 1)
        train_losses.append(train_loss)

        # Validation
        model.eval()
        v_loss = 0.0
        with torch.no_grad():
            for data in val_data:
                x = data.x.to(device)
                ei = data.edge_index.to(device)
                ea = data.edge_attr.to(device) if data.edge_attr is not None else None
                y_scaled = (data.y.to(device) - target_mean) / target_std
                pred_scaled = model(x, ei, ea)
                v_loss += float(criterion(pred_scaled, y_scaled).item())

        val_loss = v_loss / max(len(val_data), 1)
        val_losses.append(val_loss)
        scheduler.step(val_loss)

        if early_stopping(val_loss, model):
            logger.info(f"  [{model_name.upper()} seed={seed}] Early stop at epoch {epoch}")
            break

    early_stopping.restore_best(model)

    # Evaluate on held-out test set in original demand units
    model.eval()
    preds_all = []
    targets_all = []
    with torch.no_grad():
        for data in test_data:
            x = data.x.to(device)
            ei = data.edge_index.to(device)
            ea = data.edge_attr.to(device) if data.edge_attr is not None else None
            pred_scaled = model(x, ei, ea)
            pred = pred_scaled * target_std + target_mean
            preds_all.append(pred.cpu())
            targets_all.append(data.y.cpu())

    preds_cat = torch.cat(preds_all, dim=0)
    targets_cat = torch.cat(targets_all, dim=0)
    test_metrics = evaluate_model(targets_cat, preds_cat)

    seed_record = {
        "seed": seed,
        "epochs_ran": len(train_losses),
        "best_val_loss": float(early_stopping.best_loss),
        "MAE": float(test_metrics["MAE"]),
        "RMSE": float(test_metrics["RMSE"]),
        "MAPE": float(test_metrics["MAPE"]),
        "sMAPE": float(test_metrics["sMAPE"]),
        "Huber": float(test_metrics["Huber"]),
    }
    curves = {"train_losses": train_losses, "val_losses": val_losses}
    return seed_record, model, curves


def train_models(
    model_config: dict,
    output_dir: Path = Path("artifacts"),
    data_dir: Path = Path("data/processed"),
    models_to_run: Optional[List[str]] = None,
    seeds: Optional[List[int]] = None,
    epochs_override: Optional[int] = None,
) -> Dict:
    """Train MLP, GCN, and GAT over 5 seeds on real weekly India demand windows."""
    output_dir.mkdir(parents=True, exist_ok=True)
    curves_dir = output_dir / "curves"
    curves_dir.mkdir(parents=True, exist_ok=True)
    ckpt_dir = output_dir / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)

    window_in = int(model_config.get("window_in", 12))
    horizon = int(model_config.get("window_out", 4))
    train_cfg = model_config.get("training", {})
    lr = float(train_cfg.get("lr", 1e-3))
    weight_decay = float(train_cfg.get("weight_decay", 1e-5))
    epochs = int(epochs_override or train_cfg.get("epochs", 100))
    patience = int(train_cfg.get("early_stopping_patience", 15))
    seeds = seeds or list(train_cfg.get("seeds", [42, 43, 44, 45, 46]))
    models_to_run = models_to_run or ["mlp", "gcn", "gat"]

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Building PyG temporal windows (window_in={window_in}, horizon={horizon}) on {device}...")
    bundle = build_india_pyg_windows(
        data_dir=data_dir,
        window_in=window_in,
        horizon=horizon,
    )
    train_data = bundle["train_data"]
    val_data = bundle["val_data"]
    test_data = bundle["test_data"]
    splits = bundle["splits"]
    in_dim = bundle["in_dim"]

    logger.info(
        f"Windows -> train={len(train_data)}, val={len(val_data)}, test={len(test_data)}, "
        f"nodes={bundle['nodes_df'].shape[0]}, edges={bundle['edge_index'].size(1)}, in_dim={in_dim}"
    )

    results: Dict = {
        "timestamp": datetime.now().isoformat(),
        "data_info": {
            "nodes": int(bundle["nodes_df"].shape[0]),
            "edges": int(bundle["edge_index"].size(1)),
            "in_dim": in_dim,
            "window_in": window_in,
            "horizon": horizon,
            "train_windows": len(train_data),
            "val_windows": len(val_data),
            "test_windows": len(test_data),
            "is_synthetic_demand": True,
        },
        "models": {},
        "wilcoxon_vs_mlp": {},
    }

    comparison_rows = []

    for model_name in models_to_run:
        logger.info(f"\n{'='*50}\nTraining {model_name.upper()} ({len(seeds)} seeds)\n{'='*50}")
        m_kwargs = {
            "in_dim": in_dim,
            "out_dim": horizon,
            **model_config.get(model_name, {}),
        }

        seed_records = []
        best_overall_mae = float("inf")
        best_overall_state = None
        best_seed = seeds[0]
        param_count = 0

        for seed in seeds:
            rec, model, curves = _train_single_seed(
                model_name=model_name,
                model_kwargs=m_kwargs,
                train_data=train_data,
                val_data=val_data,
                test_data=test_data,
                target_mean=splits.target_mean,
                target_std=splits.target_std,
                lr=lr,
                weight_decay=weight_decay,
                epochs=epochs,
                patience=patience,
                seed=seed,
                device=device,
            )
            param_count = model.count_parameters()
            seed_records.append(rec)

            # Save per-seed curve & checkpoint
            (curves_dir / f"{model_name}_seed{seed}.json").write_text(
                json.dumps(curves, indent=2), encoding="utf-8"
            )
            ckpt_payload = {
                "model_name": model_name,
                "model_kwargs": m_kwargs,
                "state_dict": {k: v.cpu() for k, v in model.state_dict().items()},
                "target_mean": splits.target_mean,
                "target_std": splits.target_std,
                "scaler_mean": splits.feature_scaler.mean_.tolist(),
                "scaler_scale": splits.feature_scaler.scale_.tolist(),
                "seed": seed,
                "test_metrics": rec,
            }
            torch.save(ckpt_payload, ckpt_dir / f"{model_name}_seed{seed}.pt")

            if rec["MAE"] < best_overall_mae:
                best_overall_mae = rec["MAE"]
                best_overall_state = ckpt_payload
                best_seed = seed

            logger.info(
                f"  Seed {seed}: Test MAE={rec['MAE']:.2f}, RMSE={rec['RMSE']:.2f}, "
                f"sMAPE={rec['sMAPE']:.2f}% (epochs={rec['epochs_ran']})"
            )

        if best_overall_state is not None:
            torch.save(best_overall_state, output_dir / f"best_{model_name}.pt")

        maes = [r["MAE"] for r in seed_records]
        rmses = [r["RMSE"] for r in seed_records]
        mapes = [r["MAPE"] for r in seed_records]
        smapes = [r["sMAPE"] for r in seed_records]

        summary = {
            "params": int(param_count),
            "best_seed": int(best_seed),
            "MAE_mean": float(np.mean(maes)),
            "MAE_std": float(np.std(maes, ddof=1)) if len(maes) > 1 else 0.0,
            "RMSE_mean": float(np.mean(rmses)),
            "RMSE_std": float(np.std(rmses, ddof=1)) if len(rmses) > 1 else 0.0,
            "MAPE_mean": float(np.mean(mapes)),
            "MAPE_std": float(np.std(mapes, ddof=1)) if len(mapes) > 1 else 0.0,
            "sMAPE_mean": float(np.mean(smapes)),
            "sMAPE_std": float(np.std(smapes, ddof=1)) if len(smapes) > 1 else 0.0,
        }
        results["models"][model_name] = {
            "summary": summary,
            "seed_results": seed_records,
        }
        comparison_rows.append({"model": model_name.upper(), **summary})

        logger.info(
            f"{model_name.upper()} Summary (params={param_count:,}): "
            f"MAE = {summary['MAE_mean']:.2f} ± {summary['MAE_std']:.2f}, "
            f"RMSE = {summary['RMSE_mean']:.2f} ± {summary['RMSE_std']:.2f}"
        )

    # Wilcoxon signed-rank tests vs MLP
    if "mlp" in results["models"]:
        mlp_maes = [r["MAE"] for r in results["models"]["mlp"]["seed_results"]]
        for m in ("gcn", "gat"):
            if m in results["models"]:
                m_maes = [r["MAE"] for r in results["models"][m]["seed_results"]]
                if len(mlp_maes) == len(m_maes) and len(mlp_maes) >= 2:
                    stat, pval = wilcoxon_test(mlp_maes, m_maes)
                    results["wilcoxon_vs_mlp"][m] = {"statistic": stat, "p_value": pval}

    (output_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    pd.DataFrame(comparison_rows).to_csv(output_dir / "comparison.csv", index=False)
    logger.info(f"\nSaved results.json and comparison.csv to {output_dir}")
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Train MLP, GCN, GAT on India Supply Chain")
    parser.add_argument("--model", choices=["mlp", "gcn", "gat"], default=None)
    parser.add_argument("--epochs", type=int, default=None)
    parser.add_argument("--output", type=Path, default=Path("artifacts"))
    parser.add_argument("--data-dir", type=Path, default=Path("data/processed"))
    args = parser.parse_args()

    model_cfg = load_yaml_config(PROJECT_ROOT / "configs" / "model.yaml")
    models = [args.model] if args.model else None
    train_models(
        model_config=model_cfg,
        output_dir=args.output,
        data_dir=args.data_dir,
        models_to_run=models,
        epochs_override=args.epochs,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
