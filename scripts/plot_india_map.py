#!/usr/bin/env python3
"""
Generate a 2D verification map of the Indian supply chain graph nodes and edges.
Saves to artifacts/india_nodes_2d_map.png.
"""

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from matplotlib.collections import PatchCollection
import pandas as pd

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.graph.india_graph import build_india_graph


NODE_STYLE = {
    "market": {"color": "#38bdf8", "marker": "o", "size": 55, "label": "Market (45 Cities)"},
    "factory": {"color": "#f59e0b", "marker": "^", "size": 95, "label": "Factory (15 Hubs)"},
    "warehouse": {"color": "#a855f7", "marker": "s", "size": 75, "label": "Warehouse / DC (12)"},
    "port": {"color": "#10b981", "marker": "D", "size": 90, "label": "Port (9 Major Ports)"},
    "supplier": {"color": "#ef4444", "marker": "P", "size": 95, "label": "Supplier (8 Regions)"},
}


def _draw_geojson_states(ax, geojson_path: Path) -> bool:
    """Draw India state polygons from GeoJSON without requiring heavy GDAL deps."""
    if not geojson_path.exists():
        return False
    try:
        data = json.loads(geojson_path.read_text(encoding="utf-8"))
        patches = []
        for feat in data.get("features", []):
            geom = feat.get("geometry", {})
            gtype = geom.get("type")
            coords = geom.get("coordinates", [])
            if gtype == "Polygon":
                for ring in coords:
                    patches.append(Polygon(ring, closed=True))
            elif gtype == "MultiPolygon":
                for poly in coords:
                    for ring in poly:
                        patches.append(Polygon(ring, closed=True))
        if patches:
            pc = PatchCollection(patches, facecolor="#1e293b", edgecolor="#475569", linewidths=0.6, alpha=0.85, zorder=1)
            ax.add_collection(pc)
            return True
    except Exception as exc:
        print(f"Note: Could not render GeoJSON polygons ({exc}); plotting coordinate grid.")
    return False


def main() -> int:
    nodes_csv = PROJECT_ROOT / "data" / "raw" / "india_nodes.csv"
    edges_csv = PROJECT_ROOT / "data" / "raw" / "india_edges.csv"
    if nodes_csv.exists() and edges_csv.exists():
        nodes_df = pd.read_csv(nodes_csv)
        edges_df = pd.read_csv(edges_csv)
    else:
        nodes_df, edges_df = build_india_graph()

    fig, ax = plt.subplots(figsize=(11, 12), facecolor="#0f172a")
    ax.set_facecolor("#0f172a")

    geojson_path = PROJECT_ROOT / "data" / "geo" / "india_states.geojson"
    has_geo = _draw_geojson_states(ax, geojson_path)

    # Draw edges
    id_to_coord = {int(r["id"]): (float(r["lon"]), float(r["lat"])) for _, r in nodes_df.iterrows()}
    for _, e in edges_df.iterrows():
        s_coord = id_to_coord.get(int(e["source_id"]))
        t_coord = id_to_coord.get(int(e["target_id"]))
        if s_coord and t_coord:
            rel = e.get("relationship", "")
            alpha = 0.25 if rel == "trade_partner" else 0.40
            color = "#64748b" if rel == "trade_partner" else "#38bdf8"
            ax.plot([s_coord[0], t_coord[0]], [s_coord[1], t_coord[1]], color=color, linewidth=0.7, alpha=alpha, zorder=2)

    # Draw nodes by type
    for ntype, style in NODE_STYLE.items():
        sub = nodes_df[nodes_df["type"] == ntype]
        if len(sub) == 0:
            continue
        ax.scatter(
            sub["lon"],
            sub["lat"],
            c=style["color"],
            marker=style["marker"],
            s=style["size"],
            edgecolors="#0f172a",
            linewidths=0.8,
            label=style["label"],
            zorder=4,
        )

    # Label major cities & ports
    major_labels = {"Mumbai", "Delhi", "Bangalore", "Chennai", "Kolkata", "Hyderabad", "Ahmedabad", "Guwahati", "Srinagar", "Kochi", "JNPT (Nhava Sheva)", "Mundra Port"}
    for _, r in nodes_df.iterrows():
        if r["name"] in major_labels:
            ax.annotate(
                r["name"].replace(" (Nhava Sheva)", ""),
                (r["lon"], r["lat"]),
                textcoords="offset points",
                xytext=(5, 4),
                fontsize=7.5,
                color="#e2e8f0",
                zorder=5,
            )

    ax.set_xlim(67.0, 98.5)
    ax.set_ylim(6.5, 37.5)
    ax.set_xlabel("Longitude (°E)", color="#cbd5e1")
    ax.set_ylabel("Latitude (°N)", color="#cbd5e1")
    ax.tick_params(colors="#94a3b8")
    ax.grid(True, linestyle="--", alpha=0.2, color="#475569")

    geo_note = "with DataMeet State Boundaries" if has_geo else "(Coordinate View)"
    ax.set_title(
        f"India Supply Chain Graph — {len(nodes_df)} Nodes, {len(edges_df)} Edges {geo_note}",
        color="#f8fafc",
        fontsize=13,
        pad=14,
    )
    leg = ax.legend(loc="lower right", facecolor="#1e293b", edgecolor="#475569", labelcolor="#f8fafc", fontsize=9)
    leg.set_zorder(6)

    out_path = PROJECT_ROOT / "artifacts" / "india_nodes_2d_map.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(out_path, dpi=180, facecolor="#0f172a")
    plt.close(fig)
    print(f"Saved 2D verification map to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
