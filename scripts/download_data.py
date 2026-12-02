#!/usr/bin/env python3
"""
Phase 0: Indian Supply Chain Dataset Acquisition Script.
All URLs, Kaggle slugs, and parameters are read from configs/data.yaml.
Tries in order:
  1. data.gov.in (OGD India API, if DATA_GOV_IN_API_KEY & resources configured)
  2. Kaggle (if credentials exist)
  3. Public GeoJSON (DataMeet India states) & Open-Meteo historical rainfall
  4. Indian Supply Chain Graph + Synthetic Demand (clearly labelled)
"""

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
import requests
import yaml

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
DATA_GEO = PROJECT_ROOT / "data" / "geo"


def load_config() -> dict:
    """Load dataset configuration from configs/data.yaml."""
    config_path = PROJECT_ROOT / "configs" / "data.yaml"
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def compute_sha256(file_path: Path) -> str:
    """Compute SHA256 hash of a file."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def validate_file(file_path: Path, expected_columns: Optional[List[str]] = None) -> bool:
    """Validate file exists, is non-empty, and contains expected columns."""
    if not file_path.exists() or file_path.stat().st_size == 0:
        return False
    if expected_columns is None:
        return True
    try:
        if file_path.suffix == ".parquet":
            df = pd.read_parquet(file_path)
            cols = set(df.columns)
        elif file_path.suffix == ".csv":
            df = pd.read_csv(file_path, nrows=5)
            cols = set(df.columns)
        else:
            return True
        missing = set(expected_columns) - cols
        if missing:
            print(f"WARNING: {file_path.name} missing columns: {sorted(missing)}")
            return False
        return True
    except Exception as exc:
        print(f"WARNING: Failed to validate {file_path.name}: {exc}")
        return False


def try_datagov_in(config: dict, force: bool = False) -> Tuple[bool, List[str]]:
    """Attempt download from data.gov.in OGD API (never logs API key)."""
    dg_cfg = config.get("data_gov_in", {})
    if not dg_cfg.get("enabled", False):
        return False, []

    api_key_env = dg_cfg.get("api_key_env", "DATA_GOV_IN_API_KEY")
    api_key = os.environ.get(api_key_env)
    resources = dg_cfg.get("resources", [])
    if not api_key or not resources:
        print("data.gov.in: skipped (no API key env var or resource UUIDs configured).")
        return False, []

    base_url = dg_cfg.get("api_base_url", "").rstrip("/")
    timeout = dg_cfg.get("timeout_seconds", 20)
    downloaded: List[str] = []

    for res in resources:
        res_id = res.get("id")
        out_name = res.get("filename", f"datagov_{res_id}.csv")
        out_path = DATA_RAW / out_name
        if out_path.exists() and not force:
            downloaded.append(out_name)
            continue
        try:
            url = f"{base_url}/{res_id}"
            resp = requests.get(
                url,
                params={"api-key": api_key, "format": "csv", "offset": 0, "limit": 5000},
                timeout=timeout,
            )
            resp.raise_for_status()
            out_path.write_bytes(resp.content)
            if validate_file(out_path):
                downloaded.append(out_name)
                print(f"data.gov.in: downloaded {out_name}")
        except Exception as exc:
            print(f"data.gov.in: resource {res_id} failed ({type(exc).__name__})")

    return len(downloaded) > 0, downloaded


def check_kaggle_credentials() -> bool:
    """Check if Kaggle credentials exist without logging any secret values."""
    kaggle_json = Path.home() / ".kaggle" / "kaggle.json"
    if kaggle_json.exists():
        return True
    return bool(os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY"))


def try_kaggle_download(config: dict, force: bool = False) -> bool:
    """Attempt download from Kaggle using configured slug."""
    k_cfg = config.get("kaggle", {})
    if not k_cfg.get("enabled", False):
        return False
    if not check_kaggle_credentials():
        print("Kaggle: skipped (no ~/.kaggle/kaggle.json or KAGGLE_USERNAME/KAGGLE_KEY).")
        return False

    slug = k_cfg.get("slug", "")
    if not slug:
        return False
    try:
        import kagglehub
        print(f"Kaggle: attempting download of {slug}...")
        dl_dir = Path(kagglehub.dataset_download(slug, force_download=force))
        csvs = list(dl_dir.glob("*.csv"))
        if not csvs:
            return False
        target = DATA_RAW / k_cfg.get("expected_filename", "Dataset.csv")
        target.write_bytes(csvs[0].read_bytes())
        print(f"Kaggle: saved {target.name}")
        return True
    except Exception as exc:
        print(f"Kaggle: download unavailable ({type(exc).__name__}: {exc})")
        return False


def download_india_geojson(config: dict, force: bool = False) -> Tuple[bool, str]:
    """Download India states GeoJSON from configured URL."""
    geo_cfg = config.get("geo", {})
    url = geo_cfg.get("states_geojson_url", "")
    rel_path = geo_cfg.get("states_geojson_path", "data/geo/india_states.geojson")
    out_path = PROJECT_ROOT / rel_path
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if out_path.exists() and out_path.stat().st_size > 100 and not force:
        print(f"GeoJSON: already present at {rel_path}, skipping.")
        return True, "real_cached"

    if not url:
        return False, "missing_url"

    try:
        print(f"GeoJSON: downloading India state boundaries from {url}...")
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        if "features" not in data or len(data["features"]) == 0:
            raise ValueError("Invalid GeoJSON: no features")
        out_path.write_text(json.dumps(data), encoding="utf-8")
        print(f"GeoJSON: saved {len(data['features'])} features to {rel_path}")
        return True, "real_downloaded"
    except Exception as exc:
        print(f"GeoJSON: download failed ({type(exc).__name__}: {exc}).")
        return False, "unavailable"


def download_open_meteo_rainfall(config: dict, force: bool = False) -> Tuple[bool, str]:
    """Fetch weekly regional historical rainfall from Open-Meteo Archive API."""
    w_cfg = config.get("weather", {})
    out_path = PROJECT_ROOT / config["indian_supply_chain"]["rainfall_file"]
    if out_path.exists() and out_path.stat().st_size > 100 and not force:
        print(f"Weather: already present at {out_path.name}, skipping.")
        return True, "real_cached"

    if not w_cfg.get("enabled", True):
        return False, "disabled"

    url = w_cfg.get("open_meteo_url", "")
    start_date = w_cfg.get("start_date", "2022-01-01")
    end_date = w_cfg.get("end_date", "2024-12-31")
    coords = w_cfg.get("regional_coords", {})
    if not url or not coords:
        return False, "missing_config"

    all_rows = []
    try:
        print("Weather: fetching Open-Meteo historical precipitation for 6 Indian regions...")
        for region, c in coords.items():
            resp = requests.get(
                url,
                params={
                    "latitude": c["lat"],
                    "longitude": c["lon"],
                    "start_date": start_date,
                    "end_date": end_date,
                    "daily": "precipitation_sum",
                    "timezone": "Asia/Kolkata",
                },
                timeout=25,
            )
            resp.raise_for_status()
            payload = resp.json()
            daily = payload.get("daily", {})
            dates = daily.get("time", [])
            precip = daily.get("precipitation_sum", [])
            if not dates:
                continue
            df_reg = pd.DataFrame({"date": pd.to_datetime(dates), "rain": precip})
            df_reg["rain"] = df_reg["rain"].fillna(0.0)
            df_reg["week"] = (df_reg.index // 7) + 1
            weekly = df_reg.groupby("week", as_index=False).agg(
                date=("date", "first"),
                rainfall_mm=("rain", "sum"),
            )
            weekly["date"] = weekly["date"].dt.strftime("%Y-%m-%d")
            weekly["region"] = region
            weekly["rainfall_is_synthetic"] = False
            all_rows.append(weekly[["week", "date", "region", "rainfall_mm", "rainfall_is_synthetic"]])

        if not all_rows:
            return False, "empty"
        rain_df = pd.concat(all_rows, ignore_index=True)
        rain_df.to_csv(out_path, index=False)
        print(f"Weather: saved {len(rain_df)} regional-week rows to {out_path.name}")
        return True, "real_downloaded"
    except Exception as exc:
        print(f"Weather: Open-Meteo fetch failed ({type(exc).__name__}: {exc}); will use synthetic IMD-like monsoon.")
        return False, "synthetic_fallback"


def generate_india_dataset(config: dict, force: bool = False) -> bool:
    """Generate Indian supply chain nodes, edges, and weekly demand Parquet/CSV."""
    from src.graph.india_graph import build_india_graph
    from src.data.generator_india import generate_india_demand, generate_marketing_calendar

    isc = config["indian_supply_chain"]
    syn = config.get("synthetic", {})

    nodes_path = PROJECT_ROOT / isc["nodes_file"]
    edges_path = PROJECT_ROOT / isc["edges_file"]
    demand_path = PROJECT_ROOT / isc["demand_file"]
    marketing_path = PROJECT_ROOT / isc.get("marketing_file", "data/raw/india_marketing.csv")

    all_valid = (
        not force
        and validate_file(nodes_path, ["id", "name", "type", "lat", "lon", "state", "region"])
        and validate_file(edges_path, ["source_id", "target_id", "distance_km", "lead_time_days", "transport_mode", "capacity_share"])
        and validate_file(marketing_path, ["week", "region", "marketing_spend_index", "discount_pct", "promo_flag"])
        and validate_file(demand_path, ["week", "market_id", "product_id", "demand_qty", "marketing_spend_index", "is_synthetic"])
    )
    if all_valid:
        print("India dataset: existing raw files validated, skipping regeneration (use --force to rebuild).")
        return True

    seed = int(syn.get("seed", 42))
    n_weeks = int(syn.get("n_weeks", 156))
    start_date = str(syn.get("start_date", "2022-01-03"))

    print("Building India supply chain graph (nodes & edges)...")
    nodes_df, edges_df = build_india_graph(seed=seed)

    nodes_df.to_csv(nodes_path, index=False)
    edges_df.to_csv(edges_path, index=False)

    print("Generating Indian marketing & promotional calendar...")
    mkt_df = generate_marketing_calendar(n_weeks=n_weeks, start_date=start_date, seed=seed)
    mkt_df.to_csv(marketing_path, index=False)

    print("Generating India weekly demand time series (marketing-driven)...")
    demand_df = generate_india_demand(
        nodes_df=nodes_df,
        edges_df=edges_df,
        n_products=int(syn.get("n_products", 150)),
        n_weeks=n_weeks,
        start_date=start_date,
        seed=seed,
        marketing_path=marketing_path,
    )
    demand_df.to_parquet(demand_path, index=False)

    # Convert/copy to data/processed/ as Parquet
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    nodes_df.to_parquet(DATA_PROCESSED / "india_nodes.parquet", index=False)
    edges_df.to_parquet(DATA_PROCESSED / "india_edges.parquet", index=False)
    demand_df.to_parquet(DATA_PROCESSED / "india_demand.parquet", index=False)
    nodes_df.to_csv(DATA_PROCESSED / "nodes.csv", index=False)
    edges_df.to_csv(DATA_PROCESSED / "edges.csv", index=False)

    print(
        f"Saved {len(nodes_df)} nodes, {len(edges_df)} edges, "
        f"{len(demand_df):,} weekly demand rows to data/raw/ and data/processed/."
    )
    return True


def write_checksums(files: List[Path]) -> None:
    """Write SHA256 checksums for all raw artifacts to data/raw/CHECKSUMS.txt."""
    lines = []
    for f in sorted(files):
        if f.exists() and f.is_file() and f.name not in ("CHECKSUMS.txt", "DATA_SOURCES.md", ".gitkeep"):
            lines.append(f"{compute_sha256(f)}  {f.name}")
    (DATA_RAW / "CHECKSUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_data_sources(config: dict, geo_status: str, marketing_status: str, real_sales_source: str) -> None:
    """Auto-write data/raw/DATA_SOURCES.md documenting real vs synthetic components."""
    geo_cfg = config.get("geo", {})
    mkt_cfg = config.get("marketing", {})
    syn = config.get("synthetic", {})
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    content = f"""# Data Sources & Provenance

