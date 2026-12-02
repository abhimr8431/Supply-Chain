#!/usr/bin/env python3
"""
Tests for India-specific supply chain graph construction.
Tests for geographic validity, Indian node types, and realistic attributes.

These tests verify:
1. Node types and geographic validity
2. Haversine distance calculations
3. Edge connectivity
4. Feature matrix construction
"""

import pytest
import pandas as pd
import torch
from pathlib import Path
import tempfile
import sys
import json
import math

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.graph.india_graph import (
    load_india_nodes,
    load_india_edges,
    build_india_node_features,
    build_haversine_distance,
    build_industrial_hubs,
    INDIAN_STATES,
    INDIAN_CITIES,
    INDIAN_PORTS
)


class TestIndianNodeTypes:
    """Tests for Indian supply chain node types."""

    def test_indian_states_defined(self):
        """Test that Indian states are properly defined."""
        assert len(INDIAN_STATES) > 25, "Should have 25+ Indian states/UTs"
        assert "Maharashtra" in INDIAN_STATES
        assert "Tamil Nadu" in INDIAN_STATES
        assert "Karnataka" in INDIAN_STATES
        assert "West Bengal" in INDIAN_STATES

    def test_indian_cities_have_coordinates(self):
        """Test that Indian cities have lat/long coordinates."""
        for city_data in INDIAN_CITIES:
            assert "name" in city_data, "City should have name"
            assert "lat" in city_data, f"{city_data['name']} should have latitude"
            assert "lon" in city_data, f"{city_data['name']} should have longitude"
            lat = city_data["lat"]
            lon = city_data["lon"]
            # India is roughly bounded: 8-37°N, 68-97°E
            assert 8 <= lat <= 37, f"{city_data['name']} lat {lat} out of India range"
            assert 68 <= lon <= 97, f"{city_data['name']} lon {lon} out of India range"

    def test_indian_ports_defined(self):
        """Test that major Indian ports are defined."""
        assert len(INDIAN_PORTS) >= 7, "Should have 7+ major Indian ports"
        port_names = [p["name"] for p in INDIAN_PORTS]
        # Key ports that should exist
        important_ports = ["JNPT", "Mundra", "Chennai", "Visakhapatnam", "Kolkata"]
        for port in important_ports:
            # Check if port is in port_names
            found = any(port.lower() in p.lower() for p in port_names)
            assert found, f"Key port {port} should be in INDIAN_PORTS"

    def test_industrial_hubs_real_locations(self):
        """Test that industrial hubs are in real locations."""
        hubs = build_industrial_hubs()
        for hub in hubs:
            assert "name" in hub
            assert "lat" in hub
            assert "lon" in hub
            assert "state" in hub
            assert 8 <= hub["lat"] <= 37, f"Hub {hub['name']} lat out of range"
            assert 68 <= hub["lon"] <= 97, f"Hub {hub['name']} lon out of range"


class TestHaversineDistance:
    """Tests for geographic distance calculations."""

    def test_haversine_same_point(self):
        """Test that distance from a point to itself is 0."""
        dist = build_haversine_distance(20.0, 70.0, 20.0, 70.0)
        assert dist == pytest.approx(0.0, abs=0.01)

    def test_haversine_known_distance(self):
        """Test known distance between Delhi and Mumbai."""
        # Delhi (~28.6, 77.2) to Mumbai (~19.1, 72.9)
        delhi_lat, delhi_lon = 28.6139, 77.2090
        mumbai_lat, mumbai_lon = 19.0760, 72.8777
        dist = build_haversine_distance(delhi_lat, delhi_lon, mumbai_lat, mumbai_lon)
        # Approximate distance is ~1200-1300 km
        assert 1100 < dist < 1500, f"Delhi-Mumbai distance {dist}km seems wrong"

    def test_haversine_longer_distance(self):
        """Test longer distance across India."""
        # Chennai (~13.1, 80.3) to Delhi (~28.6, 77.2)
        chennai_lat, chennai_lon = 13.0827, 80.2707
        delhi_lat, delhi_lon = 28.6139, 77.2090
        dist = build_haversine_distance(chennai_lat, chennai_lon, delhi_lat, delhi_lon)
        # Great-circle (Haversine) distance is ~1756 km
        assert 1700 < dist < 1900, f"Chennai-Delhi distance {dist}km seems wrong"


