#!/usr/bin/env python3
"""
FastAPI backend for Supply Chain Demand Forecasting.
"""

import asyncio
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import uuid

from fastapi import FastAPI, HTTPException, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.schemas import (
    HealthResponse,
    DataStatusResponse,
    DownloadRequest,
    DownloadTaskResponse,
    TrainRequest,
    TrainResponse,
    PredictRequest,
    PredictResponse,
    DisruptRequest,
    CompareResponse,
    GraphResponse,
    RunResponse
)
from backend.services.run_history import RunHistory

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize app
app = FastAPI(
    title="Supply Chain Demand Forecasting API",
    description="API for comparing MLP, GCN, and GAT models for demand forecasting",
    version="0.1.0"
)

# Templates for UI - disable cache to avoid "unhashable type: dict" error
from jinja2 import Environment, FileSystemLoader

template_env = Environment(
    loader=FileSystemLoader(str(Path(__file__).parent / "templates")),
    auto_reload=True,
    cache_size=0  # Disable cache to avoid TypeError: unhashable type: 'dict'
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
DB_PATH = PROJECT_ROOT / "backend" / "runs.db"

# Initialize storage
run_history = RunHistory(DB_PATH)

# Cache for loaded models
model_cache: Dict[str, Any] = {}


# ============ Routes ============

@app.get("/", response_class=HTMLResponse, tags=["ui"])
async def dashboard(request: Request):
    """Main dashboard page."""
    return HTMLResponse(template_env.get_template("index.html").render(request=request, data={}))


@app.get("/ui", response_class=HTMLResponse, tags=["ui"])
async def ui_dashboard(request: Request):
    """UI dashboard (alternative route)."""
    return HTMLResponse(template_env.get_template("index.html").render(request=request, data={}))


@app.get("/health", response_model=HealthResponse, tags=["health"])
async def health():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat()
    )


@app.get("/data/status", response_model=DataStatusResponse, tags=["data"])
async def data_status():
    """Check dataset download status."""
    # Check raw data directory
    raw_files = list(RAW_DIR.glob("*.csv")) + list(RAW_DIR.glob("*.parquet")) + list(RAW_DIR.glob("*.zip"))

    downloaded = bool(raw_files)
    source = None
    row_count = None
    checksum = None

    if downloaded:
        # Check DATA_SOURCES.md for source info
        sources_file = RAW_DIR / "DATA_SOURCES.md"
        if sources_file.exists():
            content = sources_file.read_text()
            if "Synthetic" in content:
                source = "synthetic"
            elif "DataCo" in content:
                source = "dataco"

        # Count rows in primary CSV
        for f in raw_files:
            if f.suffix == ".csv":
                try:
                    import pandas as pd
                    df = pd.read_csv(f, encoding='latin-1', nrows=1000)
                    # Count full rows
                    with open(f, 'r', encoding='latin-1') as fh:
                        row_count = sum(1 for _ in fh) - 1
                    break
                except Exception as e:
                    logger.error(f"Error reading {f}: {e}")

    # Read checksum if available
    checksum_file = RAW_DIR / "CHECKSUMS.txt"
    if checksum_file.exists():
        lines = checksum_file.read_text().strip().split("\n")
        if lines:
            checksum = lines[0].split()[0]

    return DataStatusResponse(
        downloaded=downloaded,
        source=source,
        row_count=row_count,
        checksum=checksum,
        files=[f.name for f in raw_files]
    )


@app.post("/data/download", response_model=DownloadTaskResponse, tags=["data"])
async def start_download(request: DownloadRequest, background_tasks: BackgroundTasks):
    """Start background data download task."""
    task_id = run_history.create_task("download")

    # Run in background
    background_tasks.add_task(
        run_download_task,
        task_id,
        request.source.value,
        request.force
    )

    return DownloadTaskResponse(
        task_id=task_id,
        status="pending",
        progress=0.0,
        message="Download started"
    )


