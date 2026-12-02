import { useState, useEffect, useRef } from 'react'
import { motion } from 'framer-motion'
import ForceGraph3D from 'react-force-graph-3d'
import { KPICard, CardHeader } from '../components/ui/Card'
import * as THREE from 'three'
import { Tooltip } from '../components/ui/Tooltip'

interface GraphNode {
  id: string
  name: string
  type: 'market' | 'factory' | 'warehouse' | 'port' | 'supplier'
  lat: number
  lon: number
  state: string
  region: string
  demand?: number
  centrality?: number
  synthetic?: boolean
}

interface GraphLink {
  source: string
  target: string
  distance: number
  transportMode: string
  capacityShare: number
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

export default function Graph3D() {
  const [nodes, setNodes] = useState<GraphNode[]>([])
  const [links, setLinks] = useState<GraphLink[]>([])
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null)
  const [highlightedNode, setHighlightedNode] = useState<string | null>(null)
  const [showAttention, setShowAttention] = useState(false)
  const [layout, setLayout] = useState<'force' | 'geo'>('force')
  const [filterType, setFilterType] = useState<string>('all')
  const [loading, setLoading] = useState(true)
  const graphRef = useRef<any>(null)

  useEffect(() => {
    // Mock data - replace with API
    const mockNodes: GraphNode[] = [
      { id: 'mumbai', name: 'Mumbai', type: 'market', lat: 19.0760, lon: 72.8777, state: 'Maharashtra', region: 'Western', demand: 125000, centrality: 0.85, synthetic: false },
      { id: 'delhi', name: 'Delhi', type: 'market', lat: 28.6139, lon: 77.2090, state: 'Delhi', region: 'Northern', demand: 142000, centrality: 0.92, synthetic: false },
      { id: 'bangalore', name: 'Bangalore', type: 'market', lat: 12.9716, lon: 77.5946, state: 'Karnataka', region: 'Southern', demand: 98000, centrality: 0.78, synthetic: false },
      { id: 'chennai', name: 'Chennai', type: 'market', lat: 13.0827, lon: 80.2707, state: 'Tamil Nadu', region: 'Southern', demand: 87000, centrality: 0.82, synthetic: false },
      { id: 'kolkata', name: 'Kolkata', type: 'market', lat: 22.5726, lon: 88.3639, state: 'West Bengal', region: 'Eastern', demand: 76000, centrality: 0.75, synthetic: false },
      { id: 'hyderabad', name: 'Hyderabad', type: 'market', lat: 17.3850, lon: 78.3867, state: 'Telangana', region: 'Southern', demand: 82000, centrality: 0.80, synthetic: false },
      { id: 'ahmedabad', name: 'Ahmedabad', type: 'market', lat: 23.0225, lon: 72.6133, state: 'Gujarat', region: 'Western', demand: 65000, centrality: 0.70, synthetic: false },
      { id: 'pune', name: 'Pune', type: 'market', lat: 18.5204, lon: 73.8567, state: 'Maharashtra', region: 'Western', demand: 58000, centrality: 0.65, synthetic: false },
      { id: 'jnpt', name: 'JNPT', type: 'port', lat: 18.9352, lon: 72.9174, state: 'Maharashtra', region: 'Western', demand: 0, centrality: 0.88, synthetic: false },
      { id: 'mundra', name: 'Mundra', type: 'port', lat: 24.5667, lon: 70.2167, state: 'Gujarat', region: 'Western', demand: 0, centrality: 0.75, synthetic: false },
      { id: 'chennai_port', name: 'Chennai Port', type: 'port', lat: 13.0827, lon: 80.2707, state: 'Tamil Nadu', region: 'Southern', demand: 0, centrality: 0.85, synthetic: false },
      { id: 'chakan', name: 'Chakan', type: 'factory', lat: 19.3108, lon: 73.7153, state: 'Maharashtra', region: 'Western', demand: 0, centrality: 0.60, synthetic: true },
      { id: 'sriperumbudur', name: 'Sriperumbudur', type: 'factory', lat: 12.8333, lon: 80.2000, state: 'Tamil Nadu', region: 'Southern', demand: 0, centrality: 0.65, synthetic: true },
      { id: 'sanand', name: 'Sanand', type: 'factory', lat: 23.1000, lon: 72.6000, state: 'Gujarat', region: 'Western', demand: 0, centrality: 0.55, synthetic: true },
      { id: 'bhiwandi', name: 'Bhiwandi DC', type: 'warehouse', lat: 19.3083, lon: 72.9250, state: 'Maharashtra', region: 'Western', demand: 0, centrality: 0.58, synthetic: true },
      { id: 'nagpur_dc', name: 'Nagpur DC', type: 'warehouse', lat: 21.1458, lon: 79.0882, state: 'Maharashtra', region: 'Central', demand: 0, centrality: 0.50, synthetic: true },
      { id: 'jharsuguda_supp', name: 'Jharsuguda Suppliers', type: 'supplier', lat: 22.7450, lon: 84.0500, state: 'Odisha', region: 'Eastern', demand: 0, centrality: 0.45, synthetic: true },
    ]

    const mockLinks = [
      { source: 'mumbai', target: 'jnpt', distance: 35, transportMode: 'road', capacityShare: 0.95 },
      { source: 'mumbai', target: 'pune', distance: 150, transportMode: 'road', capacityShare: 0.85 },
      { source: 'pune', target: 'chakan', distance: 30, transportMode: 'road', capacityShare: 0.9 },
      { source: 'chennai', target: 'chennai_port', distance: 25, transportMode: 'road', capacityShare: 0.9 },
      { source: 'chennai', target: 'sriperumbudur', distance: 40, transportMode: 'road', capacityShare: 0.85 },
      { source: 'bangalore', target: 'hyderabad', distance: 570, transportMode: 'rail', capacityShare: 0.7 },
      { source: 'delhi', target: 'ahmedabad', distance: 950, transportMode: 'rail', capacityShare: 0.65 },
      { source: 'kolkata', target: 'bhiwandi', distance: 1650, transportMode: 'rail', capacityShare: 0.6 },
      { source: 'chakan', target: 'sanand', distance: 600, transportMode: 'rail', capacityShare: 0.55 },
      { source: 'jharsuguda_supp', target: 'chakan', distance: 1200, transportMode: 'rail', capacityShare: 0.6 },
      { source: 'jharsuguda_supp', target: 'sanand', distance: 1400, transportMode: 'rail', capacityShare: 0.55 },
    ]

    setNodes(mockNodes)
    setLinks(mockLinks)
    setLoading(false)
  }, [])

