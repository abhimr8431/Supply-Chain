#!/usr/bin/env python3
"""
India-specific supply chain graph construction.
Provides real Indian cities, ports, and industrial hubs with geographic coordinates,
plus deterministic supply chain edge generation with guaranteed connectivity.
"""

import math
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import torch

# ============================================================================
# Indian States and Union Territories (28 States + 8 UTs = 36)
# ============================================================================
INDIAN_STATES: List[str] = [
    # 28 States
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand",
    "Karnataka", "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur",
    "Meghalaya", "Mizoram", "Nagaland", "Odisha", "Punjab",
    "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
    "Uttar Pradesh", "Uttarakhand", "West Bengal",
    # 8 Union Territories
    "Andaman and Nicobar Islands", "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu", "Delhi",
    "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry",
]

# Region mappings covering all 36 States/UTs
REGION_TO_STATES: Dict[str, List[str]] = {
    "North": [
        "Chandigarh", "Delhi", "Haryana", "Himachal Pradesh",
        "Jammu and Kashmir", "Ladakh", "Punjab", "Rajasthan",
        "Uttar Pradesh", "Uttarakhand",
    ],
    "South": [
        "Andaman and Nicobar Islands", "Andhra Pradesh", "Karnataka",
        "Kerala", "Lakshadweep", "Puducherry", "Tamil Nadu", "Telangana",
    ],
    "East": [
        "Bihar", "Jharkhand", "Odisha", "West Bengal",
    ],
    "West": [
        "Dadra and Nagar Haveli and Daman and Diu", "Goa", "Gujarat", "Maharashtra",
    ],
    "Central": [
        "Chhattisgarh", "Madhya Pradesh",
    ],
    "Northeast": [
        "Arunachal Pradesh", "Assam", "Manipur", "Meghalaya",
        "Mizoram", "Nagaland", "Sikkim", "Tripura",
    ],
}