async def run_download_task(task_id: str, source: str, force: bool):
    """Background task for downloading data."""
    try:
        run_history.update_task(task_id, status="downloading", progress=0.1,
                                 message="Starting download...")

        import subprocess
        import sys as sys_module

        cmd = [sys_module.executable, "scripts/download_data.py", "--source", source]
        if force:
            cmd.append("--force")

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

        stdout, stderr = await process.communicate()

        if process.returncode == 0:
            run_history.update_task(task_id, status="completed", progress=1.0,
                                     message="Download completed successfully")
            logger.info(f"Download task {task_id} completed")
        else:
            error_msg = stderr.decode() if stderr else "Unknown error"
            run_history.update_task(task_id, status="failed", message=error_msg)
            logger.error(f"Download task {task_id} failed: {error_msg}")

    except Exception as e:
        logger.error(f"Download task {task_id} error: {e}")
        run_history.update_task(task_id, status="failed", message=str(e))


@app.get("/data/download/{task_id}", response_model=DownloadTaskResponse, tags=["data"])
async def get_download_task(task_id: str):
    """Get download task progress."""
    task = run_history.get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    status = task["status"]
    if status == "completed":
        status = "completed"

    return DownloadTaskResponse(
        task_id=task_id,
        status=status,
        progress=task["progress"],
        message=task["message"]
    )


@app.get("/graph", response_model=GraphResponse, tags=["graph"])
async def get_graph():
    """Get supply chain graph data."""
    nodes_path = PROCESSED_DIR / "nodes.csv"
    edges_path = PROCESSED_DIR / "edges.csv"

    # Fallback to raw
    if not nodes_path.exists():
        nodes_path = RAW_DIR / "nodes.csv"
    if not edges_path.exists():
        edges_path = RAW_DIR / "edges.csv"

    if not nodes_path.exists() or not edges_path.exists():
        raise HTTPException(status_code=404, detail="Graph data not found. Download data first.")

    try:
        import pandas as pd
        nodes_df = pd.read_csv(nodes_path)
        edges_df = pd.read_csv(edges_path)

        nodes = nodes_df.to_dict('records')
        edges = edges_df.to_dict('records')

        return GraphResponse(
            nodes=nodes,
            edges=edges,
            node_count=len(nodes),
            edge_count=len(edges)
        )
    except Exception as e:
        logger.error(f"Error loading graph: {e}")
        raise HTTPException(status_code=500, detail=f"Error loading graph: {str(e)}")