Generated: {now_str}

## Component Classification (Real vs. Synthetic)

| Component | Status | Source / URL | License |
|-----------|--------|--------------|---------|
| Indian Cities, Coordinates & Populations | **Real** | Census of India / GeoNames (45 major cities) | Public / CC BY |
| Indian Major Ports | **Real** | Ministry of Ports, Shipping & Waterways (9 ports) | Public |
| Industrial Hub Locations | **Real** | Indian industrial corridors (15 hubs) | Public |
| India State Boundaries GeoJSON | **{geo_status}** | {geo_cfg.get('source_name')} ({geo_cfg.get('states_geojson_url')}) | {geo_cfg.get('license')} |
| Marketing & Promotional Campaigns | **{marketing_status}** | {mkt_cfg.get('source_name', 'Indian Retail Marketing Calendar')} | {mkt_cfg.get('license', 'MIT')} |
| Supply Chain Topology (Warehouses, Suppliers, Edges) | **Synthetic** | Distance-based Haversine & regional logistics graph | MIT |
| Weekly Product Demand ({syn.get('n_products', 150)} SKUs x {syn.get('n_weeks', 156)} weeks) | **{real_sales_source}** | Synthetic Indian marketing-driven demand (`is_synthetic=True`) with campaign spend, discounts, festivals & edge propagation | MIT |

