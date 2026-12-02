#!/usr/bin/env python3
"""
Multi-Layer Perceptron model for demand forecasting.
Baseline model that ignores graph structure.
"""

import torch
import torch.nn as nn
from typing import Optional


class MLP(nn.Module):
    """
    3-layer MLP for node-level regression.
    Ignores graph edges (treats all nodes independently).
    """

    def __init__(
        self,
        in_dim: int,
        hidden_dims: list = [64, 128],
        out_dim: int = 1,
        dropout: float = 0.2,
        activation: str = "relu"
    ):
        super().__init__()

        self.in_dim = in_dim
        self.hidden_dims = hidden_dims
        self.out_dim = out_dim

        # Build layers
        layers = []
        prev_dim = in_dim

        for hidden_dim in hidden_dims:
            layers.extend([
                nn.Linear(prev_dim, hidden_dim),
                nn.BatchNorm1d(hidden_dim),
                self._get_activation(activation),
                nn.Dropout(dropout)
            ])
            prev_dim = hidden_dim

        layers.append(nn.Linear(prev_dim, out_dim))

        self.network = nn.Sequential(*layers)

        # Initialize weights
        self._init_weights()

    def _get_activation(self, name: str) -> nn.Module:
        """Get activation function by name."""
        activations = {
            "relu": nn.ReLU(),
            "leaky_relu": nn.LeakyReLU(),
            "elu": nn.ELU(),
            "gelu": nn.GELU(),
            "tanh": nn.Tanh(),
            "sigmoid": nn.Sigmoid()
        }
        return activations.get(name, nn.ReLU())

    def _init_weights(self):
        """Initialize weights with Xavier initialization."""
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight)
                if m.bias is not None:
                    nn.init.zeros_(m.bias)

    def forward(
        self,
        x: torch.Tensor,
        edge_index: Optional[torch.Tensor] = None,
        edge_attr: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        """
        Forward pass.

        Args:
            x: Node features [N, F] or [B, N, F] for batched
            edge_index: Ignored (present for interface compatibility)

        Returns:
            Predictions [N, H] or [B, N, H]
        """
        # Handle batch dimension
        squeeze = False
        if x.dim() == 2:
            x = x.unsqueeze(0)  # [1, N, F]
            squeeze = True

        # MLP ignores graph structure
        batch_size, seq_len, _ = x.shape
        x = x.view(batch_size * seq_len, -1)
        out = self.network(x)
        out = out.view(batch_size, seq_len, -1)

        if squeeze:
            out = out.squeeze(0)

        return out

    def count_parameters(self) -> int:
        """Count total trainable parameters."""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)

    def __repr__(self) -> str:
        return (f"MLP(in_dim={self.in_dim}, hidden={self.hidden_dims}, "
                f"out_dim={self.out_dim}, params={self.count_parameters()})")