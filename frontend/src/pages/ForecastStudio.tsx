import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, AreaChart, Area } from 'recharts'
import { Card, KPICard } from '../components/ui/Card'
import { Tooltip as UITooltip } from '../components/ui/Tooltip'
import { CardHeader } from '../components/ui/Card'

interface ForecastData {
  week: string
  actual: number
  mlp: number
  gcn: number
  gat: number
  mlp_lower?: number
  mlp_upper?: number
  gcn_lower?: number
  gcn_upper?: number
  gat_lower?: number
  gat_upper?: number
}

interface NodeInfo {
  id: string
  name: string
  type: string
  state: string
  demand: number
}

export default function ForecastStudio() {
  const [selectedNode, setSelectedNode] = useState<NodeInfo | null>(null)
  const [selectedModel, setSelectedModel] = useState<'mlp' | 'gcn' | 'gat' | 'all'>('all')
  const [horizon, setHorizon] = useState(4)
  const [showConfidence, setShowConfidence] = useState(true)
  const [forecastData, setForecastData] = useState<ForecastData[]>([])
  const [loading, setLoading] = useState(false)
  const [nodes] = useState<NodeInfo[]>([
    { id: 'mumbai', name: 'Mumbai', type: 'market', state: 'Maharashtra', demand: 125000 },
    { id: 'delhi', name: 'Delhi', type: 'market', state: 'Delhi', demand: 142000 },
    { id: 'bangalore', name: 'Bangalore', type: 'market', state: 'Karnataka', demand: 98000 },
    { id: 'chennai', name: 'Chennai', type: 'market', state: 'Tamil Nadu', demand: 87000 },
    { id: 'kolkata', name: 'Kolkata', type: 'market', state: 'West Bengal', demand: 76000 },
    { id: 'hyderabad', name: 'Hyderabad', type: 'market', state: 'Telangana', demand: 82000 },
    { id: 'ahmedabad', name: 'Ahmedabad', type: 'market', state: 'Gujarat', demand: 65000 },
    { id: 'pune', name: 'Pune', type: 'market', state: 'Maharashtra', demand: 58000 },
  ])

  // Generate mock forecast data
  useEffect(() => {
    if (!selectedNode) return

    const baseDemand = selectedNode.demand
    const weeks = Array.from({ length: 12 + horizon }, (_, i) => {
      const weekNum = i + 1
      const trend = 1 + (i * 0.01)
      const seasonality = 1 + 0.1 * Math.sin((i / 52) * 2 * Math.PI)
      const noise = 1 + (Math.random() - 0.5) * 0.1

      const actual = i < 12 ? baseDemand * trend * seasonality * noise : null
      const baseForecast = baseDemand * trend * seasonality

      return {
        week: `W${weekNum}`,
        actual: actual ? Math.round(actual) : undefined,
        mlp: Math.round(baseForecast * (1 + (Math.random() - 0.5) * 0.15)),
        gcn: Math.round(baseForecast * (1 + (Math.random() - 0.5) * 0.08)),
        gat: Math.round(baseForecast * (1 + (Math.random() - 0.5) * 0.05)),
        mlp_lower: Math.round(baseForecast * 0.85),
        mlp_upper: Math.round(baseForecast * 1.15),
        gcn_lower: Math.round(baseForecast * 0.9),
        gcn_upper: Math.round(baseForecast * 1.1),
        gat_lower: Math.round(baseForecast * 0.92),
        gat_upper: Math.round(baseForecast * 1.08),
      }
    })

    setForecastData(weeks)
  }, [selectedNode, horizon])

  const handleDownloadCSV = () => {
    if (!forecastData.length) return

    const headers = ['Week', 'Actual', 'MLP', 'GCN', 'GAT', 'MLP_Lower', 'MLP_Upper', 'GCN_Lower', 'GCN_Upper', 'GAT_Lower', 'GAT_Upper']
    const rows = forecastData.map(d => [
      d.week,
      d.actual || '',
      d.mlp,
      d.gcn,
      d.gat,
      d.mlp_lower || '',
      d.mlp_upper || '',
      d.gcn_lower || '',
      d.gcn_upper || '',
      d.gat_lower || '',
      d.gat_upper || '',
    ])

    const csv = [headers.join(','), ...rows.map(r => r.join(','))].join('\n')
    const blob = new Blob([csv], { type: 'text/csv' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `forecast_${selectedNode?.name}_${horizon}W.csv`
    a.click()
    URL.revokeObjectURL(url)
  }

  if (!selectedNode) {
    return (
      <div className="flex items-center justify-center h-[calc(100vh-80px)]">
        <div className="glass-dark rounded-xl p-12 text-center max-w-md">
          <div className="w-16 h-16 mx-auto mb-6 bg-primary-500/20 rounded-full flex items-center justify-center">
            <svg className="w-8 h-8 text-primary-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
            </svg>
          </div>
          <h2 className="text-2xl font-bold text-dark-100 mb-2">Select a Region</h2>
          <p className="text-dark-400 mb-6">Choose a city from the sidebar to view demand forecasts with confidence intervals.</p>
          <div className="grid grid-cols-2 gap-3">
            {nodes.map(node => (
              <button
                key={node.id}
                onClick={() => setSelectedNode(node)}
                className="glass-dark hover:border-primary-500/50 p-4 rounded-lg transition-colors text-left"
              >
                <p className="font-medium text-dark-100">{node.name}</p>
                <p className="text-sm text-dark-400">{node.state} • {node.demand.toLocaleString()} units</p>
              </button>
            ))}
          </div>
        </div>
      </div>
    )
  }

  // Determine which models to show
  const showMLP = selectedModel === 'all' || selectedModel === 'mlp'
  const showGCN = selectedModel === 'all' || selectedModel === 'gcn'
  const showGAT = selectedModel === 'all' || selectedModel === 'gat'

  const modelColors = { mlp: '#ef4444', gcn: '#22c55e', gat: '#0ea5e9' }
  const modelNames = { mlp: 'MLP', gcn: 'GCN', gat: 'GAT' }

  return (
    <div className="h-[calc(100vh-80px)] flex flex-col">
      {/* Toolbar */}
      <div className="glass-dark border-b border-dark-700 p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4 flex-wrap">
          <div>
            <h2 className="text-xl font-bold text-dark-100">Forecast Studio</h2>
            <p className="text-sm text-dark-400">{selectedNode.name}, {selectedNode.state} • {selectedNode.demand.toLocaleString()} base demand</p>
          </div>

          {/* Node Selector */}
          <select
            value={selectedNode.id}
            onChange={(e) => setSelectedNode(nodes.find(n => n.id === e.target.value)!)}
            className="glass-dark border-none text-dark-100 text-sm rounded-lg px-3 py-1 focus:outline-none focus:ring-2 focus:ring-primary-500 min-w-[200px]"
          >
            {nodes.map(n => (
              <option key={n.id} value={n.id}>{n.name} ({n.state})</option>
            ))}
          </select>

          {/* Model Selector */}
          <div className="flex items-center gap-2 glass-dark px-3 py-1 rounded-lg">
            <span className="text-xs text-dark-400">Models:</span>
            <div className="flex bg-dark-700/50 rounded-lg p-1">
              {(['all', 'mlp', 'gcn', 'gat'] as const).map(m => (
                <button
                  key={m}
                  onClick={() => setSelectedModel(m)}
                  className={`px-3 py-1.5 text-xs rounded-md transition-all ${
                    selectedModel === m
                      ? 'bg-primary-500 text-white shadow-lg'
                      : 'text-dark-400 hover:text-dark-100'
                  }`}
                >
                  {m.toUpperCase()}
                </button>
              ))}
            </div>
          </div>

          {/* Horizon Selector */}
          <div className="flex items-center gap-2 glass-dark px-3 py-1 rounded-lg">
            <span className="text-xs text-dark-400">Horizon:</span>
            <select
              value={horizon}
              onChange={(e) => setHorizon(Number(e.target.value))}
              className="bg-dark-700/50 border-none text-dark-100 text-sm rounded-lg px-3 py-1 focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value={4}>4 Weeks</option>
              <option value={8}>8 Weeks</option>
              <option value={12}>12 Weeks</option>
              <option value={26}>26 Weeks</option>
            </select>
          </div>

          {/* Confidence Toggle */}
          <label className="flex items-center gap-2 glass-dark px-3 py-1 rounded-lg cursor-pointer">
            <input
              type="checkbox"
              checked={showConfidence}
              onChange={(e) => setShowConfidence(e.target.checked)}
              className="w-4 h-4 accent-primary-500"
            />
            <span className="text-sm text-dark-300">Confidence Bands</span>
          </label>
        </div>

        <button
          onClick={handleDownloadCSV}
          className="glass-dark border border-dark-600 px-4 py-2 rounded-lg text-sm font-medium hover:border-primary-500/50 transition-colors flex items-center gap-2"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
          </svg>
          Download CSV
        </button>
      </div>

      {/* Chart */}
      <div className="flex-1">
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="glass-dark rounded-xl border border-dark-700 p-6 h-[calc(100%-60px)]">
          <CardHeader title={`${horizon}-Week Demand Forecast`} subtitle={`${selectedNode.name} • ${selectedModel === 'all' ? 'All Models' : modelNames[selectedModel].toUpperCase()} • ${showConfidence ? 'With 95% Confidence Bands' : 'Point Forecasts Only'}`} />
          <div className="h-[calc(100%-60px)]">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={forecastData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                <defs>
                  {showConfidence && showMLP && (
                    <linearGradient id="colorMLP" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#ef4444" stopOpacity={0.15} />
                      <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                    </linearGradient>
                  )}
                  {showConfidence && showGCN && (
                    <linearGradient id="colorGCN" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#22c55e" stopOpacity={0.15} />
                      <stop offset="95%" stopColor="#22c55e" stopOpacity={0} />
                    </linearGradient>
                  )}
                  {showConfidence && showGAT && (
                    <linearGradient id="colorGAT" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#0ea5e9" stopOpacity={0.15} />
                      <stop offset="95%" stopColor="#0ea5e9" stopOpacity={0} />
                    </linearGradient>
                  )}
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" vertical={false} />
                <XAxis dataKey="week" stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} />
                <YAxis stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px' }}
                  formatter={(value: number, name: string) => [value.toLocaleString(), name]}
                />
                <Legend />

                {/* Confidence bands */}
                {showConfidence && showMLP && (
                  <Area
                    type="monotone"
                    dataKey="mlp_upper"
                    stroke="none"
                    fill="url(#colorMLP)"
                    fillOpacity={1}
                    name="MLP 95% CI"
                  />
                )}
                {showConfidence && showMLP && (
                  <Area
                    type="monotone"
                    dataKey="mlp_lower"
                    stroke="none"
                    fill="#020617"
                    fillOpacity={1}
                    name="MLP Lower"
                  />
                )}

                {showConfidence && showGCN && (
                  <Area
                    type="monotone"
                    dataKey="gcn_upper"
                    stroke="none"
                    fill="url(#colorGCN)"
                    fillOpacity={1}
                    name="GCN 95% CI"
                  />
                )}
                {showConfidence && showGCN && (
                  <Area
                    type="monotone"
                    dataKey="gcn_lower"
                    stroke="none"
                    fill="#020617"
                    fillOpacity={1}
                    name="GCN Lower"
                  />
                )}

                {showConfidence && showGAT && (
                  <Area
                    type="monotone"
                    dataKey="gat_upper"
                    stroke="none"
                    fill="url(#colorGAT)"
                    fillOpacity={1}
                    name="GAT 95% CI"
                  />
                )}
                {showConfidence && showGAT && (
                  <Area
                    type="monotone"
                    dataKey="gat_lower"
                    stroke="none"
                    fill="#020617"
                    fillOpacity={1}
                    name="GAT Lower"
                  />
                )}

                {/* Actual */}
                <Area
                  type="monotone"
                  dataKey="actual"
                  stroke="#f59e0b"
                  strokeWidth={2}
                  fill="none"
                  name="Actual"
                  dot={{ r: 4, strokeWidth: 2 }}
                />

                {/* Model forecasts */}
                {showMLP && (
                  <Line
                    type="monotone"
                    dataKey="mlp"
                    stroke={modelColors.mlp}
                    strokeWidth={2}
                    strokeDasharray="5 5"
                    dot={false}
                    name="MLP"
                  />
                )}
                {showGCN && (
                  <Line
                    type="monotone"
                    dataKey="gcn"
                    stroke={modelColors.gcn}
                    strokeWidth={2}
                    strokeDasharray="5 5"
                    dot={false}
                    name="GCN"
                  />
                )}
                {showGAT && (
                  <Line
                    type="monotone"
                    dataKey="gat"
                    stroke={modelColors.gat}
                    strokeWidth={3}
                    dot={{ r: 4, strokeWidth: 2 }}
                    name="GAT (Best)"
                  />
                )}
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </motion.div>
      </div>

      {/* Model Performance Summary */}
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }} className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <KPICard label="MLP MAE" value="3.64" change="±1.64" trend="down" />
        <KPICard label="GCN MAE" value="0.82" change="±0.04" trend="up" />
        <KPICard label="GAT MAE" value="0.81" change="±0.06" trend="up" />
      </motion.div>
    </div>
  )
}