#!/usr/bin/env python3
"""
Training loop for supply chain forecasting models.
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging
import json
from datetime import datetime

from ..models.registry import get_model

logger = logging.getLogger(__name__)


class EarlyStopping:
    """Early stopping to prevent overfitting."""

    def __init__(self, patience: int = 15, min_delta: float = 0.0):
        self.patience = patience
        self.min_delta = min_delta
        self.best_loss = float('inf')
        self.counter = 0
        self.early_stop = False
        self.best_state = None

    def __call__(self, val_loss: float, model: nn.Module) -> bool:
        if val_loss < self.best_loss - self.min_delta:
            self.best_loss = val_loss
            self.counter = 0
            self.best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}
            return False
        else:
            self.counter += 1
            if self.counter >= self.patience:
                self.early_stop = True
                return True
            return False

    def restore_best(self, model: nn.Module):
        """Restore best model state."""
        if self.best_state is not None:
            model.load_state_dict(self.best_state)


class Trainer:
    """
    Trains a supply chain forecasting model.
    """

    def __init__(
        self,
        model_name: str,
        model_config: dict,
        device: str = 'cpu'
    ):
        self.model_name = model_name
        self.device = torch.device(device)

        # Filter to only include model-specific kwargs
        valid_keys = {'in_dim', 'out_dim', 'hidden_dims', 'hidden_dim', 'num_layers',
                      'num_heads', 'dropout', 'activation'}
        model_kwargs = {k: v for k, v in model_config.items() if k in valid_keys}

        self.model = get_model(model_name, **model_kwargs).to(self.device)
        self.criterion = nn.MSELoss()
        self.optimizer = optim.Adam(
            self.model.parameters(),
            lr=model_config.get('lr', 0.001),
            weight_decay=model_config.get('weight_decay', 1e-5)
        )
        self.scheduler = optim.lr_scheduler.ReduceLROnPlateau(
            self.optimizer, mode='min', factor=0.5, patience=5
        )
        self.train_losses = []
        self.val_losses = []
        self.best_val_loss = float('inf')

    def train_epoch(self, dataloader: DataLoader) -> float:
        """Train for one epoch."""
        self.model.train()
        total_loss = 0
        num_batches = 0

        for batch in dataloader:
            x, edge_index, y = batch
            x = x.to(self.device)
            edge_index = edge_index.to(self.device)
            y = y.to(self.device)

            # Default collate adds a batch dim to edge_index: [1, 2, E] -> [2, E]
            if edge_index.dim() == 3:
                edge_index = edge_index.squeeze(0)

            self.optimizer.zero_grad()
            output = self.model(x, edge_index)

            # Handle different output shapes
            if output.dim() == 3:  # [B, N, H]
                output = output.reshape(-1)
            y = y.reshape(-1)

            # Match lengths
            min_len = min(len(output), len(y))
            output = output[:min_len]
            y = y[:min_len]

            loss = self.criterion(output, y)
            loss.backward()
            self.optimizer.step()

            total_loss += loss.item()
            num_batches += 1

        return total_loss / max(num_batches, 1)

    def evaluate(self, dataloader: DataLoader) -> Tuple[float, float]:
        """Evaluate model on dataloader."""
        self.model.eval()
        total_loss = 0
        num_batches = 0
        all_preds = []
        all_targets = []

        with torch.no_grad():
            for batch in dataloader:
                x, edge_index, y = batch
                x = x.to(self.device)
                edge_index = edge_index.to(self.device)
                y = y.to(self.device)

                # Default collate adds a batch dim to edge_index: [1, 2, E] -> [2, E]
                if edge_index.dim() == 3:
                    edge_index = edge_index.squeeze(0)

                output = self.model(x, edge_index)

                if output.dim() == 3:
                    output = output.reshape(-1)
                y = y.reshape(-1)

                min_len = min(len(output), len(y))
                output = output[:min_len]
                y = y[:min_len]

                loss = self.criterion(output, y)
                total_loss += loss.item()
                num_batches += 1

                all_preds.append(output.cpu())
                all_targets.append(y.cpu())

        avg_loss = total_loss / max(num_batches, 1)
        rmse = torch.sqrt(torch.tensor(avg_loss))
        return avg_loss, rmse.item()

    def fit(
        self,
        train_loader: DataLoader,
        val_loader: DataLoader,
        epochs: int = 100,
        patience: int = 15,
        checkpoint_dir: Optional[Path] = None
    ) -> Dict:
        """Full training loop."""
        early_stopping = EarlyStopping(patience=patience)

        for epoch in range(epochs):
            train_loss = self.train_epoch(train_loader)
            val_loss, val_rmse = self.evaluate(val_loader)

            self.train_losses.append(train_loss)
            self.val_losses.append(val_loss)

            self.scheduler.step(val_loss)

            early_stopping(val_loss, self.model)
            if val_loss < self.best_val_loss:
                self.best_val_loss = val_loss
                if checkpoint_dir:
                    checkpoint_dir.mkdir(parents=True, exist_ok=True)
                    torch.save(
                        self.model.state_dict(),
                        checkpoint_dir / f"best_{self.model_name}.pt"
                    )

            if epoch % 10 == 0:
                logger.info(
                    f"Epoch {epoch:3d}: train_loss={train_loss:.4f}, "
                    f"val_loss={val_loss:.4f}, val_rmse={val_rmse:.4f}"
                )

            if early_stopping.early_stop:
                logger.info(f"Early stopping at epoch {epoch}")
                break

        # Restore best
        early_stopping.restore_best(self.model)

        history = {
            "train_losses": self.train_losses,
            "val_losses": self.val_losses,
            "best_val_loss": self.best_val_loss,
            "epochs_trained": len(self.train_losses)
        }

        return history

    def predict(self, dataloader: DataLoader) -> Tuple[torch.Tensor, torch.Tensor]:
        """Make predictions on dataloader."""
        self.model.eval()
        all_preds = []
        all_targets = []

        with torch.no_grad():
            for batch in dataloader:
                x, edge_index, y = batch
                x = x.to(self.device)
                edge_index = edge_index.to(self.device)
                y = y.to(self.device)

                # Default collate adds a batch dim to edge_index: [1, 2, E] -> [2, E]
                if edge_index.dim() == 3:
                    edge_index = edge_index.squeeze(0)

                output = self.model(x, edge_index)

                all_preds.append(output.cpu())
                all_targets.append(y.cpu())

        preds = torch.cat(all_preds, dim=0)
        targets = torch.cat(all_targets, dim=0)

        return preds, targets

    def count_parameters(self) -> int:
        return self.model.count_parameters()