from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()

class DisruptionRequest(BaseModel):
    scenario: str
    severity: float
    region: str = None
    nodes: list = None

@router.post("/disrupt/india-monsoon")
async def apply_monsoon_disruption(request: DisruptionRequest):
    """Apply India-specific monsoon flood disruption"""
    pass  # Implementation

@router.post("/disrupt/india-port")
async def apply_port_strike(request: DisruptionRequest):
    """Apply port strike disruption"""
    pass  # Implementation

@router.get("/disrupt/scenarios/india")
async def list_india_scenarios():
    """List India-specific disruption scenarios"""
    return {"scenarios": ["monsoon_flood", "port_strike", "regional_demand_drop", "festival_demand_spike"]}