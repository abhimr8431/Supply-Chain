#!/usr/bin/env python3
"""
Graph Attention Network for demand forecasting.
Uses GATConv layers with multi-head attention.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.nn import GATConv
from typing import Optional, List


class GAT(nn.Module):
    """
    2 GATConv layers with multi-head attention for node-level regression.
    """

    def __init__(
        self,
        in_dim: int,
        hidden_dim: int = 64,
        num_layers: int = 2,
        num_heads: int = 8,
        out_dim: int = 1,
        dropout: float = 0.2,
        activation: str = "relu"
    ):
        super().__init__()

        self.in_dim = in_dim
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        self.num_heads = num_heads
        self.out_dim = out_dim
        self.dropout_rate = dropout

        # Build GAT layers (no edge_attr dependency)
        self.convs = nn.ModuleList()
        self.norms = nn.ModuleList()

        # Calculate hidden dim per head
        self.head_dim = hidden_dim // num_heads

        # First GAT layer
        self.convs.append(
            GATConv(in_dim, self.head_dim, heads=num_heads,
                    dropout=dropout, concat=True, add_self_loops=True)
        )
        self.norms.append(nn.LayerNorm(hidden_dim))

        # Hidden GAT layers
        for _ in range(num_layers - 2):
            self.convs.append(
                GATConv(hidden_dim, self.head_dim, heads=num_heads,
                        dropout=dropout, concat=True, add_self_loops=True)
            )
            self.norms.append(nn.LayerNorm(hidden_dim))

        # Output layer - single head for prediction
        if num_layers > 1:
            self.convs.append(
                GATConv(hidden_dim, hidden_dim, heads=1,
                        dropout=dropout, concat=False, add_self_loops=True)
            )
            self.norms.append(nn.LayerNorm(hidden_dim))

        # Final prediction head
        final_hidden = hidden_dim if num_layers > 1 else (self.head_dim * num_heads)
        self.head = nn.Sequential(
            nn.Linear(final_hidden, hidden_dim // 2),
            self._get_activation(activation),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim // 2, out_dim)
        )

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

    def forward(
        self,
        x: torch.Tensor,
        edge_index: torch.Tensor,
        edge_attr: Optional[torch.Tensor] = None,
        return_attention_weights: bool = False,
    ):
        """
        Forward pass.

        Args:
            x: Node features [N, F] or [B, N, F]
            edge_index: Edge index [2, E]
            edge_attr: Edge weights [E] or [E, D] - optional
            return_attention_weights: If True, returns (out, last_attention_tuple)

        Returns:
            Predictions [N, H] or [B, N, H] (and optionally attention weights)
        """
        squeeze = False
        if x.dim() == 2:
            x = x.unsqueeze(0)  # [1, N, F]
            squeeze = True

        batch_size, num_nodes, _ = x.shape

        out_list = []
        last_attn = None
        for b in range(batch_size):
            node_features = x[b]  # [N, F]

            for conv, norm in zip(self.convs, self.norms):
                if return_attention_weights:
                    node_features, last_attn = conv(
                        node_features, edge_index, return_attention_weights=True
                    )
                else:
                    node_features = conv(node_features, edge_index)
                node_features = norm(node_features)
                node_features = F.relu(node_features)
                node_features = F.dropout(node_features, p=self.dropout_rate, training=self.training)

            out = self.head(node_features)
            out_list.append(out)

        out = torch.stack(out_list, dim=0)  # [B, N, out_dim]
        if squeeze:
            out = out.squeeze(0)

        if return_attention_weights:
            return out, last_attn
        return out

    def count_parameters(self) -> int:
        """Count total trainable parameters."""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)

    def __repr__(self) -> str:
        return (f"GAT(in_dim={self.in_dim}, hidden={self.hidden_dim}, "
                f"heads={self.num_heads}, layers={self.num_layers}, "
                f"params={self.count_parameters()})")