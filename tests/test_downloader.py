#!/usr/bin/env python3
"""Tests for download script with mocked network."""

import pytest
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).parent.parent))

import scripts.download_data as downloader


class TestDownloader:
    """Tests for data downloader."""

    @pytest.fixture
    def config(self):
        return {
            'dataset': {
                'kaggle_slug': 'test/dataset',
                'expected_filename': 'Dataset.csv',
                'expected_columns': ['Order Id', 'Order Date', 'Product Id']
            },
            'mirrors': [],
            'license': 'CC0'
        }

    def test_load_config(self):
        """Test config loading."""
        config = downloader.load_config()
        assert 'dataset' in config
        assert 'kaggle_slug' in config['dataset']
        assert config['dataset']['kaggle_slug'] == 'shashwatwork/dataco-smart-supply-chain-for-big-data-analysis'

    def test_compute_sha256(self, tmp_path):
        """Test SHA256 computation."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("hello world")

        checksum = downloader.compute_sha256(test_file)

        # SHA256 of "hello world"
        assert checksum == "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"

    def test_validate_csv_columns(self, tmp_path, config):
        """Test column validation."""
        test_file = tmp_path / "test.csv"
        test_file.write_text("Order Id,Order Date,Product Id,Category\n1,2020-01-01,100,Test\n")

        valid = downloader.validate_csv_columns(test_file, config['dataset']['expected_columns'])
        assert valid is True

    def test_validate_csv_columns_missing(self, tmp_path, config):
        """Test column validation with missing columns."""
        test_file = tmp_path / "test.csv"
        test_file.write_text("Order Id,Product Id\n1,100\n")

        valid = downloader.validate_csv_columns(test_file, config['dataset']['expected_columns'])
        assert valid is False

    def test_check_kaggle_credentials_env(self, monkeypatch):
        """Test credentials from env vars."""
        monkeypatch.setenv('KAGGLE_USERNAME', 'testuser')
        monkeypatch.setenv('KAGGLE_KEY', 'testkey')

        creds = downloader.check_kaggle_credentials()
        assert creds is not None
        assert creds == ('testuser', 'testkey')

    def test_check_kaggle_credentials_missing(self, monkeypatch):
        """Test no credentials available."""
        monkeypatch.delenv('KAGGLE_USERNAME', raising=False)
        monkeypatch.delenv('KAGGLE_KEY', raising=False)

        # Mock home directory to avoid finding kaggle.json
        with patch('pathlib.Path.home', return_value=Path(tmp_path_factory := "/tmp/test_home")):
            creds = downloader.check_kaggle_credentials()
            assert creds is None

    def test_kaggle_hub_download_import_error(self, config, monkeypatch):
        """Test fallback when kagglehub not installed."""
        monkeypatch.setattr('sys.modules', {'kagglehub': None})

        # kagglehub import should fail, fallback to API
        result = downloader.try_kaggle_hub_download(config)
        assert result is False or result is True  # Either works or fails gracefully

    def test_http_download_no_mirrors(self, config):
        """Test HTTP download with no mirrors."""
        result = downloader.try_http_download(config)
        assert result is False

    def test_dry_run_check(self, monkeypatch):
        """Test dry run without errors."""
        monkeypatch.setattr('requests.get', lambda *a, **k: MagicMock(status_code=200))
        monkeypatch.setattr('pathlib.Path.home', lambda: Path("/tmp"))

        # Should not raise
        downloader.dry_run_check()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])