#!/usr/bin/env python3
"""Tests for Phase 0 data acquisition script with mocked network."""

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

import scripts.download_data as downloader


class TestDownloader:
    """Tests for Phase 0 Indian dataset downloader."""

    def test_load_config(self):
        """Test config loading from configs/data.yaml."""
        config = downloader.load_config()
        assert "dataset" in config
        assert "kaggle" in config
        assert "geo" in config
        assert "weather" in config
        assert "indian_supply_chain" in config
        assert config["kaggle"]["slug"] == "shandeep777/retail-supply-chain-sales-dataset"

    def test_compute_sha256(self, tmp_path):
        """Test SHA256 computation."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("hello world", encoding="utf-8")
        checksum = downloader.compute_sha256(test_file)
        assert checksum == "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"

    def test_validate_file_csv_and_missing_cols(self, tmp_path):
        """Test CSV validation for valid and missing columns."""
        test_file = tmp_path / "test.csv"
        test_file.write_text("id,name,type,lat,lon\n1,Mumbai,market,19.07,72.87\n", encoding="utf-8")
        assert downloader.validate_file(test_file, ["id", "name", "type"]) is True
        assert downloader.validate_file(test_file, ["id", "missing_col"]) is False
        assert downloader.validate_file(tmp_path / "nonexistent.csv") is False

    def test_check_kaggle_credentials_env(self, monkeypatch):
        """Test credentials detection from env vars."""
        monkeypatch.setenv("KAGGLE_USERNAME", "testuser")
        monkeypatch.setenv("KAGGLE_KEY", "testkey")
        assert downloader.check_kaggle_credentials() is True

    def test_check_kaggle_credentials_missing(self, monkeypatch, tmp_path):
        """Test no credentials available."""
        monkeypatch.delenv("KAGGLE_USERNAME", raising=False)
        monkeypatch.delenv("KAGGLE_KEY", raising=False)
        with patch("pathlib.Path.home", return_value=tmp_path):
            assert downloader.check_kaggle_credentials() is False

    def test_kaggle_download_import_error(self, monkeypatch):
        """Test graceful fallback when kagglehub is unavailable."""
        monkeypatch.setenv("KAGGLE_USERNAME", "testuser")
        monkeypatch.setenv("KAGGLE_KEY", "testkey")
        monkeypatch.setitem(sys.modules, "kagglehub", None)
        config = {"kaggle": {"enabled": True, "slug": "test/dataset"}}
        assert downloader.try_kaggle_download(config) is False

    def test_datagov_in_skipped_without_key(self, monkeypatch):
        """Test data.gov.in skips cleanly when API key is absent."""
        monkeypatch.delenv("DATA_GOV_IN_API_KEY", raising=False)
        config = {"data_gov_in": {"enabled": True, "api_key_env": "DATA_GOV_IN_API_KEY", "resources": [{"id": "abc"}]}}
        ok, files = downloader.try_datagov_in(config)
        assert ok is False
        assert files == []

    def test_download_india_geojson_mocked(self, monkeypatch, tmp_path):
        """Test GeoJSON download with mocked HTTP response."""
        fake_geo = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"ST_NM": "Maharashtra"}}]}
        mock_resp = MagicMock()
        mock_resp.json.return_value = fake_geo
        mock_resp.raise_for_status.return_value = None

        monkeypatch.setattr(downloader, "PROJECT_ROOT", tmp_path)
        monkeypatch.setattr("requests.get", lambda *a, **k: mock_resp)

        cfg = {"geo": {"states_geojson_url": "https://example.com/states.geojson", "states_geojson_path": "data/geo/india_states.geojson"}}
        ok, status = downloader.download_india_geojson(cfg, force=True)
        assert ok is True
        assert status == "real_downloaded"
        assert json.loads((tmp_path / "data/geo/india_states.geojson").read_text(encoding="utf-8")) == fake_geo

    def test_dry_run_cli(self, monkeypatch):
        """Test --dry-run CLI flag exits 0."""
        monkeypatch.setattr(sys, "argv", ["download_data.py", "--dry-run"])
        assert downloader.main() == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