# 45 Major Indian Cities (deduplicated, real coordinates & population estimates)
# Sources: Census of India / World Population Review / GeoNames
INDIAN_CITIES: List[Dict] = [
    # West
    {"name": "Mumbai", "lat": 19.0760, "lon": 72.8777, "state": "Maharashtra", "region": "West", "population": 20667656},
    {"name": "Pune", "lat": 18.5204, "lon": 73.8567, "state": "Maharashtra", "region": "West", "population": 5969330},
    {"name": "Ahmedabad", "lat": 23.0225, "lon": 72.5714, "state": "Gujarat", "region": "West", "population": 8230000},
    {"name": "Surat", "lat": 21.1702, "lon": 72.8311, "state": "Gujarat", "region": "West", "population": 4509976},
    {"name": "Nagpur", "lat": 21.1458, "lon": 79.0882, "state": "Maharashtra", "region": "West", "population": 2635000},
    {"name": "Nashik", "lat": 19.9975, "lon": 73.7898, "state": "Maharashtra", "region": "West", "population": 1980000},
    {"name": "Vadodara", "lat": 22.3072, "lon": 73.1812, "state": "Gujarat", "region": "West", "population": 2190000},
    {"name": "Rajkot", "lat": 22.3039, "lon": 70.8022, "state": "Gujarat", "region": "West", "population": 1820000},
    {"name": "Panaji", "lat": 15.4909, "lon": 73.8278, "state": "Goa", "region": "West", "population": 115000},
    # North
    {"name": "Delhi", "lat": 28.6139, "lon": 77.2090, "state": "Delhi", "region": "North", "population": 29100000},
    {"name": "Jaipur", "lat": 26.9124, "lon": 75.7873, "state": "Rajasthan", "region": "North", "population": 4469000},
    {"name": "Lucknow", "lat": 26.8467, "lon": 80.9462, "state": "Uttar Pradesh", "region": "North", "population": 4220000},
    {"name": "Kanpur", "lat": 26.4499, "lon": 80.3319, "state": "Uttar Pradesh", "region": "North", "population": 3000000},
    {"name": "Varanasi", "lat": 25.3176, "lon": 82.9739, "state": "Uttar Pradesh", "region": "North", "population": 1650000},
    {"name": "Agra", "lat": 27.1767, "lon": 78.0081, "state": "Uttar Pradesh", "region": "North", "population": 1950000},
    {"name": "Chandigarh", "lat": 30.7333, "lon": 76.7794, "state": "Chandigarh", "region": "North", "population": 1050000},
    {"name": "Amritsar", "lat": 31.6340, "lon": 74.8723, "state": "Punjab", "region": "North", "population": 1145000},
    {"name": "Ludhiana", "lat": 30.9010, "lon": 75.8573, "state": "Punjab", "region": "North", "population": 1450000},
    {"name": "Jodhpur", "lat": 26.2389, "lon": 73.0243, "state": "Rajasthan", "region": "North", "population": 1480000},
    {"name": "Dehradun", "lat": 30.3165, "lon": 78.0322, "state": "Uttarakhand", "region": "North", "population": 890000},
    {"name": "Srinagar", "lat": 34.0837, "lon": 74.7973, "state": "Jammu and Kashmir", "region": "North", "population": 1120000},
    {"name": "Shimla", "lat": 31.1048, "lon": 77.1734, "state": "Himachal Pradesh", "region": "North", "population": 210000},
    # South
    {"name": "Bangalore", "lat": 12.9716, "lon": 77.5946, "state": "Karnataka", "region": "South", "population": 12765000},
    {"name": "Chennai", "lat": 13.0827, "lon": 80.2707, "state": "Tamil Nadu", "region": "South", "population": 11417210},
    {"name": "Hyderabad", "lat": 17.3850, "lon": 78.4867, "state": "Telangana", "region": "South", "population": 14850000},
    {"name": "Coimbatore", "lat": 11.0168, "lon": 76.9558, "state": "Tamil Nadu", "region": "South", "population": 1936000},
    {"name": "Kochi", "lat": 9.9312, "lon": 76.2673, "state": "Kerala", "region": "South", "population": 2557000},
    {"name": "Thiruvananthapuram", "lat": 8.5241, "lon": 76.9366, "state": "Kerala", "region": "South", "population": 1680000},
    {"name": "Madurai", "lat": 9.9252, "lon": 78.1198, "state": "Tamil Nadu", "region": "South", "population": 1650000},
    {"name": "Visakhapatnam", "lat": 17.6868, "lon": 83.2185, "state": "Andhra Pradesh", "region": "South", "population": 2350000},
    {"name": "Vijayawada", "lat": 16.5062, "lon": 80.6480, "state": "Andhra Pradesh", "region": "South", "population": 1490000},
    {"name": "Mysuru", "lat": 12.2958, "lon": 76.6394, "state": "Karnataka", "region": "South", "population": 1210000},
    {"name": "Mangaluru", "lat": 12.9141, "lon": 74.8560, "state": "Karnataka", "region": "South", "population": 720000},
    # East
    {"name": "Kolkata", "lat": 22.5726, "lon": 88.3639, "state": "West Bengal", "region": "East", "population": 14880000},
    {"name": "Patna", "lat": 25.5941, "lon": 85.1376, "state": "Bihar", "region": "East", "population": 2350000},
    {"name": "Ranchi", "lat": 23.3441, "lon": 85.3096, "state": "Jharkhand", "region": "East", "population": 1420000},
    {"name": "Bhubaneswar", "lat": 20.2961, "lon": 85.8245, "state": "Odisha", "region": "East", "population": 1160000},
    {"name": "Siliguri", "lat": 26.7271, "lon": 88.3953, "state": "West Bengal", "region": "East", "population": 980000},
    # Central
    {"name": "Indore", "lat": 22.7196, "lon": 75.8577, "state": "Madhya Pradesh", "region": "Central", "population": 3345000},
    {"name": "Bhopal", "lat": 23.2599, "lon": 77.4126, "state": "Madhya Pradesh", "region": "Central", "population": 2486000},
    {"name": "Raipur", "lat": 21.2514, "lon": 81.6296, "state": "Chhattisgarh", "region": "Central", "population": 1650000},
    {"name": "Jabalpur", "lat": 23.1815, "lon": 79.9864, "state": "Madhya Pradesh", "region": "Central", "population": 1420000},
    # Northeast
    {"name": "Guwahati", "lat": 26.1445, "lon": 91.7362, "state": "Assam", "region": "Northeast", "population": 1150000},
    {"name": "Agartala", "lat": 23.8315, "lon": 91.2868, "state": "Tripura", "region": "Northeast", "population": 520000},
    {"name": "Imphal", "lat": 24.8170, "lon": 93.9368, "state": "Manipur", "region": "Northeast", "population": 450000},
]