## Notes on India Map Boundaries
- State boundary GeoJSON is sourced from Data{{Meet}} India Community Maps (consistent with Survey of India / Census administrative boundaries) under CC BY 4.0.
- All synthetic nodes, edges, and demand records are explicitly marked (`is_synthetic=True`) in both the dataset and the UI.
"""
    (DATA_RAW / "DATA_SOURCES.md").write_text(content, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Acquire India Supply Chain Dataset (Phase 0)")
    parser.add_argument("--force", action="store_true", help="Force re-download and regeneration")
    parser.add_argument("--dry-run", action="store_true", help="Show planned actions without writing files")
    parser.add_argument(
        "--source",
        choices=["auto", "datagov", "kaggle", "india"],
        default="auto",
        help="Acquisition source priority",
    )
    args = parser.parse_args()

    config = load_config()
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    DATA_GEO.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        print("[DRY RUN] Configured sources in configs/data.yaml:")
        print(f"  1. data.gov.in enabled={config.get('data_gov_in', {}).get('enabled')}")
        print(f"  2. Kaggle slug={config.get('kaggle', {}).get('slug')}")
        print(f"  3. GeoJSON={config.get('geo', {}).get('states_geojson_url')}")
        print(f"  4. Open-Meteo={config.get('weather', {}).get('open_meteo_url')}")
        print(f"  5. India Graph+Demand -> {config['indian_supply_chain']['demand_file']}")
        return 0

    real_sales_source = "Synthetic"
    if args.source in ("auto", "datagov"):
        ok_dg, _ = try_datagov_in(config, force=args.force)
        if ok_dg:
            real_sales_source = "Real (data.gov.in)"

    if args.source in ("auto", "kaggle") and real_sales_source == "Synthetic":
        ok_kg = try_kaggle_download(config, force=args.force)
        if ok_kg:
            real_sales_source = "Real (Kaggle) + India Graph"

    geo_ok, geo_status = download_india_geojson(config, force=args.force)
    if config.get("weather", {}).get("enabled", False):
        download_open_meteo_rainfall(config, force=args.force)

    generate_india_dataset(config, force=args.force)

    raw_files = list(DATA_RAW.glob("*"))
    write_checksums(raw_files)
    write_data_sources(
        config,
        geo_status="Real (GeoJSON)" if geo_ok else "Unavailable (offline)",
        marketing_status="Synthetic (Indian Marketing Calendar)",
        real_sales_source=real_sales_source,
    )
    print("Phase 0+1 data acquisition complete. Checksums and DATA_SOURCES.md updated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