  const filteredNodes = filterType === 'all'
    ? nodes
    : nodes.filter(n => n.type === filterType)

  const filteredLinks = links.filter(l =>
    filteredNodes.some(n => n.id === l.source) &&
    filteredNodes.some(n => n.id === l.target)
  )

  const getNodeSize = (node: GraphNode) => {
    if (layout === 'geo') return 8
    const base = 8 + (node.centrality || 0.5) * 20
    return highlightedNode === node.id ? base * 1.5 : base
  }

  const getNodeColor = (node: GraphNode) => {
    if (highlightedNode === node.id) return '#fff'
    if (node.synthetic) return `${typeColors[node.type]}80`
    return typeColors[node.type]
  }

  const linkColor = (link: GraphLink) => {
    const sourceNode = nodes.find(n => n.id === link.source)
    const targetNode = nodes.find(n => n.id === link.target)
    if (highlightedNode && (link.source === highlightedNode || link.target === highlightedNode)) {
      return '#fff'
    }
    return sourceNode && targetNode
      ? `linear-gradient(${typeColors[sourceNode.type]}, ${typeColors[targetNode.type]})`
      : '#334155'
  }

  const linkWidth = (link: GraphLink) => {
    if (highlightedNode && (link.source === highlightedNode || link.target === highlightedNode)) {
      return 4
    }
    return 1 + (link.capacityShare || 0.5) * 3
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-[calc(100vh-80px)]">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-dark-400">Loading 3D graph...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="h-[calc(100vh-80px)] flex flex-col">
      {/* Toolbar */}
      <div className="glass-dark border-b border-dark-700 p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4 flex-wrap">
          <h2 className="text-xl font-bold text-dark-100">3D Supply Chain Network</h2>

          {/* Layout Toggle */}
          <div className="flex items-center gap-2 glass-dark px-3 py-1 rounded-lg">
            <span className="text-xs text-dark-400">Layout:</span>
            <div className="flex bg-dark-700/50 rounded-lg p-1">
              {(['force', 'geo'] as const).map(mode => (
                <button
                  key={mode}
                  onClick={() => setLayout(mode)}
                  className={`px-3 py-1.5 text-xs rounded-md transition-all ${
                    layout === mode
                      ? 'bg-primary-500 text-white shadow-lg'
                      : 'text-dark-400 hover:text-dark-100'
                  }`}
                >
                  {mode === 'force' ? 'Force-Directed' : 'Geographic'}
                </button>
              ))}
            </div>
          </div>

          {/* Attention Toggle */}
          <label className="flex items-center gap-2 glass-dark px-3 py-1 rounded-lg cursor-pointer">
            <input
              type="checkbox"
              checked={showAttention}
              onChange={(e) => setShowAttention(e.target.checked)}
              className="w-4 h-4 accent-primary-500"
            />
            <span className="text-sm text-dark-300">GAT Attention</span>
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

        {/* Legend & Stats */}
        <div className="flex items-center gap-6 text-xs text-dark-400 flex-wrap">
          {Object.entries({ Market: '#0ea5e9', Factory: '#22c55e', Warehouse: '#f59e0b', Port: '#ef4444', Supplier: '#a855f7' }).map(([label, color]) => (
            <div key={label} className="flex items-center gap-1">
              <div className="w-2 h-2 rounded" style={{ backgroundColor: color }} />
              <span>{label}</span>
            </div>
          ))}
          <div className="flex items-center gap-2 border-l border-dark-700 pl-3 ml-2">
            <span className="text-dark-500">Synthetic:</span>
            <div className="w-4 h-4 rounded border-2 border-dashed border-dark-500" />
            <span>Mixed</span>
            <div className="w-4 h-4 rounded border-2 border-dark-500" />
            <span>Real</span>
          </div>
        </div>
      </div>

      {/* Graph Container */}
      <div className="flex-1 relative min-h-[500px] bg-dark-950 overflow-hidden">
        <ForceGraph3D
          ref={graphRef}
          graphData={{ nodes: filteredNodes, links: filteredLinks }}
          backgroundColor="#020617"
          nodeId="id"
          nodeLabel="name"
          nodeVal="centrality"
          nodeColor={getNodeColor}
          linkOpacity={0.45}
          linkDirectionalParticles={2}
          linkDirectionalParticleWidth={1.8}
          nodeThreeObject={({ id, type, synthetic, name }: any) => {
            const obj = new THREE.Group()
            const geometry = new THREE.SphereGeometry(4, 16, 16)
            const material = new THREE.MeshBasicMaterial({
              color: typeColors[type as keyof typeof typeColors] || '#64748b',
              transparent: true,
              opacity: synthetic ? 0.75 : 1,
            })
            const sphere = new THREE.Mesh(geometry, material)
            obj.add(sphere)

            if (synthetic) {
              const ringGeometry = new THREE.RingGeometry(5.2, 6.4, 32)
              const ringMaterial = new THREE.MeshBasicMaterial({
                color: typeColors[type as keyof typeof typeColors] || '#64748b',
                transparent: true,
                opacity: 0.5,
                side: THREE.DoubleSide,
              })
              const ring = new THREE.Mesh(ringGeometry, ringMaterial)
              ring.rotation.x = -Math.PI / 2
              obj.add(ring)
            }

            obj.userData = { id, name, type, synthetic }
            return obj
          }}
          linkSource="source"
          linkTarget="target"
          linkColor={linkColor}
          linkWidth={linkWidth}
          linkDirectionalArrowLength={4}
          linkDirectionalArrowColor={linkColor}
          linkDirectionalArrowRelPos={0.5}
          onNodeClick={(node) => setSelectedNode(node)}
          onNodeHover={(node) => setHighlightedNode(node?.id || null)}
          onBackgroundClick={() => { setSelectedNode(null); setHighlightedNode(null) }}
          enableNodeDrag={true}
          enableNavigationControls={true}
          enablePointerInteraction={true}
          cooldownTicks={300}
          cooldownTime={15000}
          warmupTicks={100}
        >
        </ForceGraph3D>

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
                  <p className="text-sm text-dark-400 capitalize">{selectedNode.type}</p>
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
              <div className="grid grid-cols-2 gap-3">
                <KPICard label="Centrality" value={(selectedNode.centrality * 100).toFixed(1) + '%'} />
                <KPICard label="Type" value={selectedNode.type.charAt(0).toUpperCase() + selectedNode.type.slice(1)} />
              </div>

              <div className="border-t border-dark-700 pt-4">
                <h4 className="font-medium text-dark-100 mb-3">Connections</h4>
                <div className="space-y-2 max-h-60 overflow-y-auto">
                  {links
                    .filter(l => l.source === selectedNode.id || l.target === selectedNode.id)
                    .slice(0, 10)
                    .map((link, i) => {
                      const otherId = link.source === selectedNode.id ? link.target : link.source
                      const otherNode = nodes.find(n => n.id === otherId)
                      if (!otherNode) return null
                      return (
                        <div key={i} className="flex items-center justify-between p-2 glass-dark/50 rounded-lg">
                          <div className="flex items-center gap-2">
                            <span className="w-2 h-2 rounded-full" style={{ backgroundColor: typeColors[otherNode.type] }} />
                            <span className="text-sm text-dark-300">{otherNode.name}</span>
                          </div>
                          <div className="text-xs text-dark-400">
                            {link.transportMode} • {link.capacityShare * 100}%
                          </div>
                        </div>
                      )
                    })}
                </div>
              </div>

              {selectedNode.synthetic && (
                <div className="border-t border-dark-700 pt-4">
                  <div className="flex items-center gap-2 p-3 glass-dark/50 rounded-lg border border-yellow-500/30">
                    <svg className="w-5 h-5 text-yellow-500 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                    </svg>
                    <span className="text-sm text-yellow-400">Synthetic node - generated for GNN experimentation</span>
                  </div>
                </div>
              )}
            </div>
          </motion.div>
        )}

        {/* Legend */}
        <div className="fixed bottom-6 left-6 glass-dark px-4 py-3 rounded-lg shadow-lg border border-dark-600">
          <div className="flex items-center gap-4 text-xs">
            {Object.entries(typeColors).map(([type, color]) => (
              <div key={type} className="flex items-center gap-1">
                <div className="w-3 h-3 rounded" style={{ backgroundColor: color }} />
                <span className="text-dark-300 capitalize">{type}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}