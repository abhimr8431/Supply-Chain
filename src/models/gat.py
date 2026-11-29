#!/usr/bin/env python3
"""
Graph Attention Network for demand forecasting.
Uses GATConv layers with multi-head attention.
"""

import torch
import torch.nn as nn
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

        # Build GAT layers
        self.convs = nn.ModuleList()
        self.dropouts = nn.ModuleList()

        # Calculate hidden dim per head
        self.head_dim = hidden_dim // num_heads

        # First GAT layer
        self.convs.append(
            GATConv(in_dim, self.head_dim, heads=num_heads,
                    dropout=dropout, concat=True)
        )
        self.dropouts.append(nn.Dropout(dropout))

        # Hidden GAT layers
        for _ in range(num_layers - 2):
            self.convs.append(
                GATConv(hidden_dim, self.head_dim, heads=num_heads,
                        dropout=dropout, concat=True)
            )
            self.dropouts.append(nn.Dropout(dropout))

        # Output layer - single head for prediction
        if num_layers > 1:
            self.convs.append(
                GATConv(hidden_dim, hidden_dim, heads=1,
                        dropout=dropout, concat=False)
            )

        # Final prediction head
        final_hidden = hidden_dim if num_layers > 1 else (self.head_dim * num_heads)
        self.head = nn.Sequential(
            nn.Linear(final_hidden, hidden_dim // 2),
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
        """Initialize weights."""
        for conv in self.convs:
            nn.init.xavier_uniform_(conv.lin_src)
            if conv.lin_dst is not None:
                nn.init.xavier_uniform_(conv.lin_dst)
            nn.init.zeros_(conv.lin_src.bias)
            if conv.lin_dst is not None and conv.lin_dst.bias is not None:
                nn.init.zeros_(conv.lin_dst.bias)
        for m in self.head.modules():
            if isinstance(m, nn.Linear):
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
            edge_attr: Edge weights [E] or [E, D]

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
            node_features = x[b]

            for i, (conv, dropout) in enumerate(zip(self.convs[:-1], self.dropouts[:-1])):
                node_features = conv(node_features, edge_index, edge_weight=edge_attr)
                node_features = self._get_activation("relu")(node_features)
                node_features = dropout(node_features)

            # Last conv layer
            node_features = self.convs[-1](node_features, edge_index, edge_weight=edge_attr)

            # Prediction head
            out = self.head(node_features)
            out_list.append(out)

        out = torch.stack(out_list, dim=0)

        if squeeze:
            out = out.squeeze(0)

        return out

    def get_attention_weights(self, x: torch.Tensor, edge_index: torch.Tensor) -> torch.Tensor:
        """Extract attention weights from last layer."""
        x = x.unsqueeze(0) if x.dim() == 2 else x

        node_features = x[0]
        for conv in self.convs[:-1]:
            node_features = conv(node_features, edge_index)
            node_features = torch.relu(node_features)

        # Get attention from last conv
        # Note: GATConv stores attention in attn property
        last_conv = self.convs[-1]
        out, attn = last_conv(node_features, edge_index, return_attention_weights=True)

        return out, attn

    def count_parameters(self) -> int:
        """Count total trainable parameters."""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)

    def __repr__(self) -> str:
        return (f"GAT(in_dim={self.in_dim}, hidden={self.hidden_dim}, "
                f"heads={self.num_heads}, layers={self.num_layers}, "
                f"params={self.count_parameters()})")