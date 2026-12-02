#!/usr/bin/env python3
"""
Pydantic schemas for FastAPI.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum


class DataType(str, Enum):
    REAL = "dataco"
    SYNTHETIC = "synthetic"
    INDIA = "india"


class ModelType(str, Enum):
    MLP = "mlp"
    GCN = "gcn"
    GAT = "gat"


class DisruptionType(str, Enum):
    FACTORY_CAPACITY = "factory_capacity"
    SUPPLY_LINK = "supply_link"
    DEMAND_SHOCK = "demand_shock"
    PORT_CLOSURE = "port_closure"
    MONSOON_FLOOD = "monsoon_flood"
    FESTIVAL_SHOCK = "festival_shock"
    COMBINED = "combined"


class NodeType(str, Enum):
    MARKET = "market"
    FACTORY = "factory"
    WAREHOUSE = "warehouse"
    PORT = "port"
    SUPPLIER = "supplier"


class Region(str, Enum):
    NORTH = "North"
    SOUTH = "South"
    EAST = "East"
    WEST = "West"
    CENTRAL = "Central"
    NORTHEAST = "Northeast"


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    timestamp: str
    version: str = "1.0.0-india"


class DataStatusResponse(BaseModel):
    """Data status response."""
    downloaded: bool
    source: Optional[str] = None
    row_count: Optional[int] = None
    checksum: Optional[str] = None
    files: List[str] = []
    nodes_count: Optional[int] = None
    edges_count: Optional[int] = None


class DownloadRequest(BaseModel):
    """Download request body."""
    source: DataType = DataType.INDIA
    force: bool = False


class DownloadStatus(str, Enum):
    PENDING = "pending"
    DOWNLOADING = "downloading"
    VALIDATING = "validating"
    COMPLETED = "completed"
    FAILED = "failed"


class DownloadTaskResponse(BaseModel):
    """Download task response."""
    task_id: str
    status: DownloadStatus
    progress: float = 0.0
    message: Optional[str] = None


class TrainRequest(BaseModel):
    """Training request body."""
    model: ModelType
    epochs: int = Field(default=100, ge=1, le=1000)
    lr: float = Field(default=0.001, gt=0)
    batch_size: int = Field(default=32, ge=1)
    window_in: int = Field(default=12, ge=1)
    window_out: int = Field(default=4, ge=1)


class TrainResponse(BaseModel):
    """Training response."""
    run_id: str
    status: str
    model: str
    timestamp: str


class PredictRequest(BaseModel):
    """Prediction request body."""
    model: ModelType
    node_ids: List[int]
    horizon: int = Field(default=4, ge=1, le=26)
    include_features: List[str] = Field(default_factory=lambda: ["lag_1", "lag_2", "rolling_mean"])


class PredictResponse(BaseModel):
    """Prediction response."""
    model: str
    node_ids: List[int]
    predictions: Dict[str, List[float]]  # node_id -> [h horizon values]
    timestamp: str


class DisruptRequest(BaseModel):
    """Disruption request body."""
    scenario: DisruptionType
    severity: float = Field(default=0.5, ge=0.0, le=1.0)
    affected_nodes: Optional[List[int]] = None
    node_names: Optional[List[str]] = None
    duration_weeks: int = Field(default=4, ge=1, le=52)


class CompareResponse(BaseModel):
    """Comparison response for models."""
    metrics: Dict[str, Dict[str, float]]  # model -> metric -> value
    best_model: str
    comparison: Dict[str, Any]


class GraphResponse(BaseModel):
    """Graph data response."""
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]
    node_count: int
    edge_count: int


class RunResponse(BaseModel):
    """Training run response."""
    run_id: str
    model: str
    status: str
    start_time: str
    end_time: Optional[str] = None
    metrics: Optional[Dict[str, float]] = None
    checkpoint_path: Optional[str] = None


# India-specific schemas
class FutureForecastRequest(BaseModel):
    """Future forecast request body."""
    area: str  # State or city name
    level: str = Field(default="state", pattern="^(state|city)$")  # state or city level
    horizon: int = Field(default=12, ge=4, le=26)  # 4, 8, 12, or 26 weeks
    model: Optional[ModelType] = None
    include_uncertainty: bool = True


class FutureForecastResponse(BaseModel):
    """Future forecast response."""
    area: str
    level: str
    horizon: int
    forecast: List[float]  # Point forecasts
    lower_band: Optional[List[float]] = None  # Lower confidence bound
    upper_band: Optional[List[float]] = None  # Upper confidence bound
    growth_pct: float  # Growth vs previous period
    risk_score: float  # Volatility + disruption exposure
    peak_weeks: List[int]  # Weeks with highest demand
    insights: List[str]  # Auto-generated insights
    is_synthetic: bool = True  # Mark as synthetic demand


class RegionRankingResponse(BaseModel):
    """Region ranking response."""
    rankings: List[Dict[str, Any]]  # region -> metrics
    by_growth: List[str]
    by_risk: List[str]
    by_disruption_sensitivity: List[str]