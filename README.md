# India Supply Chain Demand Forecasting and Disruption Analysis

**Comparing MLP, GCN, and GAT for product demand forecasting under normal and simulated disruption conditions using real Indian geographic data.**

## Overview

This project implements an end-to-end machine learning pipeline for supply chain demand forecasting in the Indian context, comparing:
- **MLP**: Multi-layer perceptron (baseline, ignores graph structure)
- **GCN**: Graph Convolutional Network (propagates information via message passing)
- **GAT**: Graph Attention Network (learnable attention weights on edges)

## Data Sources

**Primary: India-Specific Graph Data (Synthetic demand, Real geography)**
- 45+ Indian cities (markets) with real coordinates
- 15 factory locations at actual industrial hubs
- 8 supplier regions for raw materials
- 9 major ports (JNPT, Mundra, Chennai, etc.)
- 10 strategic warehouses (DCs)

**Data Source Classification:**
| Component | Source | Notes |
|-----------|--------|-------|
| Node locations | **Real** | Based on actual Indian cities, ports, industrial hubs |
| Edge distances | **Real** | Calculated via Haversine formula from coordinates |
| Demand data | **Synthetic** | Generated with India-specific seasonality |
| Graph structure | **Synthetic** | Modeled from supply chain topology |

**India-Specific Demand Patterns:**
- Festival effects: Diwali (2.0x), Eid (1.5x), Holi (1.2x), etc.
- Monsoon impacts: June-September demand variations
- Regional growth: South (10%), West (9%), North (8%), East (7%), Central (6%)

See `data/raw/DATA_SOURCES.md` for detailed data documentation.

## Project Structure

```
india-supply-chain-gnn/
├── README.md
├── Makefile                  # make data | train | api | ui
├── requirements.txt
├── .gitignore
├── configs/                  # YAML configuration files
│   ├── data.yaml            # Dataset configuration (India-focused)
│   ├── data_india.yaml      # India-specific geographic data
│   ├── model.yaml           # Model hyperparameters
│   └── disruption.yaml      # Disruption scenarios
├── scripts/
│   └── download_data.py     # Phase 0: Dataset download/generation
├── data/
│   ├── raw/                 # Downloaded/generated data (CSV/Parquet)
│   └── processed/           # Processed graphs and features
├── src/
│   ├── data/                 # Data loading and preprocessing
│   ├── graph/                # Graph construction (includes india_graph.py)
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
- Node.js 18+ (for frontend)

### Installation

```bash
# Clone and install
cd india-supply-chain-gnn
pip install -r requirements.txt

# Or using make
make install
```

### Data Download

```bash
# Generate India-specific graph data (recommended)
make data

# Or explicitly for India data
python scripts/download_data.py --source india

# Use generic synthetic data (fallback)
python scripts/download_data.py --source synthetic

# Dry run check connectivity and credentials
make data  # first, to verify setup
```

**Note:** The India dataset uses synthetic demand data with realistic Indian patterns, but real geographic locations for all nodes.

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
- `GET /geo/states` - Get state boundaries as GeoJSON
- `GET /geo/nodes` - Get supply chain nodes
- `GET /graph` - Get full graph data
- `POST /train` - Start training
- `POST /predict` - Run inference
- `POST /disrupt` - Apply disruption scenario

### Frontend (React/Vite)

```bash
make ui
# Opens at http://localhost:5173
```

Pages:
1. Landing/Hero - 3D rotating India globe
2. Dashboard - Summary cards and KPIs
3. India 3D Map - deck.gl interactive map with forecasts
4. Supply Chain Graph - 3D force-directed network
5. Forecast Studio - Compare model predictions
6. Disruption Lab - Scenario simulation
7. Future Analysis - Region rankings and insights
8. Model Training - Hyperparameter tuning
9. Data Setup - Download status
10. About - Methodology

## Disruption Scenarios

Four disruption types can be applied to the test period:

| Scenario | Description | Severity Range |
|----------|-------------|----------------|
| factory_capacity | Factory capacity reduction (propagated to products) | 0.20 - 0.80 |
| supply_link | Remove supplier->factory edges | 0.10 - 0.50 |
| port_closure | Close a major port (JNPT, Chennai, etc.) | 0.50 - 1.00 |
| demand_shock | Demand spike/drop on products | 0.5 - 2.0x |
| monsoon_impact | Regional monsoon demand reduction | 0.10 - 0.30 |
| combined | Multiple disruptions combined | parameterized |

## Configuration

All hyperparameters are in YAML files under `configs/`:

- `data.yaml`: Dataset paths, column names, synthetic parameters
- `data_india.yaml`: Indian cities, ports, industrial hubs, festivals
- `model.yaml`: Window sizes, learning rate, architecture dims
- `disruption.yaml`: Scenario definitions, severity levels

## Model Architecture

### MLP (Baseline)
- 3 linear layers (64 → 128 → horizon)
- BatchNorm, ReLU, Dropout 0.2
- Ignores graph structure

### GCN
- 3 GCNConv layers (64 hidden)
- LayerNorm, ReLU, Dropout
- Message passing aggregation

### GAT
- 2 GATConv layers with 8 attention heads
- LayerNorm, ReLU, Dropout
- Learnable attention weights

## Evaluation

Metrics computed:
- MAE (Mean Absolute Error) - primary
- RMSE (Root Mean Squared Error) - primary
- MAPE (Mean Absolute Percentage Error)
- sMAPE (Symmetric MAPE)

Statistical significance: Wilcoxon signed-rank test across 5 seeds (42-46).

## Supply Chain Graph

**Nodes (with real coordinates):**
- Markets: 45+ Indian cities (Mumbai, Delhi, Bangalore, Chennai, Kolkata, Hyderabad, Pune, etc.)
- Factories: 15 industrial hubs (Pune-Chakan, Chennai-Sriperumbudur, Gurugram-Manesar, etc.)
- Warehouses: 10 logistics centers (Mumbai DC, Delhi NCR, Bengaluru DC, etc.)
- Ports: 9 major ports (JNPT, Mundra, Chennai, Visakhapatnam, Kolkata-Haldia, Kochi, Tuticorin, etc.)
- Suppliers: 8 raw material regions

**Edges:**
- supplier → factory (raw materials)
- factory → warehouse (manufacturing)
- warehouse → market (distribution)
- port ↔ market (trade)
- market ↔ market (regional trade)

All edge distances computed via Haversine formula from real coordinates.

## Results

See `artifacts/` for:
- Model checkpoints (`best_*.pt`)
- Training curves (`train_history.json`)
- Evaluation results (`results.csv`, `comparison.csv`)
- Future forecasts (`future_forecast_*.parquet`)

## Testing

```bash
# Run all tests
make test

# Run India-specific tests
pytest tests/test_india_graph.py -v

# With coverage
make test-cov
```

## Docker

```bash
docker compose build
docker compose up -d
```

## License

MIT License for this project's code and synthetic data generation.

## Acknowledgments

- Geographic data: Government of India, Census of India 2011
- Industrial hubs: Industry reports, government data
- City coordinates: Wikipedia, World Population Review
- Port data: Ministry of Shipping, Government of India

## Data Source Classification

**This project generates synthetic demand data because:**
1. No suitable public Indian retail sales dataset was available
2. Real geographic locations (cities, ports, industrial hubs) are used for all nodes
3. Demand patterns include India-specific seasonality (festivals, monsoons)
4. All synthetic aspects are clearly labeled in data files and documentation

The graph structure is synthetic but based on realistic supply chain topology connecting real Indian locations.