# Major Indian Ports (Ministry of Ports, Shipping and Waterways)
INDIAN_PORTS: List[Dict] = [
    {"name": "JNPT (Nhava Sheva)", "code": "JNPT", "lat": 18.9499, "lon": 72.9512,
     "state": "Maharashtra", "type": "container", "cargo_handling_tons": 60000000},
    {"name": "Mundra Port", "code": "MUN", "lat": 22.8395, "lon": 69.7250,
     "state": "Gujarat", "type": "container", "cargo_handling_tons": 85000000},
    {"name": "Kandla (Deendayal) Port", "code": "KND", "lat": 23.0333, "lon": 70.2167,
     "state": "Gujarat", "type": "general", "cargo_handling_tons": 70000000},
    {"name": "Chennai Port", "code": "CNY", "lat": 13.0827, "lon": 80.2925,
     "state": "Tamil Nadu", "type": "container", "cargo_handling_tons": 50000000},
    {"name": "Visakhapatnam Port", "code": "VSK", "lat": 17.6868, "lon": 83.2833,
     "state": "Andhra Pradesh", "type": "container", "cargo_handling_tons": 65000000},
    {"name": "Kolkata-Haldia Port", "code": "HLH", "lat": 22.0667, "lon": 88.1000,
     "state": "West Bengal", "type": "container", "cargo_handling_tons": 55000000},
    {"name": "Kochi Port", "code": "COK", "lat": 9.9667, "lon": 76.2667,
     "state": "Kerala", "type": "general", "cargo_handling_tons": 35000000},
    {"name": "New Mangalore Port", "code": "IXE", "lat": 12.9279, "lon": 74.8124,
     "state": "Karnataka", "type": "general", "cargo_handling_tons": 40000000},
    {"name": "Tuticorin (V.O.C.) Port", "code": "TCI", "lat": 8.7642, "lon": 78.1850,
     "state": "Tamil Nadu", "type": "mineral", "cargo_handling_tons": 38000000},
]