class TestIndiaNodeLoader:
    """Tests for loading India-specific node data."""

    def test_nodes_dataframe_columns(self):
        """Test that nodes DataFrame has expected columns."""
        df = load_india_nodes()
        expected_cols = ["id", "name", "type", "lat", "lon", "state", "region"]
        for col in expected_cols:
            assert col in df.columns, f"Nodes DataFrame should have {col} column"

    def test_nodes_have_valid_latlon(self):
        """Test that all nodes have valid latitude/longitude within India."""
        df = load_india_nodes()
        for _, row in df.iterrows():
            assert 8 <= row["lat"] <= 37, f"Node {row['name']} lat {row['lat']} out of India range"
            assert 68 <= row["lon"] <= 97, f"Node {row['name']} lon {row['lon']} out of India range"

    def test_nodes_have_correct_types(self):
        """Test that node types are valid Indian supply chain types."""
        df = load_india_nodes()
        valid_types = {"market", "factory", "warehouse", "port", "supplier"}
        for node_type in df["type"].unique():
            assert node_type in valid_types, f"Invalid node type: {node_type}"

    def test_cities_are_markets(self):
        """Test that major cities are marked as market type."""
        df = load_india_nodes()
        city_names = {c["name"] for c in INDIAN_CITIES}
        city_nodes = df[df["name"].isin(city_names)]
        # All cities should be markets
        if len(city_nodes) > 0:
            assert all(t == "market" for t in city_nodes["type"]), "Cities should be market type"


class TestIndiaEdgeLoader:
    """Tests for loading India-specific edge data."""

    def test_edges_dataframe_columns(self):
        """Test that edges DataFrame has expected columns."""
        df = load_india_edges()
        expected_cols = ["source_id", "target_id", "distance_km",
                        "lead_time_days", "transport_mode", "capacity_share"]
        for col in expected_cols:
            assert col in df.columns, f"Edges DataFrame should have {col} column"

    def test_edges_have_capacity_share(self):
        """Test that capacity share values are valid percentages."""
        df = load_india_edges()
        for _, row in df.iterrows():
            assert 0 <= row["capacity_share"] <= 1.0, \
                f"Capacity share {row['capacity_share']} should be 0-1"

    def test_edges_transport_modes_valid(self):
        """Test that transport modes are valid."""
        df = load_india_edges()
        valid_modes = {"road", "rail", "sea", "air"}
        for mode in df["transport_mode"].unique():
            assert mode in valid_modes, f"Invalid transport mode: {mode}"

    def test_edges_connect_valid_nodes(self):
        """Test that all edge endpoints exist in nodes."""
        nodes_df = load_india_nodes()
        edges_df = load_india_edges()
        node_ids = set(nodes_df["id"])
        for _, row in edges_df.iterrows():
            assert row["source_id"] in node_ids, f"Source {row['source_id']} not in nodes"
            assert row["target_id"] in node_ids, f"Target {row['target_id']} not in nodes"


class TestIndiaNodeFeatures:
    """Tests for feature matrix construction."""

    def test_feature_matrix_shape(self):
        """Test that feature matrix has correct shape."""
        nodes_df = load_india_nodes()
        x = build_india_node_features(nodes_df)
        assert x.shape[0] == len(nodes_df), "Feature rows should match node count"

    def test_feature_matrix_no_nan(self):
        """Test that feature matrix has no NaN values."""
        nodes_df = load_india_nodes()
        x = build_india_node_features(nodes_df)
        assert not torch.isnan(x).any(), "Feature matrix should not contain NaN"

    def test_feature_matrix_no_inf(self):
        """Test that feature matrix has no infinite values."""
        nodes_df = load_india_nodes()
        x = build_india_node_features(nodes_df)
        assert not torch.isinf(x).any(), "Feature matrix should not contain inf"

    def test_features_normalized(self):
        """Test that all static features are bounded in [0, 1]."""
        nodes_df = load_india_nodes()
        x = build_india_node_features(nodes_df)
        assert (x >= 0.0).all() and (x <= 1.0).all(), \
            f"Features should be in [0, 1], min={x.min()}, max={x.max()}"


class TestGeographicValidity:
    """Tests for geographic correctness of Indian data."""

    def test_major_cities_present(self):
        """Test that major Indian cities are included."""
        df = load_india_nodes()
        required_cities = ["Mumbai", "Delhi", "Bangalore", "Chennai",
                          "Kolkata", "Hyderabad", "Pune", "Ahmedabad"]
        city_names = set(df[df["type"] == "market"]["name"])
        for city in required_cities:
            assert city in city_names, f"Major city {city} should be in markets"

    def test_key_ports_present(self):
        """Test that key Indian ports are included as nodes."""
        df = load_india_nodes()
        port_names = set(df[df["type"] == "port"]["name"])
        # Check key ports exist
        assert len(port_names) >= 7, "Should have at least 7 ports"

    def test_state_region_mapping(self):
        """Test that all nodes have valid state assignments."""
        df = load_india_nodes()
        for _, row in df.iterrows():
            assert row["state"] in INDIAN_STATES, \
                f"Node {row['name']} has invalid state: {row['state']}"

    def test_no_isolated_nodes(self):
        """Test that every node in the Indian supply chain graph has at least one edge."""
        nodes_df = load_india_nodes()
        edges_df = load_india_edges()
        connected = set(edges_df["source_id"]).union(set(edges_df["target_id"]))
        assert set(nodes_df["id"]).issubset(connected), "Graph should have zero isolated nodes"

    def test_unique_city_names(self):
        """Test that market city names are deduplicated."""
        df = load_india_nodes()
        markets = df[df["type"] == "market"]
        assert markets["name"].nunique() == len(markets), "Market city names must be unique"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])