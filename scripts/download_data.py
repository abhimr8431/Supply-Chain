#!/usr/bin/env python3
"""
Data download script for DataCo Smart Supply Chain dataset.
Implements multi-source download with validation and fallback to synthetic data.
"""

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import requests
import yaml
from tqdm import tqdm

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"


def load_config() -> dict:
    """Load data configuration from YAML."""
    config_path = PROJECT_ROOT / "configs" / "data.yaml"
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def compute_sha256(file_path: Path) -> str:
    """Compute SHA256 hash of a file."""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256_hash.update(chunk)
    return sha256_hash.hexdigest()


def validate_csv_columns(file_path: Path, expected_columns: list) -> bool:
    """Validate that CSV has expected columns."""
    try:
        with open(file_path, "r", encoding="latin-1") as f:
            header_line = f.readline().strip()
            # Parse CSV header (handle potential quotes and spaces)
            headers = [h.strip().strip('"').strip("'") for h in header_line.split(",")]
            expected = set(expected_columns)
            found = set(headers)
            missing = expected - found
            if missing:
                print(f"WARNING: Missing expected columns: {missing}")
                print(f"Found columns: {headers[:10]}...")
                return False
            return True
    except Exception as e:
        print(f"ERROR validating columns: {e}")
        return False


def check_kaggle_credentials() -> Optional[Tuple[str, str]]:
    """Check for Kaggle API credentials."""
    # Check kaggle.json
    kaggle_json = Path.home() / ".kaggle" / "kaggle.json"
    if kaggle_json.exists():
        try:
            with open(kaggle_json) as f:
                creds = json.load(f)
                return creds.get("username"), creds.get("key")
        except Exception as e:
            print(f"WARNING: Could not read kaggle.json: {e}")

    # Check environment variables
    username = os.environ.get("KAGGLE_USERNAME")
    key = os.environ.get("KAGGLE_KEY")
    if username and key:
        return username, key

    return None


def try_kaggle_hub_download(config: dict, force: bool = False) -> bool:
    """Try downloading via kagglehub/Kaggle API."""
    try:
        import kagglehub
        print(f"Attempting download via kagglehub: {config['dataset']['kaggle_slug']}")

        path = kagglehub.dataset_download(
            config['dataset']['kaggle_slug'],
            force_download=force
        )

        # Find the CSV file
        downloaded_files = list(Path(path).glob("*.csv"))
        if not downloaded_files:
            # Try zipped
            downloaded_files = list(Path(path).glob("*.zip"))
            if downloaded_files:
                import zipfile
                for zf in downloaded_files:
                    with zipfile.ZipFile(zf, 'r') as zip_ref:
                        with tqdm(total=len(zip_ref.namelist()), desc="Extracting") as pbar:
                            zip_ref.extractall(path)
                            pbar.update(1)
                    downloaded_files = list(Path(path).glob("*.csv"))
                    break

        if downloaded_files:
            # Copy to data/raw
            import shutil
            target = DATA_RAW / config['dataset']['expected_filename']
            print(f"Found: {downloaded_files[0]}")
            if force or not target.exists():
                shutil.copy(downloaded_files[0], target)
                print(f"Copied to: {target}")
                return True
            else:
                print("Target file exists, skipping.")
                return True

    except ImportError:
        print("kagglehub not installed, trying Kaggle API directly...")
        return try_kaggle_api_download(config, force)
    except Exception as e:
        print(f"kagglehub download failed: {e}")
        return False


def try_kaggle_api_download(config: dict, force: bool = False) -> bool:
    """Try downloading via Kaggle API directly."""
    creds = check_kaggle_credentials()
    if not creds:
        print("No Kaggle credentials found.")
        return False

    username, key = creds
    import subprocess

    # Try to use kaggle CLI
    try:
        cmd = ["kaggle", "datasets", "download", "-d", config['dataset']['kaggle_slug']]
        if force:
            cmd.append("--force")

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            # Unzip if needed
            zip_path = list(DATA_RAW.glob("*.zip"))
            if zip_path:
                import zipfile
                with zipfile.ZipFile(zip_path[0], 'r') as zf:
                    zf.extractall(DATA_RAW)
                zip_path[0].unlink()
            return True
    except FileNotFoundError:
        print("kaggle CLI not found. Install with: pip install kaggle")
    return False


def try_http_download(config: dict, force: bool = False) -> bool:
    """Try downloading from mirrors."""
    mirrors = config.get('mirrors', [])
    if not mirrors:
        return False

    for url in mirrors:
        print(f"Trying mirror: {url}")
        try:
            response = requests.head(url, timeout=10)
            if response.status_code == 200:
                return download_with_progress(url, config['dataset']['expected_filename'])
        except Exception as e:
            print(f"Mirror {url} failed: {e}")

    return False