def build_haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in km between two points on Earth."""
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def build_industrial_hubs() -> List[Dict]:
    """Return 15 major Indian industrial/manufacturing hubs (factory nodes)."""
    return [
        {"name": "Pune-Chakan Hub", "lat": 18.7606, "lon": 73.8636, "state": "Maharashtra", "industry": "Automobile & Engineering", "capacity_tonnes": 550000},
        {"name": "Chennai-Sriperumbudur Hub", "lat": 12.9675, "lon": 79.9419, "state": "Tamil Nadu", "industry": "Electronics & Auto", "capacity_tonnes": 600000},
        {"name": "Gurugram-Manesar Hub", "lat": 28.3587, "lon": 76.9389, "state": "Haryana", "industry": "Automobile & FMCG", "capacity_tonnes": 500000},
        {"name": "Ahmedabad-Sanand Hub", "lat": 22.9900, "lon": 72.3800, "state": "Gujarat", "industry": "Automobile & Pharma", "capacity_tonnes": 420000},
        {"name": "Bengaluru-Peenya Hub", "lat": 13.0285, "lon": 77.5197, "state": "Karnataka", "industry": "Electronics & Precision", "capacity_tonnes": 450000},
        {"name": "Noida Manufacturing Zone", "lat": 28.5355, "lon": 77.3910, "state": "Uttar Pradesh", "industry": "Electronics & Consumer", "capacity_tonnes": 380000},
        {"name": "Hosur Industrial Hub", "lat": 12.7409, "lon": 77.8253, "state": "Tamil Nadu", "industry": "Auto Components & EV", "capacity_tonnes": 320000},
        {"name": "Surat-Hazira Hub", "lat": 21.1130, "lon": 72.6460, "state": "Gujarat", "industry": "Textiles & Petrochem", "capacity_tonnes": 480000},
        {"name": "Hyderabad-Patancheru Hub", "lat": 17.5326, "lon": 78.2642, "state": "Telangana", "industry": "Pharmaceuticals", "capacity_tonnes": 390000},
        {"name": "Jamshedpur-Adityapur Hub", "lat": 22.8046, "lon": 86.2029, "state": "Jharkhand", "industry": "Steel & Heavy Machinery", "capacity_tonnes": 650000},
        {"name": "Haldia Industrial Hub", "lat": 22.0667, "lon": 88.0698, "state": "West Bengal", "industry": "Chemicals & FMCG", "capacity_tonnes": 340000},
        {"name": "Coimbatore-Tiruppur Hub", "lat": 11.1085, "lon": 77.3411, "state": "Tamil Nadu", "industry": "Apparel & Machinery", "capacity_tonnes": 310000},
        {"name": "Baddi-Parwanoo Hub", "lat": 30.9578, "lon": 76.7914, "state": "Himachal Pradesh", "industry": "Pharmaceuticals & FMCG", "capacity_tonnes": 260000},
        {"name": "Pithampur-Indore Hub", "lat": 22.6013, "lon": 75.6961, "state": "Madhya Pradesh", "industry": "Auto & Pharma", "capacity_tonnes": 300000},
        {"name": "Visakhapatnam-Gajuwaka Hub", "lat": 17.6900, "lon": 83.2100, "state": "Andhra Pradesh", "industry": "Steel & Pharma", "capacity_tonnes": 370000},
    ]


def get_region_for_state(state: str) -> str:
    """Return the macro-region for an Indian state or union territory."""
    for region, states in REGION_TO_STATES.items():
        if state in states:
            return region
    return "Central"


def load_india_nodes() -> pd.DataFrame:
    """
    Build the complete Indian supply chain nodes DataFrame.
    Returns columns: id, name, type, lat, lon, state, region, population, capacity, is_synthetic
    """
    nodes: List[Dict] = []
    node_id = 1

    # 1. Markets (45 major Indian cities - real geographic locations)
    for city in INDIAN_CITIES:
        nodes.append({
            "id": node_id,
            "name": city["name"],
            "type": "market",
            "lat": city["lat"],
            "lon": city["lon"],
            "state": city["state"],
            "region": city["region"],
            "population": city["population"],
            "capacity": city["population"] / 100.0,
            "is_synthetic": False,
        })
        node_id += 1

    # 2. Ports (9 major Indian ports - real geographic locations)
    for port in INDIAN_PORTS:
        nodes.append({
            "id": node_id,
            "name": port["name"],
            "type": "port",
            "lat": port["lat"],
            "lon": port["lon"],
            "state": port["state"],
            "region": get_region_for_state(port["state"]),
            "population": 0,
            "capacity": port["cargo_handling_tons"],
            "is_synthetic": False,
        })
        node_id += 1

    # 3. Factories (15 real industrial hubs; supply-chain capacity/links synthetic)
    for hub in build_industrial_hubs():
        nodes.append({
            "id": node_id,
            "name": hub["name"],
            "type": "factory",
            "lat": hub["lat"],
            "lon": hub["lon"],
            "state": hub["state"],
            "region": get_region_for_state(hub["state"]),
            "population": 0,
            "capacity": hub["capacity_tonnes"],
            "is_synthetic": True,
        })
        node_id += 1

    # 4. Warehouses / Distribution Centers (12 strategic logistics hubs)
    warehouse_locations = [
        {"name": "Bhiwandi Logistics Park", "lat": 19.2813, "lon": 73.0483, "state": "Maharashtra", "capacity": 120000},
        {"name": "Delhi NCR Kundli DC", "lat": 28.8825, "lon": 77.1160, "state": "Haryana", "capacity": 130000},
        {"name": "Bengaluru Nelamangala DC", "lat": 13.0998, "lon": 77.3924, "state": "Karnataka", "capacity": 100000},
        {"name": "Chennai Red Hills DC", "lat": 13.1930, "lon": 80.1844, "state": "Tamil Nadu", "capacity": 95000},
        {"name": "Hyderabad Shamshabad DC", "lat": 17.2543, "lon": 78.4071, "state": "Telangana", "capacity": 90000},
        {"name": "Kolkata Dankuni DC", "lat": 22.6716, "lon": 88.2943, "state": "West Bengal", "capacity": 95000},
        {"name": "Ahmedabad Changodar DC", "lat": 22.9225, "lon": 72.4418, "state": "Gujarat", "capacity": 85000},
        {"name": "Nagpur MIHAN Central DC", "lat": 21.0680, "lon": 79.0480, "state": "Maharashtra", "capacity": 110000},
        {"name": "Indore Dewas Naka DC", "lat": 22.7755, "lon": 75.9102, "state": "Madhya Pradesh", "capacity": 75000},
        {"name": "Jaipur Bagru DC", "lat": 26.8142, "lon": 75.5453, "state": "Rajasthan", "capacity": 70000},
        {"name": "Lucknow Transport Nagar DC", "lat": 26.7749, "lon": 80.8856, "state": "Uttar Pradesh", "capacity": 80000},
        {"name": "Guwahati Amingaon DC", "lat": 26.1856, "lon": 91.6626, "state": "Assam", "capacity": 60000},
    ]
    for wh in warehouse_locations:
        nodes.append({
            "id": node_id,
            "name": wh["name"],
            "type": "warehouse",
            "lat": wh["lat"],
            "lon": wh["lon"],
            "state": wh["state"],
            "region": get_region_for_state(wh["state"]),
            "population": 0,
            "capacity": wh["capacity"],
            "is_synthetic": True,
        })
        node_id += 1

    # 5. Suppliers (8 raw-material regions with accurate coordinates)
    supplier_regions = [
        {"name": "Korba-Chhattisgarh Minerals", "lat": 22.3595, "lon": 82.7501, "state": "Chhattisgarh", "capacity": 400000},
        {"name": "Keonjhar-Odisha Iron & Ore", "lat": 21.6290, "lon": 85.5817, "state": "Odisha", "capacity": 450000},
        {"name": "Udaipur-Rajasthan Minerals", "lat": 24.5854, "lon": 73.7125, "state": "Rajasthan", "capacity": 300000},
        {"name": "Jamnagar-Gujarat Petrochem", "lat": 22.4707, "lon": 70.0577, "state": "Gujarat", "capacity": 500000},
        {"name": "Kottayam-Kerala Rubber & Spices", "lat": 9.5916, "lon": 76.5222, "state": "Kerala", "capacity": 250000},
        {"name": "Ludhiana-Punjab Agro Hub", "lat": 30.9010, "lon": 75.8573, "state": "Punjab", "capacity": 350000},
        {"name": "Dhanbad-Jharkhand Coal & Steel", "lat": 23.7957, "lon": 86.4304, "state": "Jharkhand", "capacity": 420000},
        {"name": "Dibrugarh-Assam Tea & Petro", "lat": 27.4728, "lon": 94.9120, "state": "Assam", "capacity": 220000},
    ]
    for supp in supplier_regions:
        nodes.append({
            "id": node_id,
            "name": supp["name"],
            "type": "supplier",
            "lat": supp["lat"],
            "lon": supp["lon"],
            "state": supp["state"],
            "region": get_region_for_state(supp["state"]),
            "population": 0,
            "capacity": supp["capacity"],
            "is_synthetic": True,
        })
        node_id += 1

    return pd.DataFrame(nodes)


def _add_edge(
    edges: List[Dict],
    seen: set,
    src_row: pd.Series,
    dst_row: pd.Series,
    relationship: str,
    transport_mode: str,
    speed_km_per_day: float,
    rng: np.random.Generator,
    cap_low: float = 0.5,
    cap_high: float = 1.0,
) -> None:
    """Append a directed supply chain edge if not already present."""
    src_id = int(src_row["id"])
    dst_id = int(dst_row["id"])
    if src_id == dst_id or (src_id, dst_id, relationship) in seen:
        return
    seen.add((src_id, dst_id, relationship))
    dist = build_haversine_distance(src_row["lat"], src_row["lon"], dst_row["lat"], dst_row["lon"])
    lead_time = max(1, int(round(dist / speed_km_per_day)))
    edges.append({
        "source_id": src_id,
        "target_id": dst_id,
        "distance_km": round(dist, 2),
        "lead_time_days": lead_time,
        "transport_mode": transport_mode,
        "capacity_share": round(float(rng.uniform(cap_low, cap_high)), 3),
        "relationship": relationship,
    })


def load_india_edges(seed: int = 42) -> pd.DataFrame:
    """
    Build supply chain edges with Haversine distances, lead times, and transport modes.
    Guarantees zero isolated nodes.
    """
    rng = np.random.default_rng(seed)
    nodes_df = load_india_nodes()

    suppliers = nodes_df[nodes_df["type"] == "supplier"]
    factories = nodes_df[nodes_df["type"] == "factory"]
    warehouses = nodes_df[nodes_df["type"] == "warehouse"]
    ports = nodes_df[nodes_df["type"] == "port"]
    markets = nodes_df[nodes_df["type"] == "market"]

    edges: List[Dict] = []
    seen: set = set()

    # 1. Supplier -> nearest 3 factories
    for _, supp in suppliers.iterrows():
        dists = factories.apply(
            lambda f: build_haversine_distance(supp["lat"], supp["lon"], f["lat"], f["lon"]),
            axis=1,
        )
        nearest_idx = dists.nsmallest(3).index
        for idx in nearest_idx:
            fact = factories.loc[idx]
            d = dists.loc[idx]
            mode = "road" if d < 400 else "rail"
            _add_edge(edges, seen, supp, fact, "supplies", mode, 250.0, rng, 0.6, 1.0)

    # 2. Factory -> nearest 2 warehouses (plus Nagpur central DC if within 900km)
    for _, fact in factories.iterrows():
        dists = warehouses.apply(
            lambda w: build_haversine_distance(fact["lat"], fact["lon"], w["lat"], w["lon"]),
            axis=1,
        )
        for idx in dists.nsmallest(2).index:
            wh = warehouses.loc[idx]
            d = dists.loc[idx]
            mode = "road" if d < 350 else "rail"
            _add_edge(edges, seen, fact, wh, "distributes", mode, 300.0, rng, 0.7, 1.0)

    # 3. Warehouse -> markets (within 600km, plus guarantee every market has >=1 warehouse)
    for _, market in markets.iterrows():
        dists = warehouses.apply(
            lambda w: build_haversine_distance(w["lat"], w["lon"], market["lat"], market["lon"]),
            axis=1,
        )
        selected = dists[dists <= 600].index.tolist()
        if not selected:
            selected = [dists.idxmin()]
        for idx in selected:
            wh = warehouses.loc[idx]
            d = dists.loc[idx]
            mode = "road" if d < 700 else "air"
            _add_edge(edges, seen, wh, market, "retails", mode, 350.0, rng, 0.5, 1.0)

    # 4. Port -> nearest 2 factories and nearest 2 warehouses + nearby coastal markets
    for _, port in ports.iterrows():
        f_dists = factories.apply(
            lambda f: build_haversine_distance(port["lat"], port["lon"], f["lat"], f["lon"]),
            axis=1,
        )
        for idx in f_dists.nsmallest(2).index:
            _add_edge(edges, seen, port, factories.loc[idx], "port_supply", "rail", 280.0, rng, 0.5, 0.9)

        w_dists = warehouses.apply(
            lambda w: build_haversine_distance(port["lat"], port["lon"], w["lat"], w["lon"]),
            axis=1,
        )
        for idx in w_dists.nsmallest(2).index:
            _add_edge(edges, seen, port, warehouses.loc[idx], "port_import", "road", 300.0, rng, 0.5, 0.9)

        m_dists = markets.apply(
            lambda m: build_haversine_distance(port["lat"], port["lon"], m["lat"], m["lon"]),
            axis=1,
        )
        for idx in m_dists[m_dists <= 500].index:
            _add_edge(edges, seen, port, markets.loc[idx], "connected_to_port", "sea", 450.0, rng, 0.4, 0.8)

    # 5. Market <-> Market (regional neighbors within 550km)
    market_records = markets.to_dict("records")
    for i in range(len(market_records)):
        for j in range(i + 1, len(market_records)):
            m1, m2 = market_records[i], market_records[j]
            d = build_haversine_distance(m1["lat"], m1["lon"], m2["lat"], m2["lon"])
            if d < 550 and m1["region"] == m2["region"]:
                _add_edge(
                    edges, seen,
                    pd.Series(m1), pd.Series(m2),
                    "trade_partner", "road", 400.0, rng, 0.3, 0.7,
                )

    return pd.DataFrame(edges)


def build_india_graph(seed: int = 42) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Build complete India supply chain graph (nodes_df, edges_df)."""
    nodes_df = load_india_nodes()
    edges_df = load_india_edges(seed=seed)
    return nodes_df, edges_df


