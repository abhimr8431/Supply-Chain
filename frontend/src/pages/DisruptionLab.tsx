import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, BarChart, Bar } from 'recharts'
import { Card, KPICard } from '../components/ui/Card'
import { Tooltip as UITooltip } from '../components/ui/Tooltip'
import { CardHeader } from '../components/ui/Card'

type Scenario = 'marketing_surge' | 'port_strike' | 'regional_demand_drop' | 'festival_demand_spike' | 'factory_capacity' | 'supply_link' | 'demand_shock' | 'combined'

const SCENARIOS: { id: Scenario; name: string; description: string; icon: string; color: string }[] = [
  { id: 'marketing_surge', name: 'Marketing Campaign Surge', description: 'Flash sale & ad-spend spike across metro markets', icon: '📣', color: '#0ea5e9' },
  { id: 'port_strike', name: 'Port Strike', description: 'Port closure/strike (JNPT, Chennai, Mundra)', icon: '🚢', color: '#ef4444' },
  { id: 'regional_demand_drop', name: 'Regional Slowdown', description: 'Regional economic slowdown', icon: '📉', color: '#f59e0b' },
  { id: 'festival_demand_spike', name: 'Festival Spike', description: 'Festival demand surge (Diwali, Eid)', icon: '🪔', color: '#a855f7' },
  { id: 'factory_capacity', name: 'Factory Capacity Cut', description: 'Factory capacity reduction (Chennai, Gujarat)', icon: '🏭', color: '#22c55e' },
  { id: 'supply_link', name: 'Supply Link Break', description: 'Road/rail disruption', icon: '🔗', color: '#64748b' },
  { id: 'demand_shock', name: 'Demand Shock', description: 'Sudden demand spike', icon: '⚡', color: '#f97316' },
  { id: 'combined', name: 'Combined Scenario', description: 'Multiple simultaneous disruptions', icon: '⚠️', color: '#ec4899' },
]

const SEVERITY_LABELS = { 0.1: 'Low', 0.2: 'Moderate', 0.3: 'Significant', 0.4: 'High', 0.5: 'Severe', 0.6: 'Critical', 0.7: 'Extreme', 0.8: 'Catastrophic', 0.9: 'Apocalyptic', 1.0: 'Total' }