def download_with_progress(url: str, filename: str) -> bool:
    """Download file with progress bar."""
    try:
        response = requests.get(url, stream=True, timeout=60)
        response.raise_for_status()

        total_size = int(response.headers.get('content-length', 0))
        target = DATA_RAW / filename

        with open(target, 'wb') as f:
            with tqdm(total=total_size, unit='B', unit_scale=True, desc=filename) as pbar:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        pbar.update(len(chunk))

        print(f"Downloaded to: {target}")
        return True
    except Exception as e:
        print(f"Download failed: {e}")
        return False


def generate_synthetic_data(config: dict) -> bool:
    """Generate synthetic data when real data is unavailable."""
    print("Generating synthetic data...")

    try:
        from src.data.generator import generate_synthetic_dataset
        synthetic_config = config.get('synthetic', {})
        generate_synthetic_dataset(DATA_RAW, synthetic_config)
        print("Synthetic data generated successfully.")
        return True
    except ImportError as e:
        print(f"Could not import generator: {e}")
        return False


def write_checksums(file_path: Path) -> str:
    """Write checksum to CHECKSUMS.txt and return it."""
    checksum = compute_sha256(file_path)
    checksum_file = DATA_RAW / "CHECKSUMS.txt"

    mode = "a" if checksum_file.exists() else "w"
    with open(checksum_file, mode) as f:
        f.write(f"{checksum}  {file_path.name}\n")

    return checksum


def write_data_sources(config: dict, download_success: bool, checksum: str):
    """Write DATA_SOURCES.md documenting the data source."""
    sources_file = DATA_RAW / "DATA_SOURCES.md"

    now = datetime.now()

    if download_success:
        # Check if this was synthetic data
        source_url = config['dataset'].get('kaggle_slug', '')
        if source_url:
            source_url = f"https://www.kaggle.com/datasets/{source_url.split('/')[0]}/{source_url.split('/')[1]}"
        else:
            source_url = "N/A (synthetic data)"

        license_str = config['dataset'].get('license', 'CC0 1.0 Universal (Public Domain Dedication)')

        content = f"""# Data Sources

## Primary Dataset

**Name:** {config['dataset'].get('name', 'DataCo Smart Supply Chain')}

**Source URL:** {source_url}

**Download Date:** {now.strftime('%Y-%m-%d %H:%M:%S')}

**License:** {license_str}

**File:** `{config['dataset'].get('expected_filename', 'Dataset.csv')}`

**SHA256:** `{checksum}`

## Notes

- This dataset contains order-level data from DataCo
- No explicit supplier/factory network - graph nodes are derived from categories and departments
- Some graph nodes (factories, suppliers) are synthetically generated for model experimentation
- See README.md for details on synthetic overlay

## Synthetic Overlay

The following graph nodes were generated synthetically:
- Factory nodes (12 factories)
- Supplier nodes (25 suppliers)
- Edges connecting products to factories, factories to suppliers

These synthetic nodes are used to test GNN resilience under disruption scenarios.
"""
    else:
        content = f"""# Data Sources

## Synthetic Dataset

**Generated:** {now.strftime('%Y-%m-%d %H:%M:%S')}
**Seed:** {config.get('synthetic', {}).get('seed', 42)}

**Reason:** Real dataset download failed. Generated synthetic data matching the expected schema.

## Synthetic Data Parameters
- Products: {config.get('synthetic', {}).get('n_products', 150)}
- Categories: {config.get('synthetic', {}).get('n_categories', 10)}
- Departments: {config.get('synthetic', {}).get('n_departments', 5)}
- Markets: {config.get('synthetic', {}).get('n_markets', 8)}
- Factories: {config.get('synthetic', {}).get('n_factories', 12)}
- Suppliers: {config.get('synthetic', {}).get('n_suppliers', 25)}
- Weeks: {config.get('synthetic', {}).get('n_weeks', 156)}

## Notes

All nodes except products/markets are synthetically generated.
"""

    with open(sources_file, 'w') as f:
        f.write(content)

    print(f"Wrote: {sources_file}")


def check_file_integrity(config: dict) -> Tuple[bool, str]:
    """Check if file exists and is valid."""
    expected_file = DATA_RAW / config['dataset']['expected_filename']

    if not expected_file.exists():
        return False, "File not found"

    if expected_file.stat().st_size == 0:
        return False, "File is empty"

    # Check columns
    cols_ok = validate_csv_columns(expected_file, config['dataset']['expected_columns'])
    if not cols_ok:
        return False, "Column validation failed"

    # Count rows
    with open(expected_file, 'r', encoding='latin-1') as f:
        row_count = sum(1 for _ in f) - 1  # minus header
    print(f"Row count: {row_count:,}")

    # Compute checksum
    checksum = write_checksums(expected_file)

    return True, checksum


