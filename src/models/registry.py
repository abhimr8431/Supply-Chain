#!/usr/bin/env python3
"""
Model registry for accessing models by name.
"""

from typing import Dict, Type, Any
from .mlp import MLP
from .gcn import GCN
from .gat import GAT


# Model registry - maps names to classes
MODEL_REGISTRY: Dict[str, type] = {
    "mlp": MLP,
    "gcn": GCN,
    "gat": GAT,
}


def get_model(name: str, **kwargs) -> Any:
    """
    Get a model instance by name.

    Args:
        name: Model name ('mlp', 'gcn', 'gat')
        **kwargs: Model constructor arguments

    Returns:
        Model instance
    """
    name = name.lower()
    if name not in MODEL_REGISTRY:
        raise ValueError(f"Unknown model: {name}. Available: {list(MODEL_REGISTRY.keys())}")

    return MODEL_REGISTRY[name](**kwargs)


def list_models() -> list:
    """List available model names."""
    return list(MODEL_REGISTRY.keys())


def model_exists(name: str) -> bool:
    """Check if a model exists in registry."""
    return name.lower() in MODEL_REGISTRY