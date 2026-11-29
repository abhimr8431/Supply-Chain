#!/usr/bin/env python3
"""Tests for synthetic data generator."""

import pytest
import pandas as pd
from pathlib import Path
import tempfile
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data.generator import generate_synthetic_dataset


class TestSyntheticGenerator:
    """Tests for synthetic data generation."""

    @pytest.fixture
    def temp_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def config(self):
        return {
            'n_products': 50,
            'n_categories': 5,
            'n_departments': 3,
            'n_markets': 4,
            'n_factories': 8,
            'n_suppliers': 15,
            'n_weeks': 52,
            'seed': 42
        }

    def test_generate_dataset_creates_file(self, temp_dir, config):
        """Test that generator creates output file."""
        generate_synthetic_dataset(temp_dir, config)

        output_file = temp_dir / "Dataset.csv"
        assert output_file.exists()

    def test_generate_dataset_has_correct_columns(self, temp_dir, config):
        """Test that generated CSV has expected columns."""
        generate_synthetic_dataset(temp_dir, config)

        df = pd.read_csv(temp_dir / "Dataset.csv", encoding='latin-1')
        expected_cols = ["Order Id", "Order Date", "Product Id", "Product Name",
                         "Category Id", "Category", "Department", "Order Qty",
                         "Order Country", "Order Region", "Order Warehouse"]

        for col in expected_cols:
            assert col in df.columns, f"Missing column: {col}"

    def test_generate_dataset_row_count(self, temp_dir, config):
        """Test that generated dataset has reasonable row count."""
        generate_synthetic_dataset(temp_dir, config)

        df = pd.read_csv(temp_dir / "Dataset.csv", encoding='latin-1')
        # Should have multiple orders per product per week
        assert len(df) > config['n_products'] * config['n_weeks'] * 0.5

    def test_generate_dataset_is_reproducible(self, temp_dir, config):
        """Test that same seed produces same data."""
        generate_synthetic_dataset(temp_dir, config)
        df1 = pd.read_csv(temp_dir / "Dataset.csv")

        # Generate again with same config
        generate_synthetic_dataset(temp_dir, config)
        df2 = pd.read_csv(temp_dir / "Dataset.csv")

        # Should be identical
        pd.testing.assert_frame_equal(df1.sort_values('Order Id').reset_index(drop=True),
                                       df2.sort_values('Order Id').reset_index(drop=True))

    def test_generate_dataset_product_ids(self, temp_dir, config):
        """Test product IDs are in expected range."""
        generate_synthetic_dataset(temp_dir, config)

        df = pd.read_csv(temp_dir / "Dataset.csv")
        product_ids = df['Product Id'].unique()

        assert min(product_ids) == 1
        assert max(product_ids) == config['n_products']


if __name__ == "__main__":
    pytest.main([__file__, "-v"])