def write_manual_instructions(config: dict):
    """Print manual download instructions."""
    print("\n" + "="*60)
    print("DATASET DOWNLOAD INSTRUCTIONS")
    print("="*60)
    print(f"\n1. Visit: https://www.kaggle.com/datasets/{config['dataset']['kaggle_slug']}")
    print(f"2. Click 'Download Dataset'")
    print(f"3. Sign in to Kaggle (if needed)")
    print(f"4. Extract the zip file")
    print(f"5. Find the CSV file (likely named: {config['dataset']['expected_filename']})")
    print(f"\nPlace the file at: {DATA_RAW / config['dataset']['expected_filename']}")
    print("\nOr download kaggle CLI setup:")
    print("  pip install kaggle")
    print("  kaggle datasets download -d shashwatwork/dataco-smart-supply-chain-for-big-data-analysis")
    print("  unzip *.zip -d data/raw/")
    print("="*60 + "\n")


def dry_run_check():
    """Check connectivity and credentials without downloading."""
    print("Dry run check: connectivity and credentials\n")

    # Check internet connectivity
    try:
        response = requests.get("https://api.kaggle.com", timeout=5)
        print(f"✓ Kaggle API reachable: {response.status_code}")
    except Exception as e:
        print(f"✗ Kaggle API unreachable: {e}")

    # Check kaggle credentials
    creds = check_kaggle_credentials()
    if creds:
        print(f"✓ Kaggle credentials found: {creds[0][:10]}...")
    else:
        print("✗ No Kaggle credentials found (checked ~/.kaggle/kaggle.json and env vars)")

    # Check project structure
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    (PROJECT_ROOT / "configs").mkdir(parents=True, exist_ok=True)
    print(f"✓ Project directories ready")

    print("\nDry run complete.")
    return creds is not None


def main():
    parser = argparse.ArgumentParser(description="Download DataCo supply chain dataset")
    parser.add_argument("--source", default="dataco", choices=["dataco", "synthetic"],
                        help="Data source: 'dataco' for real data, 'synthetic' for fallback")
    parser.add_argument("--force", action="store_true", help="Force re-download")
    parser.add_argument("--dry-run", action="store_true", help="Check connectivity without downloading")
    args = parser.parse_args()

    print("="*60)
    print("DataCo Smart Supply Chain Dataset Downloader")
    print("="*60)

    config = load_config()

    # Dry run mode
    if args.dry_run:
        success = dry_run_check()
        sys.exit(0 if success else 1)

    # Ensure directories exist
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)

    download_success = False
    checksum = "N/A"

    # Phase 1: Try Kaggle
    if args.source == "dataco":
        print("\n[1/4] Attempting Kaggle download...")
        if try_kaggle_hub_download(config, args.force):
            download_success = True

    # Phase 2: Try HTTP mirrors
    if not download_success and args.source == "dataco":
        print("\n[2/4] Attempting HTTP mirror download...")
        if try_http_download(config, args.force):
            download_success = True

    # Phase 3: Check if file already exists and is valid
    if download_success or args.force:
        print("\n[3/4] Validating downloaded file...")
        valid, checksum = check_file_integrity(config)
        if valid:
            print("✓ File validation passed")
            download_success = True
        else:
            print(f"✗ Validation failed: {checksum}")
            download_success = False

    # Phase 4: Show manual instructions or generate synthetic
    if not download_success:
        if args.source == "dataco":
            print("\n[4/4] All download methods failed.")
            write_manual_instructions(config)

            # Ask user if they want synthetic data
            print("Would you like to use synthetic data instead? (y/n)")
            try:
                response = input().strip().lower()
                if response != 'n':
                    print("Generating synthetic data...")
                    download_success = generate_synthetic_data(config)
            except:
                print("Running in non-interactive mode, will generate synthetic data.")
                download_success = generate_synthetic_data(config)
        else:
            # --source synthetic
            print("\n[4/4] Generating synthetic data...")
            download_success = generate_synthetic_data(config)

    # Write data sources documentation
    write_data_sources(config, download_success, checksum)

    # Final status
    print("\n" + "="*60)
    if download_success:
        print("✓ Data ready in data/raw/")
        print(f"  Checksum: {checksum}")
    else:
        print("✗ Data preparation failed")
        sys.exit(1)
    print("="*60)

    # Convert to parquet (optional - can be done in preprocessing)
    print("\nNext steps:")
    print("  1. Run preprocessing: python -m src.data.preprocess")
    print("  2. Build graph: python -m src.graph.build")
    print("  3. Train models: python -m src.training.train")


if __name__ == "__main__":
    main()