export default function DisruptionLab() {
  const [selectedScenario, setSelectedScenario] = useState<Scenario>('marketing_surge')
  const [severity, setSeverity] = useState(0.3)
  const [affectedRegion, setAffectedRegion] = useState('Western_Ghats')
  const [running, setRunning] = useState(false)
  const [results, setResults] = useState<any>(null)
  const [comparisonData, setComparisonData] = useState<any[]>([])

  const scenario = SCENARIOS.find(s => s.id === selectedScenario)!

  const regions = [
    { id: 'Western_Ghats', name: 'Western Ghats', states: ['Maharashtra', 'Goa', 'Karnataka', 'Kerala', 'Tamil Nadu'] },
    { id: 'Eastern_India', name: 'Eastern India', states: ['West Bengal', 'Odisha', 'Jharkhand', 'Bihar'] },
    { id: 'North_East', name: 'North East', states: ['Assam', 'Meghalaya', 'Tripura', 'Manipur', 'Nagaland', 'Arunachal Pradesh', 'Mizoram', 'Sikkim'] },
    { id: 'Western_India', name: 'Western India', states: ['Gujarat', 'Rajasthan', 'Madhya Pradesh'] },
    { id: 'Coastal_States', name: 'All Coastal States', states: ['Tamil Nadu', 'Karnataka', 'Kerala', 'Andhra Pradesh', 'Odisha', 'West Bengal', 'Maharashtra', 'Gujarat'] },
  ]

  const ports = ['JNPT', 'Mundra', 'Chennai', 'Visakhapatnam', 'Kolkata_Haldia', 'Kochi', 'Tuticorin']

  const runSimulation = async () => {
    setRunning(true)
    await new Promise(r => setTimeout(r, 1500))

    // Generate mock results
    const baseMAE = { mlp: 3.64, gcn: 0.82, gat: 0.81 }
    const impact = 1 + severity * 2

    const newResults = {
      scenario: selectedScenario,
      severity,
      region: affectedRegion,
      models: Object.entries(baseMAE).map(([model, base]) => ({
        model: model.toUpperCase(),
        baseline: base,
        disrupted: Math.round(base * impact * 100) / 100,
        degradation: Math.round(((base * impact - base) / base) * 1000) / 10,
      })),
      affectedNodes: Math.round(20 * severity),
      edgesRemoved: Math.round(50 * severity),
      demandImpact: Math.round(severity * 100) / 100,
    }

    setResults(newResults)

    // Generate comparison data
    const sevs = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
    const comp = sevs.map(s => ({
      severity: s,
      mlp: Math.round(baseMAE.mlp * (1 + s * 2) * 100) / 100,
      gcn: Math.round(baseMAE.gcn * (1 + s * 1.5) * 100) / 100,
      gat: Math.round(baseMAE.gat * (1 + s * 1.3) * 100) / 100,
    }))
    setComparisonData(comp)

    setRunning(false)
  }

  useEffect(() => {
    runSimulation()
  }, [selectedScenario, severity, affectedRegion])

  return (
    <div className="h-[calc(100vh-80px)] flex flex-col">
      {/* Toolbar */}
      <div className="glass-dark border-b border-dark-700 p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4 flex-wrap">
          <div>
            <h2 className="text-xl font-bold text-dark-100 flex items-center gap-2">
              <span style={{ fontSize: '1.5rem' }}>{scenario.icon}</span>
              {scenario.name}
            </h2>
            <p className="text-sm text-dark-400">{scenario.description}</p>
          </div>

          {/* Scenario Selector */}
          <select
            value={selectedScenario}
            onChange={(e) => setSelectedScenario(e.target.value as Scenario)}
            className="glass-dark border-none text-dark-100 text-sm rounded-lg px-3 py-1 focus:outline-none focus:ring-2 focus:ring-primary-500"
          >
            {SCENARIOS.map(s => (
              <option key={s.id} value={s.id}>{s.icon} {s.name}</option>
            ))}
          </select>

          {/* Severity Slider */}
          <div className="flex items-center gap-4 glass-dark px-4 py-2 rounded-lg min-w-[300px]">
            <span className="text-xs text-dark-400 w-24">Severity</span>
            <input
              type="range"
              min="0.1"
              max="1.0"
              step="0.1"
              value={severity}
              onChange={(e) => setSeverity(Number(e.target.value))}
              className="flex-1 accent-primary-500 h-2"
            />
            <span className="text-sm font-medium text-primary-400 w-24 text-right">
              {SEVERITY_LABELS[severity as keyof typeof SEVERITY_LABELS] || `${Math.round(severity * 100)}%`}
            </span>
          </div>

          {/* Region/Port Selector */}
          {['marketing_surge', 'regional_demand_drop'].includes(selectedScenario) && (
            <select
              value={affectedRegion}
              onChange={(e) => setAffectedRegion(e.target.value)}
              className="glass-dark border-none text-dark-100 text-sm rounded-lg px-3 py-1 focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              {regions.map(r => (
                <option key={r.id} value={r.id}>{r.name}</option>
              ))}
            </select>
          )}

          {selectedScenario === 'port_strike' && (
            <select
              value={affectedRegion}
              onChange={(e) => setAffectedRegion(e.target.value)}
              className="glass-dark border-none text-dark-100 text-sm rounded-lg px-3 py-1 focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              {ports.map(p => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
          )}

          <button
            onClick={runSimulation}
            disabled={running}
            className="px-6 py-2 bg-primary-500 hover:bg-primary-600 text-white font-medium rounded-lg transition-colors disabled:opacity-50 flex items-center gap-2"
          >
            {running ? (
              <>
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                Running...
              </>
            ) : (
              <>
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
                Run Simulation
              </>
            )}
          </button>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs text-dark-400">Models:</span>
          <div className="flex gap-1">
            {['MLP', 'GCN', 'GAT'].map(m => (
              <span key={m} className="px-2 py-0.5 text-xs rounded bg-primary-500/20 text-primary-400">{m}</span>
            ))}
          </div>
        </div>
      </div>

      {/* Results */}
      <div className="flex-1 overflow-y-auto">
        {results && (
          <div className="p-6 space-y-6">
            {/* Impact Summary */}
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="grid grid-cols-1 md:grid-cols-4 gap-6">
              <KPICard label="MLP MAE Degradation" value={`${results.models.find((m: any) => m.model === 'MLP')?.degradation || 0}%`} trend="down" />
              <KPICard label="GCN MAE Degradation" value={`${results.models.find((m: any) => m.model === 'GCN')?.degradation || 0}%`} trend="down" />
              <KPICard label="GAT MAE Degradation" value={`${results.models.find((m: any) => m.model === 'GAT')?.degradation || 0}%`} trend="down" />
              <KPICard label="Affected Nodes" value={results.affectedNodes} />
            </motion.div>

            {/* Model Comparison Chart */}
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="glass-dark rounded-xl border border-dark-700 p-6">
              <CardHeader title="MAE Under Disruption" subtitle={`Severity: ${SEVERITY_LABELS[severity as keyof typeof SEVERITY_LABELS]} (${Math.round(severity * 100)}%)`} />
              <div className="h-80">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={comparisonData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#334155" vertical={false} />
                    <XAxis dataKey="severity" stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} tickFormatter={(v) => `${Math.round(v * 100)}%`} />
                    <YAxis stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} />
                    <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px' }} />
                    <Legend />
                    <Line type="monotone" dataKey="mlp" stroke="#ef4444" strokeWidth={2} dot={{ r: 4 }} name="MLP" />
                    <Line type="monotone" dataKey="gcn" stroke="#22c55e" strokeWidth={2} dot={{ r: 4 }} name="GCN" />
                    <Line type="monotone" dataKey="gat" stroke="#0ea5e9" strokeWidth={3} dot={{ r: 5 }} name="GAT" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </motion.div>

            {/* Degradation Breakdown */}
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }} className="glass-dark rounded-xl border border-dark-700 p-6">
              <CardHeader title="Model Degradation Breakdown" subtitle="Percentage increase in MAE vs baseline" />
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-dark-400 border-b border-dark-700">
                      <th className="pb-3 font-medium">Model</th>
                      <th className="pb-3 font-medium text-right">Baseline MAE</th>
                      <th className="pb-3 font-medium text-right">Disrupted MAE</th>
                      <th className="pb-3 font-medium text-right">Degradation</th>
                      <th className="pb-3 font-medium text-right">Resilience Score</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-dark-700">
                    {results.models.map((m: any, i: number) => (
                      <motion.tr key={m.model} initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.1 * i }}>
                        <td className="py-3 font-medium text-dark-100">{m.model}</td>
                        <td className="py-3 text-right text-dark-300">{m.baseline.toFixed(2)}</td>
                        <td className="py-3 text-right text-dark-300">{m.disrupted.toFixed(2)}</td>
                        <td className="py-3 text-right text-red-400 font-medium">+{m.degradation.toFixed(1)}%</td>
                        <td className="py-3 text-right">
                          <span className={`px-2 py-1 text-xs rounded-full ${
                            m.degradation < 20 ? 'bg-green-500/20 text-green-400' :
                            m.degradation < 50 ? 'bg-yellow-500/20 text-yellow-400' :
                            'bg-red-500/20 text-red-400'
                          }`}>
                            {m.degradation < 20 ? 'High' : m.degradation < 50 ? 'Medium' : 'Low'}
                          </span>
                        </td>
                      </motion.tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </motion.div>

            {/* Impact Details */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="glass-dark rounded-xl border border-dark-700 p-6">
                <h4 className="font-medium text-dark-100 mb-4">Network Impact</h4>
                <div className="space-y-3">
                  <div className="flex justify-between">
                    <span className="text-dark-400">Affected Nodes</span>
                    <span className="font-bold text-dark-100">{results.affectedNodes}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-dark-400">Edges Removed</span>
                    <span className="font-bold text-dark-100">{results.edgesRemoved}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-dark-400">Demand Impact</span>
                    <span className="font-bold text-red-400">-{results.demandImpact}%</span>
                  </div>
                </div>
              </motion.div>

              <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="glass-dark rounded-xl border border-dark-700 p-6">
                <h4 className="font-medium text-dark-100 mb-4">Affected Region</h4>
                <p className="text-dark-300">{regions.find(r => r.id === affectedRegion)?.name || affectedRegion}</p>
                <p className="text-xs text-dark-500 mt-1">States: {regions.find(r => r.id === affectedRegion)?.states.join(', ')}</p>
              </motion.div>

              <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }} className="glass-dark rounded-xl border border-dark-700 p-6">
                <h4 className="font-medium text-dark-100 mb-4">Scenario Parameters</h4>
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between"><span className="text-dark-400">Scenario</span><span className="font-medium">{scenario.name}</span></div>
                  <div className="flex justify-between"><span className="text-dark-400">Severity</span><span className="font-medium">{SEVERITY_LABELS[severity as keyof typeof SEVERITY_LABELS]}</span></div>
                  <div className="flex justify-between"><span className="text-dark-400">Type</span><span className="font-medium">{selectedScenario.replace('_', ' ')}</span></div>
                </div>
              </motion.div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}