@app.get("/products/{product_id}/history", tags=["products"])
async def get_product_history(product_id: int):
    """Get demand history for a product."""
    # Try to load time series
    ts_path = PROCESSED_DIR / "demand_timeseries.csv"
    if not ts_path.exists():
        raise HTTPException(status_code=404, detail="Time series data not found")

    try:
        import pandas as pd
        df = pd.read_csv(ts_path)

        product_col = "product_id" if "product_id" in df.columns else "Product Id"
        if product_col not in df.columns:
            raise HTTPException(status_code=404, detail="Product column not found")

        product_df = df[df[product_col] == product_id]
        if product_df.empty:
            raise HTTPException(status_code=404, detail=f"Product {product_id} not found")

        return {
            "product_id": product_id,
            "history": product_df.to_dict('records')
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error loading product history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/train", response_model=TrainResponse, tags=["training"])
async def train_model(request: TrainRequest):
    """Start training a model."""
    run_id = run_history.create_run(request.model.value, {
        "epochs": request.epochs,
        "lr": request.lr,
        "batch_size": request.batch_size,
        "window_in": request.window_in,
        "window_out": request.window_out
    })

    run_history.update_run(run_id, status="training")

    return TrainResponse(
        run_id=run_id,
        status="started",
        model=request.model.value,
        timestamp=datetime.now().isoformat()
    )


@app.get("/runs", tags=["training"])
async def list_runs(limit: int = 50):
    """List all training runs."""
    return run_history.list_runs(limit=limit)


@app.get("/runs/{run_id}", response_model=RunResponse, tags=["training"])
async def get_run(run_id: str):
    """Get a specific run."""
    run = run_history.get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")

    return RunResponse(
        run_id=run["run_id"],
        model=run["model"],
        status=run["status"],
        start_time=run["start_time"],
        end_time=run.get("end_time"),
        metrics=run.get("metrics"),
        checkpoint_path=run.get("checkpoint_path")
    )


@app.post("/predict", response_model=PredictResponse, tags=["prediction"])
async def predict(request: PredictRequest):
    """Make predictions using a trained model."""
    # Load model from cache or checkpoint
    model = model_cache.get(request.model.value)
    if model is None:
        raise HTTPException(status_code=404,
                           detail=f"Model {request.model.value} not loaded. Train it first.")

    try:
        # Generate sample predictions
        predictions = {}
        for node_id in request.node_ids:
            # Placeholder prediction
            predictions[str(node_id)] = [0.0] * request.horizon

        return PredictResponse(
            model=request.model.value,
            node_ids=request.node_ids,
            predictions=predictions,
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/disrupt", tags=["disruption"])
async def apply_disruption(request: DisruptRequest):
    """Apply disruption scenario and return impact."""
    try:
        from src.disruption.scenarios import DisruptionSimulator
        import torch
        from torch_geometric.data import Data

        # Create minimal data for simulation
        graph_data = Data(
            x=torch.randn(20, 5),
            edge_index=torch.tensor([[0, 1, 2, 3], [1, 2, 3, 0]]),
            num_nodes=20
        )

        simulator = DisruptionSimulator(seed=42)
        modified, desc = simulator.simulate(
            graph_data,
            request.scenario.value,
            request.severity,
            request.affected_nodes
        )

        return {
            "scenario": request.scenario.value,
            "severity": request.severity,
            "description": desc,
            "affected_nodes": request.affected_nodes or [],
            "impact_summary": {
                "nodes_affected": len(desc.get("affected_node_indices", [])),
                "edges_removed": desc.get("edges_removed", 0),
                "demand_multiplier": desc.get("demand_multiplier", 1.0)
            }
        }
    except Exception as e:
        logger.error(f"Disruption error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/compare", response_model=CompareResponse, tags=["evaluation"])
async def compare_models():
    """Compare all trained models."""
    results_file = ARTIFACTS_DIR / "results.json"
    if not results_file.exists():
        raise HTTPException(status_code=404, detail="No results found. Train models first.")

    try:
        with open(results_file) as f:
            results = json.load(f)

        metrics = {}
        best_model = None
        best_mae = float('inf')

        for model, model_results in results.items():
            if 'seed_results' in model_results and model_results['seed_results']:
                maes = [r.get('mae', float('inf')) for r in model_results['seed_results']]
                rmses = [r.get('rmse', float('inf')) for r in model_results['seed_results']]

                mean_mae = sum(maes) / len(maes)
                mean_rmse = sum(rmses) / len(rmses)

                metrics[model] = {
                    "MAE": mean_mae,
                    "RMSE": mean_rmse,
                    "std_MAE": (max(maes) - min(maes)) / 2 if len(maes) > 1 else 0,
                    "std_RMSE": (max(rmses) - min(rmses)) / 2 if len(rmses) > 1 else 0
                }

                if mean_mae < best_mae:
                    best_mae = mean_mae
                    best_model = model

        return CompareResponse(
            metrics=metrics,
            best_model=best_model or "mlp",
            comparison={
                "best_metric": "MAE",
                "best_model_mae": best_mae
            }
        )
    except Exception as e:
        logger.error(f"Compare error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/data/sources", tags=["data"])
async def get_data_sources():
    """Get data source documentation."""
    sources_file = RAW_DIR / "DATA_SOURCES.md"
    if sources_file.exists():
        return {"content": sources_file.read_text()}

    return {"content": "No data downloaded yet."}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)