# Supply Chain Demand Forecasting and Disruption Analysis

**Comparing MLP, GCN, and GAT for product demand forecasting under normal and simulated disruption conditions.**

## Overview

This project implements an end-to-end machine learning pipeline for supply chain demand forecasting, comparing:
- **MLP**: Multi-layer perceptron (baseline, ignores graph structure)
- **GCN**: Graph Convolutional Network (propagates information via message passing)
- **GAT**: Graph Attention Network (learnable attention weights on edges)

## Project Structure

```
supply-chain-gnn/
├── README.md
├── Makefile                  # make data | train | api | ui
├── requirements.txt
├── .gitignore
├── configs/                  # YAML configuration files
│   ├── data.yaml            # Dataset configuration
│   ├── model.yaml           # Model hyperparameters
│   └── disruption.yaml      # Disruption scenarios
├── scripts/
│   └── download_data.py     # Phase 0: Dataset download
├── data/
│   ├── raw/                 # Downloaded data (CSV/Parquet)
│   └── processed/           # Processed graphs and features
├── src/
│   ├── data/                 # Data loading and preprocessing
│   ├── graph/                # Graph construction
│   ├── models/               # MLP, GCN, GAT implementations
│   ├── training/             # Training loop with early stopping
│   ├── disruption/           # Disruption simulation
│   ├── evaluation/           # Metrics and comparison
│   └── utils/                # Logging, seeds
├── backend/                  # FastAPI API
├── frontend/                  # React/Vite UI
├── tests/                    # Pytest tests
└── artifacts/                # Model checkpoints and results
```

## Quick Start

### Prerequisites
- Python 3.10+
- pip or conda

### Installation

```bash
# Clone and install
cd supply-chain-gnn
pip install -r requirements.txt

# Or using make
make install
```

### Data Download

```bash
# Download real DataCo dataset
make data

# Or with force re-download
make data-force

# Use synthetic data (fallback)
python scripts/download_data.py --source synthetic

# Dry run check connectivity and credentials
make data  # first, to verify setup
```

**Note on DataCo Dataset**: The dataset contains order-level data from DataCo. No explicit supplier/factory network exists in the original data - synthetic graph nodes (factories, suppliers) are generated deterministically to enable GNN experiments. See `data/raw/DATA_SOURCES.md` after download.

### Model Training

```bash
# Train all models
python -m src.training.train

# Or with make
make train
```

## API Usage

### Backend (FastAPI)

```bash
make api
# Opens at http://localhost:8000
# Swagger UI at http://localhost:8000/docs
```

Key endpoints:
- `GET /health` - Health check
- `GET /data/status` - Dataset status
- `POST /data/download` - Trigger download
- `GET /graph` - Get graph data
- `POST /train` - Start training
- `POST /predict` - Run inference
- `POST /disrupt` - Apply disruption scenario

### Frontend (React/Vite)

```bash
make ui
# Opens at http://localhost:5173
```

Pages:
1. Dashboard - Summary cards
2. Data Setup - Download status
3. Data Explorer - Time series viewer
4. Supply Chain Graph - Interactive network view
5. Model Training - Hyperparameter tuning
6. Forecast - Compare model predictions
7. Disruption Lab - Scenario simulation
8. Comparison Report - Results tables
9. About - Methodology

## Disruption Scenarios

Four disruption types can be applied to the test period:

| Scenario | Description | Severity Range |
|----------|-------------|----------------|
| factory_capacity | Factory capacity reduction (propagated to products) | 0.20 - 0.80 |
| supply_link | Remove supplier->factory edges | 0.10 - 0.50 |
| demand_shock | Demand spike/drop on products | 0.5 - 2.0x |
| combined | Factory capacity + demand shock | parameterized |

## Configuration

All hyperparameters are in YAML files under `configs/`:

- `data.yaml`: Dataset paths, column names, synthetic parameters
- `model.yaml`: Window sizes, learning rate, architecture dims
- `disruption.yaml`: Scenario definitions, severity levels

## Evaluation

Metrics computed:
- MAE (Mean Absolute Error)
- RMSE (Root Mean Squared Error)
- MAPE (Mean Absolute Percentage Error)
- sMAPE (Symmetric MAPE)

Statistical significance: Wilcoxon signed-rank test across 5 seeds.

## Synthetic Data

When real data is unavailable, the generator creates:
- 50-200 products across 10 categories
- 5+ years of weekly demand with trend, seasonality, promotions
- Propagated noise and demand correlation patterns

## Graph Construction

Nodes: Products (real), Markets (real), Factories (synthetic), Suppliers (synthetic)

Edges:
- Product-Product: Co-occurrence in orders, same category/department
- Product-Factory: Synthetic overlay connection
- Factory-Supplier: Synthetic supply chain

## Results

See `artifacts/` for:
- Model checkpoints (`best_*.pt`)
- Training curves (`train_history.json`)
- Evaluation results (`results.csv`)

## Testing

```bash
# Run all tests
make test

# With coverage
make test-cov
```

## Docker

```bash
docker compose build
docker compose up -d
```

## License

CC0 1.0 Universal (Public Domain Dedication) for the DataCo dataset.
MIT License for this project's code.

## Acknowledgments

- Dataset: DataCo Smart Supply Chain for Big Data Analysis (Kaggle)
- Real graph nodes: Products, Markets (from order data)
- Synthetic overlay: Factories, Suppliers (generated for experimentation)