#!/usr/bin/env python3
"""
Graph Convolutional Network for demand forecasting.
Uses GCNConv layers to propagate information across the graph.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GCNConv
from typing import Optional, List


class GCN(nn.Module):
    """
    2-3 layer GCN for node-level regression.
    Uses GCNConv to aggregate neighbor information.
    """

    def __init__(
        self,
        in_dim: int,
        hidden_dim: int = 64,
        num_layers: int = 3,
        out_dim: int = 1,
        dropout: float = 0.2,
        activation: str = "relu"
    ):
        super().__init__()

        self.in_dim = in_dim
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        self.out_dim = out_dim
        self.dropout_rate = dropout

        # Build GCN layers (no BatchNorm - use LayerNorm instead)
        self.convs = nn.ModuleList()
        self.norms = nn.ModuleList()

        # First layer
        self.convs.append(GCNConv(in_dim, hidden_dim))
        self.norms.append(nn.LayerNorm(hidden_dim))

        # Hidden layers
        for _ in range(num_layers - 2):
            self.convs.append(GCNConv(hidden_dim, hidden_dim))
            self.norms.append(nn.LayerNorm(hidden_dim))

        # Output layer
        if num_layers > 1:
            self.convs.append(GCNConv(hidden_dim, hidden_dim))
            self.norms.append(nn.LayerNorm(hidden_dim))

        # Final prediction head
        self.head = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            self._get_activation(activation),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, out_dim)
        )

        self._init_weights()

    def _get_activation(self, name: str) -> nn.Module:
        """Get activation function by name."""
        activations = {
            "relu": nn.ReLU(),
            "leaky_relu": nn.LeakyReLU(),
            "elu": nn.ELU(),
            "gelu": nn.GELU(),
            "tanh": nn.Tanh()
        }
        return activations.get(name, nn.ReLU())

    def _init_weights(self):
        """Initialize weights with check for None biases."""
        for conv in self.convs:
            if conv.lin.weight is not None:
                nn.init.xavier_uniform_(conv.lin.weight)
            if conv.lin.bias is not None:
                nn.init.zeros_(conv.lin.bias)
        for m in self.head.modules():
            if isinstance(m, nn.Linear):
                if m.weight is not None:
                    nn.init.xavier_uniform_(m.weight)
                if m.bias is not None:
                    nn.init.zeros_(m.bias)

    def forward(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
        edge_attr: Optional[torch.Tensor] = None
    ) -> torch.Tensor:
        """
        Forward pass.

        Args:
            x: Node features [N, F] or [B, N, F]
            edge_index: Edge index [2, E]
            edge_attr: Edge weights [E] or [E, D] - not used in GCN

        Returns:
            Predictions [N, H] or [B, N, H]
        """
        squeeze = False
        if x.dim() == 2:
            x = x.unsqueeze(0)  # [1, N, F]
            squeeze = True

        batch_size, num_nodes, _ = x.shape

        # Process each batch item
        out_list = []
        for b in range(batch_size):
            node_features = x[b]  # [N, F]

            for conv, norm in zip(self.convs, self.norms):
                node_features = conv(node_features, edge_index)
                node_features = norm(node_features)
                node_features = F.relu(node_features)
                node_features = F.dropout(node_features, p=self.dropout_rate, training=self.training)

            # Prediction head
            out = self.head(node_features)
            out_list.append(out)

        out = torch.stack(out_list, dim=0)  # [B, N, out_dim]
        if squeeze:
            out = out.squeeze(0)

        return out

    def count_parameters(self) -> int:
        """Count total trainable parameters."""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)

    def __repr__(self) -> str:
        return (f"GCN(in_dim={self.in_dim}, hidden={self.hidden_dim}, "
                f"layers={self.num_layers}, params={self.count_parameters()})")