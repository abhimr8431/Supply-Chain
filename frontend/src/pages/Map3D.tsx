import { useState, useEffect, useRef } from 'react'
import { motion } from 'framer-motion'
import { Deck } from '@deck.gl/core'
import { ColumnLayer, ArcLayer, ScatterplotLayer } from '@deck.gl/layers'
import maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import { KPICard, CardHeader } from '../components/ui/Card'
import { Tooltip } from '../components/ui/Tooltip'

// Types
interface Node {
  id: string
  name: string
  type: 'market' | 'factory' | 'warehouse' | 'port' | 'supplier'
  lat: number
  lon: number
  state: string
  region: string
  demand?: number
  growth?: number
  risk?: number
}

interface Edge {
  source: string
  target: string
  distance: number
  leadTime: number
  transportMode: string
  capacityShare: number
}

export default function Map3D() {
  const [viewMode, setViewMode] = useState<'demand' | 'growth' | 'risk'>('demand')
  const [timeHorizon, setTimeHorizon] = useState(4)
  const [selectedNode, setSelectedNode] = useState<Node | null>(null)
  const [showRoutes, setShowRoutes] = useState(true)
  const [filterType, setFilterType] = useState<string>('all')
  const [nodes, setNodes] = useState<Node[]>([])
  const [edges, setEdges] = useState<Edge[]>([])
  const [loading, setLoading] = useState(true)
  const [hoverInfo, setHoverInfo] = useState<{ x: number; y: number; node: Node } | null>(null)
  const mapContainerRef = useRef<HTMLDivElement | null>(null)
  const deckCanvasRef = useRef<HTMLCanvasElement | null>(null)
  const mapRef = useRef<maplibregl.Map | null>(null)
  const deckRef = useRef<Deck | null>(null)

  // Mock data - replace with API calls
  useEffect(() => {
    const mockNodes: Node[] = [
      { id: 'mumbai', name: 'Mumbai', type: 'market', lat: 19.0760, lon: 72.8777, state: 'Maharashtra', region: 'Western', demand: 125000, growth: 12.5, risk: 65 },
      { id: 'delhi', name: 'Delhi', type: 'market', lat: 28.6139, lon: 77.2090, state: 'Delhi', region: 'Northern', demand: 142000, growth: 10.2, risk: 45 },
      { id: 'bangalore', name: 'Bangalore', type: 'market', lat: 12.9716, lon: 77.5946, state: 'Karnataka', region: 'Southern', demand: 98000, growth: 15.3, risk: 35 },
      { id: 'chennai', name: 'Chennai', type: 'market', lat: 13.0827, lon: 80.2707, state: 'Tamil Nadu', region: 'Southern', demand: 87000, growth: 11.8, risk: 70 },
      { id: 'kolkata', name: 'Kolkata', type: 'market', lat: 22.5726, lon: 88.3639, state: 'West Bengal', region: 'Eastern', demand: 76000, growth: 9.5, risk: 75 },
      { id: 'hyderabad', name: 'Hyderabad', type: 'market', lat: 17.3850, lon: 78.3867, state: 'Telangana', region: 'Southern', demand: 82000, growth: 13.2, risk: 40 },
      { id: 'ahmedabad', name: 'Ahmedabad', type: 'market', lat: 23.0225, lon: 72.6133, state: 'Gujarat', region: 'Western', demand: 65000, growth: 10.8, risk: 55 },
      { id: 'pune', name: 'Pune', type: 'market', lat: 18.5204, lon: 73.8567, state: 'Maharashtra', region: 'Western', demand: 58000, growth: 12.1, risk: 50 },
      { id: 'jnpt', name: 'JNPT', type: 'port', lat: 18.9352, lon: 72.9174, state: 'Maharashtra', region: 'Western', demand: 0, growth: 0, risk: 80 },
      { id: 'mundra', name: 'Mundra', type: 'port', lat: 24.5667, lon: 70.2167, state: 'Gujarat', region: 'Western', demand: 0, growth: 0, risk: 75 },
      { id: 'chennai_port', name: 'Chennai Port', type: 'port', lat: 13.0827, lon: 80.2707, state: 'Tamil Nadu', region: 'Southern', demand: 0, growth: 0, risk: 70 },
      { id: 'chakan', name: 'Chakan', type: 'factory', lat: 19.3108, lon: 73.7153, state: 'Maharashtra', region: 'Western', demand: 0, growth: 0, risk: 45 },
      { id: 'sriperumbudur', name: 'Sriperumbudur', type: 'factory', lat: 12.8333, lon: 80.2000, state: 'Tamil Nadu', region: 'Southern', demand: 0, growth: 0, risk: 65 },
      { id: 'sanand', name: 'Sanand', type: 'factory', lat: 23.1000, lon: 72.6000, state: 'Gujarat', region: 'Western', demand: 0, growth: 0, risk: 50 },
      { id: 'bhiwandi', name: 'Bhiwandi DC', type: 'warehouse', lat: 19.3083, lon: 72.9250, state: 'Maharashtra', region: 'Western', demand: 0, growth: 0, risk: 40 },
      { id: 'nagpur_dc', name: 'Nagpur DC', type: 'warehouse', lat: 21.1458, lon: 79.0882, state: 'Maharashtra', region: 'Central', demand: 0, growth: 0, risk: 35 },
    ]

    const mockEdges: Edge[] = [
      { source: 'mumbai', target: 'pune', distance: 150, leadTime: 1, transportMode: 'road', capacityShare: 0.85 },
      { source: 'mumbai', target: 'jnpt', distance: 35, leadTime: 0.5, transportMode: 'road', capacityShare: 0.95 },
      { source: 'pune', target: 'chakan', distance: 30, leadTime: 0.5, transportMode: 'road', capacityShare: 0.9 },
      { source: 'chennai', target: 'chennai_port', distance: 25, leadTime: 0.5, transportMode: 'road', capacityShare: 0.9 },
      { source: 'chennai', target: 'sriperumbudur', distance: 40, leadTime: 0.5, transportMode: 'road', capacityShare: 0.85 },
      { source: 'bangalore', target: 'hyderabad', distance: 570, leadTime: 2, transportMode: 'rail', capacityShare: 0.7 },
      { source: 'delhi', target: 'ahmedabad', distance: 950, leadTime: 3, transportMode: 'rail', capacityShare: 0.65 },
      { source: 'kolkata', target: 'bhiwandi', distance: 1650, leadTime: 4, transportMode: 'rail', capacityShare: 0.6 },
    ]

    setNodes(mockNodes)
    setEdges(mockEdges)
    setLoading(false)
  }, [])

  // Initialize MapLibre + Deck.gl once container mounts
  useEffect(() => {
    if (loading || !mapContainerRef.current || !deckCanvasRef.current) return
    if (mapRef.current) return

    const INITIAL_VIEW = {
      longitude: 78.9629,
      latitude: 21.5937,
      zoom: 4.3,
      pitch: 48,
      bearing: 0,
    }

    const map = new maplibregl.Map({
      container: mapContainerRef.current,
      style: 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json',
      center: [INITIAL_VIEW.longitude, INITIAL_VIEW.latitude],
      zoom: INITIAL_VIEW.zoom,
      pitch: INITIAL_VIEW.pitch,
      bearing: INITIAL_VIEW.bearing,
      interactive: false,
      attributionControl: false,
    })
    mapRef.current = map

    const deck = new Deck({
      canvas: deckCanvasRef.current,
      initialViewState: INITIAL_VIEW,
      controller: true,
      onViewStateChange: ({ viewState }) => {
        map.jumpTo({
          center: [viewState.longitude, viewState.latitude],
          zoom: viewState.zoom,
          bearing: viewState.bearing || 0,
          pitch: viewState.pitch || 0,
        })
      },
      layers: [],
    })
    deckRef.current = deck

    return () => {
      deck.finalize()
      map.remove()
      deckRef.current = null
      mapRef.current = null
    }
  }, [loading])

  // Update Deck.gl layers whenever filters, viewMode, or horizon change
  useEffect(() => {
    if (!deckRef.current) return

    const visibleNodes = filterType === 'all' ? nodes : nodes.filter((n) => n.type === filterType)
    const nodeById = new Map(nodes.map((n) => [n.id, n]))
    const horizonScale = 1 + (timeHorizon - 4) * 0.04

    const hexToRgb = (hex: string): [number, number, number] => {
      const clean = hex.replace('#', '')
      const num = parseInt(clean, 16)
      return [(num >> 16) & 255, (num >> 8) & 255, num & 255]
    }

    const layers: any[] = []

    if (showRoutes) {
      const routeData = edges
        .map((e) => ({
          ...e,
          from: nodeById.get(e.source),
          to: nodeById.get(e.target),
        }))
        .filter((e) => e.from && e.to)

      layers.push(
        new ArcLayer({
          id: 'supply-arcs',
          data: routeData,
          getSourcePosition: (d: any) => [d.from.lon, d.from.lat],
          getTargetPosition: (d: any) => [d.to.lon, d.to.lat],
          getSourceColor: [14, 165, 233, 200],
          getTargetColor: [34, 197, 94, 200],
          getWidth: (d: any) => Math.max(2, (d.capacityShare || 0.5) * 4),
          pickable: false,
        })
      )
    }

    layers.push(
      new ColumnLayer({
        id: 'demand-columns',
        data: visibleNodes,
        diskResolution: 12,
        radius: 32000,
        extruded: true,
        pickable: true,
        elevationScale: 2500 * horizonScale,
        getPosition: (d: Node) => [d.lon, d.lat],
        getElevation: (d: Node) => {
          if (viewMode === 'demand') return Math.max(15, (d.demand || 20000) / 1000)
          if (viewMode === 'growth') return Math.max(15, (d.growth || 5) * 8)
          return Math.max(15, (d.risk || 20) * 1.6)
        },
        getFillColor: (d: Node) => [...hexToRgb(getColumnColor(d)), 210],
        onHover: (info: any) => {
          if (info.object) {
            setHoverInfo({ x: info.x, y: info.y, node: info.object })
          } else {
            setHoverInfo(null)
          }
        },
        onClick: (info: any) => {
          if (info.object) setSelectedNode(info.object)
        },
      }),
      new ScatterplotLayer({
        id: 'node-markers',
        data: visibleNodes,
        pickable: true,
        opacity: 0.9,
        stroked: true,
        filled: true,
        radiusMinPixels: 6,
        radiusMaxPixels: 14,
        lineWidthMinPixels: 2,
        getPosition: (d: Node) => [d.lon, d.lat],
        getFillColor: (d: Node) => hexToRgb(typeColors[d.type] || '#0ea5e9'),
        getLineColor: [248, 250, 252],
        onClick: (info: any) => {
          if (info.object) setSelectedNode(info.object)
        },
      })
    )

    deckRef.current.setProps({ layers })
  }, [nodes, edges, viewMode, timeHorizon, showRoutes, filterType])

  // Calculate column height based on view mode
  const getColumnHeight = (node: Node) => {
    switch (viewMode) {
      case 'demand':
        return node.demand ? Math.max(100, node.demand / 200) : 50
      case 'growth':
        return node.growth ? Math.max(50, node.growth * 10) : 50
      case 'risk':
        return node.risk ? Math.max(50, node.risk * 5) : 50
    }
  }

  // Get column color based on view mode
  const getColumnColor = (node: Node) => {
    switch (viewMode) {
      case 'demand':
        return '#0ea5e9'
      case 'growth':
        const g = node.growth || 0
        return g > 12 ? '#22c55e' : g > 8 ? '#f59e0b' : '#ef4444'
      case 'risk':
        const r = node.risk || 0
        return r > 70 ? '#ef4444' : r > 40 ? '#f59e0b' : '#22c55e'
    }
  }

  const typeColors = {
    market: '#0ea5e9',
    factory: '#22c55e',
    warehouse: '#f59e0b',
    port: '#ef4444',
    supplier: '#a855f7',
  }

  const typeIcons = {
    market: '🏙️',
    factory: '🏭',
    warehouse: '📦',
    port: '🚢',
    supplier: '⛏️',
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-[calc(100vh-80px)]">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-dark-400">Loading 3D map...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="h-[calc(100vh-80px)] flex flex-col">
      {/* Toolbar */}
      <div className="glass-dark border-b border-dark-700 p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4 flex-wrap">
          <h2 className="text-xl font-bold text-dark-100">3D India Supply Chain Map</h2>

          {/* View Mode Selector */}
          <div className="flex items-center gap-2 glass-dark px-3 py-1 rounded-lg">
            <span className="text-xs text-dark-400">View:</span>
            <div className="flex bg-dark-700/50 rounded-lg p-1">
              {(['demand', 'growth', 'risk'] as const).map(mode => (
                <button
                  key={mode}
                  onClick={() => setViewMode(mode)}
                  className={`px-3 py-1.5 text-xs rounded-md transition-all ${
                    viewMode === mode
                      ? 'bg-primary-500 text-white shadow-lg'
                      : 'text-dark-400 hover:text-dark-100'
                  }`}
                >
                  {mode.charAt(0).toUpperCase() + mode.slice(1)}
                </button>
              ))}
            </div>
          </div>

          {/* Time Horizon */}
          <div className="flex items-center gap-2 glass-dark px-3 py-1 rounded-lg">
            <span className="text-xs text-dark-400">Horizon:</span>
            <select
              value={timeHorizon}
              onChange={(e) => setTimeHorizon(Number(e.target.value))}
              className="bg-dark-700/50 border-none text-dark-100 text-sm rounded-lg px-3 py-1 focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value={4}>4 Weeks</option>
              <option value={8}>8 Weeks</option>
              <option value={12}>12 Weeks</option>
              <option value={26}>26 Weeks</option>
            </select>
          </div>

          {/* Route Toggle */}
          <label className="flex items-center gap-2 glass-dark px-3 py-1 rounded-lg cursor-pointer">
            <input
              type="checkbox"
              checked={showRoutes}
              onChange={(e) => setShowRoutes(e.target.checked)}
              className="w-4 h-4 accent-primary-500"
            />
            <span className="text-sm text-dark-300">Supply Routes</span>
          </label>

          {/* Type Filter */}
          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className="glass-dark border-none text-dark-100 text-sm rounded-lg px-3 py-1 focus:outline-none focus:ring-2 focus:ring-primary-500"
          >
            <option value="all">All Types</option>
            <option value="market">🏙️ Markets</option>
            <option value="factory">🏭 Factories</option>
            <option value="warehouse">📦 Warehouses</option>
            <option value="port">🚢 Ports</option>
            <option value="supplier">⛏️ Suppliers</option>
          </select>
        </div>

        {/* Legend */}
        <div className="flex items-center gap-4 text-xs text-dark-400 flex-wrap">
          {Object.entries({ Demand: '#0ea5e9', Growth: '#22c55e', Risk: '#ef4444' }).map(([label, color]) => (
            <div key={label} className="flex items-center gap-1">
              <div className="w-3 h-3 rounded" style={{ backgroundColor: color }} />
              <span>{label}</span>
            </div>
          ))}
          <div className="flex items-center gap-1 border-l border-dark-700 pl-3 ml-2">
            <span>Types:</span>
            {Object.entries({ Market: '#0ea5e9', Factory: '#22c55e', Warehouse: '#f59e0b', Port: '#ef4444', Supplier: '#a855f7' }).map(([label, color]) => (
              <div key={label} className="flex items-center gap-1 ml-2">
                <div className="w-2 h-2 rounded" style={{ backgroundColor: color }} />
                <span>{label[0]}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Map Container */}
      <div className="flex-1 relative min-h-[500px] overflow-hidden bg-dark-950">
        <div
          ref={mapContainerRef}
          className="absolute inset-0 w-full h-full"
        />
        <canvas
          ref={deckCanvasRef}
          className="absolute inset-0 w-full h-full"
        />
        {hoverInfo && (
          <div
            className="pointer-events-none absolute z-20 glass-dark px-3 py-2 rounded-lg text-xs border border-primary-500/40 shadow-xl"
            style={{ left: hoverInfo.x + 12, top: hoverInfo.y + 12 }}
          >
            <p className="font-semibold text-white">{hoverInfo.node.name}</p>
            <p className="text-dark-300 capitalize">{hoverInfo.node.type} • {hoverInfo.node.state}</p>
            {hoverInfo.node.demand ? (
              <p className="text-primary-400">Demand: {hoverInfo.node.demand.toLocaleString()}</p>
            ) : null}
          </div>
        )}

        {/* Side Panel */}
        {selectedNode && (
          <motion.div
            initial={{ x: 400, opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
            exit={{ x: 400, opacity: 0 }}
            className="fixed right-0 top-0 bottom-0 w-96 glass-dark border-l border-dark-700 z-50 overflow-y-auto p-6"
          >
            <div className="flex items-center justify-between mb-6">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ backgroundColor: `${typeColors[selectedNode.type]}20` }}>
                  <span className="text-xl">{typeIcons[selectedNode.type]}</span>
                </div>
                <div>
                  <h3 className="font-bold text-dark-100">{selectedNode.name}</h3>
                  <p className="text-sm text-dark-400 capitalize">{selectedNode.type} • {selectedNode.state}</p>
                </div>
              </div>
              <button
                onClick={() => setSelectedNode(null)}
                className="p-2 text-dark-400 hover:text-dark-100 hover:bg-dark-700/50 rounded-lg transition-colors"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>

            <div className="space-y-4">
              <div className="grid grid-cols-3 gap-3">
                <KPICard label="Demand" value={`${(selectedNode.demand || 0).toLocaleString()}`} />
                <KPICard label="Growth" value={`${selectedNode.growth || 0}%`} trend={selectedNode.growth && selectedNode.growth > 10 ? 'up' : 'neutral'} />
                <KPICard label="Risk" value={`${selectedNode.risk || 0}%`} trend={selectedNode.risk && selectedNode.risk > 50 ? 'down' : 'neutral'} />
              </div>

              <div className="border-t border-dark-700 pt-4">
                <h4 className="font-medium text-dark-100 mb-3">Connected Routes</h4>
                <div className="space-y-2 max-h-60 overflow-y-auto">
                  {edges
                    .filter(e => e.source === selectedNode.id || e.target === selectedNode.id)
                    .slice(0, 10)
                    .map((edge, i) => (
                      <div key={i} className="flex items-center justify-between p-2 glass-dark/50 rounded-lg">
                        <div className="flex items-center gap-2">
                          <span className="w-2 h-2 rounded-full" style={{ backgroundColor: typeColors[edge.transportMode as keyof typeof typeColors] || '#64748b' }} />
                          <span className="text-sm text-dark-300">
                            {edge.source} → {edge.target}
                          </span>
                        </div>
                        <div className="text-xs text-dark-400">
                          {edge.distance}km • {edge.leadTime}d
                        </div>
                      </div>
                    ))}
                </div>
              </div>
            </div>
          </motion.div>
        )}

        {/* Tooltip */}
        {selectedNode && (
          <Tooltip content={
            <div className="p-2">
              <p className="font-bold">{selectedNode.name}</p>
              <p className="text-xs text-dark-400">{selectedNode.type} • {selectedNode.state}</p>
              <p className="text-xs text-primary-400 mt-1">Click for details</p>
            </div>
          }>
            <div className="fixed bottom-6 left-6 glass-dark px-4 py-3 rounded-lg shadow-lg border border-dark-600 animate-in">
              <p className="text-sm text-dark-300">Click any node for details →</p>
            </div>
          </Tooltip>
        )}
      </div>
    </div>
  )
}