def build_india_node_features(nodes_df: pd.DataFrame) -> torch.Tensor:
    """Build static node feature matrix [N, F] for PyG from India nodes."""
    n = len(nodes_df)
    types = sorted(nodes_df["type"].unique())
    type_to_idx = {t: i for i, t in enumerate(types)}
    type_onehot = torch.zeros(n, len(types), dtype=torch.float)
    for i, t in enumerate(nodes_df["type"]):
        type_onehot[i, type_to_idx[t]] = 1.0

    lat_norm = torch.tensor((nodes_df["lat"].values - 8.0) / (37.0 - 8.0), dtype=torch.float).unsqueeze(1)
    lon_norm = torch.tensor((nodes_df["lon"].values - 68.0) / (97.0 - 68.0), dtype=torch.float).unsqueeze(1)

    pop = nodes_df["population"].fillna(0).values.astype(float) if "population" in nodes_df.columns else np.zeros(n)
    pop_max = pop.max() if pop.max() > 0 else 1.0
    pop_norm = torch.tensor(pop / pop_max, dtype=torch.float).unsqueeze(1)

    regions = sorted(nodes_df["region"].unique())
    region_to_idx = {r: i for i, r in enumerate(regions)}
    region_onehot = torch.zeros(n, len(regions), dtype=torch.float)
    for i, r in enumerate(nodes_df["region"]):
        region_onehot[i, region_to_idx[r]] = 1.0

    x = torch.cat([type_onehot, lat_norm, lon_norm, pop_norm, region_onehot], dim=1)
    return torch.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)


if __name__ == "__main__":
    nodes_df, edges_df = build_india_graph()
    print(f"Nodes: {len(nodes_df)} | Types: {nodes_df['type'].value_counts().to_dict()}")
    print(f"Edges: {len(edges_df)} | Relationships: {edges_df['relationship'].value_counts().to_dict()}")
    x = build_india_node_features(nodes_df)
    print(f"Static feature tensor shape: {x.shape}")
