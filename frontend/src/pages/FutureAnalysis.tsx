import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, BarChart, Bar, PieChart, Pie, Cell } from 'recharts'
import { Card, KPICard } from '../components/ui/Card'
import { CardHeader } from '../components/ui/Card'

interface RegionData {
  name: string
  growth: number
  risk: number
  demand: number
  sensitivity: number
  topProducts: string[]
  peakWeeks: number[]
}

const regionData: RegionData[] = [
  { name: 'Southern', growth: 14.2, risk: 35, demand: 420000, sensitivity: 0.65, topProducts: ['Electronics', 'Pharma', 'Auto Parts'], peakWeeks: [44, 45, 10] },
  { name: 'Western', growth: 11.8, risk: 55, demand: 380000, sensitivity: 0.72, topProducts: ['Auto Parts', 'Pharma', 'Electronics'], peakWeeks: [44, 45, 10] },
  { name: 'Northern', growth: 10.5, risk: 45, demand: 350000, sensitivity: 0.60, topProducts: ['FMCG', 'Electronics', 'Apparel'], peakWeeks: [44, 9, 10] },
  { name: 'Eastern', growth: 9.2, risk: 70, demand: 280000, sensitivity: 0.85, topProducts: ['FMCG', 'Pharma', 'Grocery'], peakWeeks: [44, 35, 10] },
  { name: 'Central', growth: 8.5, risk: 30, demand: 180000, sensitivity: 0.40, topProducts: ['Grocery', 'FMCG', 'Apparel'], peakWeeks: [10, 44] },
  { name: 'North East', growth: 7.8, risk: 65, demand: 95000, sensitivity: 0.78, topProducts: ['Grocery', 'FMCG', 'Pharma'], peakWeeks: [35, 44] },
]

const festivals = [
  { name: 'Diwali', weeks: [43, 44], multiplier: 2.0, regions: ['All'] },
  { name: 'Dussehra', weeks: [40], multiplier: 1.5, regions: ['All'] },
  { name: 'Navratri', weeks: [39], multiplier: 1.4, regions: ['Western', 'Northern'] },
  { name: 'Holi', weeks: [9], multiplier: 1.3, regions: ['Northern', 'Western', 'Central'] },
  { name: 'Eid ul Fitr', weeks: [18], multiplier: 1.6, regions: ['All'] },
  { name: 'Eid ul Adha', weeks: [24], multiplier: 1.5, regions: ['All'] },
  { name: 'Ganesh Chaturthi', weeks: [36], multiplier: 1.4, regions: ['Western', 'Southern'] },
  { name: 'Pongal/Makar Sankranti', weeks: [1], multiplier: 1.2, regions: ['Southern'] },
  { name: 'Onam', weeks: [32], multiplier: 1.3, regions: ['Southern'] },
  { name: 'Christmas', weeks: [51], multiplier: 1.4, regions: ['All'] },
]

export default function FutureAnalysis() {
  const [selectedRegion, setSelectedRegion] = useState<string | null>(null)
  const [viewMode, setViewMode] = useState<'growth-risk' | 'rankings' | 'calendar'>('growth-risk')
  const [whatIfScenario, setWhatIfScenario] = useState<string>('none')

  const insights = [
    {
      title: 'Southern India Growth Surge',
      description: 'Southern states (Karnataka, Tamil Nadu, Telangana) show 14.2% YoY demand growth driven by electronics and pharma sectors. Peak during Diwali (Week 44).',
      type: 'growth' as const,
      priority: 'high',
    },
    {
      title: 'Campaign Stockout Risk - Eastern India',
      description: 'Eastern states (West Bengal, Odisha, Jharkhand) face 70% stockout risk during mega-sale campaigns (Weeks 40-44) when promotional lift exceeds warehouse capacity.',
      type: 'risk' as const,
      priority: 'high',
    },
    {
      title: 'Diwali Demand Spike',
      description: 'Week 43-44 sees 2.0x demand across all regions. Electronics and FMCG lead. Ensure inventory positioned 2 weeks prior.',
      type: 'opportunity' as const,
      priority: 'medium',
    },
    {
      title: 'Port Strike Exposure - JNPT',
      description: 'JNPT handles 40% of container traffic. 3-week closure would cascade to 35% demand drop in Western region.',
      type: 'risk' as const,
      priority: 'high',
    },
  ]

  if (!selectedRegion && viewMode !== 'calendar') {
    return (
      <div className="h-[calc(100vh-80px)]">
        {/* Toolbar */}
        <div className="glass-dark border-b border-dark-700 p-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold text-dark-100">Future Analysis</h2>
            <p className="text-sm text-dark-400">Regional rankings, growth-risk analysis & what-if scenarios</p>
          </div>
          <div className="flex items-center gap-4">
            <div className="flex bg-dark-700/50 rounded-lg p-1">
              {(['growth-risk', 'rankings', 'calendar'] as const).map(mode => (
                <button
                  key={mode}
                  onClick={() => setViewMode(mode)}
                  className={`px-4 py-1.5 text-sm rounded-md transition-all ${
                    viewMode === mode
                      ? 'bg-primary-500 text-white shadow-lg'
                      : 'text-dark-400 hover:text-dark-100'
                  }`}
                >
                  {mode === 'growth-risk' ? 'Growth vs Risk' : mode === 'rankings' ? 'Rankings' : 'Festival Calendar'}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="p-6 space-y-6">
          {/* Auto-generated Insights */}
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="space-y-4">
            <h3 className="text-lg font-bold text-dark-100">🧠 Auto-Generated Insights</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              {insights.map((insight, i) => (
                <motion.div key={i} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 * i }} className={`glass-dark rounded-xl p-6 border-l-4 ${
                  insight.type === 'growth' ? 'border-green-500' :
                  insight.type === 'risk' ? 'border-red-500' :
                  'border-yellow-500'
                }`}>
                  <div className="flex items-center gap-2 mb-2">
                    <span className={`px-2 py-1 text-xs rounded-full ${
                      insight.type === 'growth' ? 'bg-green-500/20 text-green-400' :
                      insight.type === 'risk' ? 'bg-red-500/20 text-red-400' :
                      'bg-yellow-500/20 text-yellow-400'
                    }`}>
                      {insight.type.charAt(0).toUpperCase() + insight.type.slice(1)}
                    </span>
                    <span className={`px-2 py-1 text-xs rounded-full ${
                      insight.priority === 'high' ? 'bg-red-500/20 text-red-400' :
                      insight.priority === 'medium' ? 'bg-yellow-500/20 text-yellow-400' :
                      'bg-green-500/20 text-green-400'
                    }`}>
                      {insight.priority}
                    </span>
                  </div>
                  <h4 className="font-semibold text-dark-100 mb-1">{insight.title}</h4>
                  <p className="text-sm text-dark-400">{insight.description}</p>
                </motion.div>
              ))}
            </div>
          </motion.div>

          {/* Region Selector */}
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="glass-dark rounded-xl border border-dark-700 p-6">
            <h3 className="text-lg font-bold text-dark-100 mb-4">Select Region for Detailed Analysis</h3>
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
              {regionData.map((region, i) => (
                <motion.button
                  key={region.name}
                  onClick={() => setSelectedRegion(region.name)}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.05 * i }}
                  className={`p-4 rounded-xl text-left transition-all ${
                    selectedRegion === region.name
                      ? 'bg-primary-500/20 border-primary-500/50'
                      : 'glass-dark hover:border-primary-500/50'
                  } border`}
                >
                  <div className="flex items-center justify-between mb-2">
                    <h4 className="font-bold text-dark-100">{region.name}</h4>
                    <span className={`px-2 py-1 text-xs rounded-full ${
                      region.risk > 50 ? 'bg-red-500/20 text-red-400' :
                      region.risk > 30 ? 'bg-yellow-500/20 text-yellow-400' :
                      'bg-green-500/20 text-green-400'
                    }`}>
                      Risk: {region.risk}%
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-sm">
                    <div><span className="text-dark-400">Growth</span><div className="font-semibold text-green-400">+{region.growth}%</div></div>
                    <div><span className="text-dark-400">Demand</span><div className="font-semibold text-dark-100">{Math.round(region.demand/1000)}K</div></div>
                    <div><span className="text-dark-400">Sensitivity</span><div className="font-semibold text-yellow-400">{Math.round(region.sensitivity * 100)}%</div></div>
                    <div><span className="text-dark-400">Peak</span><div className="font-semibold text-dark-100">Wk {region.peakWeeks.join(', ')}</div></div>
                  </div>
                  <div className="mt-3 text-xs text-dark-400">Top: {region.topProducts.slice(0, 2).join(', ')}</div>
                </motion.button>
              ))}
            </div>
          </motion.div>
        </div>
      </div>
    )
  }

  if (viewMode === 'calendar') {
    return (
      <div className="h-[calc(100vh-80px)]">
        <div className="glass-dark border-b border-dark-700 p-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold text-dark-100">Festival Calendar</h2>
            <p className="text-sm text-dark-400">Demand multipliers by week across regions</p>
          </div>
          <button onClick={() => { setViewMode('growth-risk'); setSelectedRegion(null); }} className="px-4 py-2 glass-dark hover:border-primary-500/50 rounded-lg text-sm">← Back</button>
        </div>
        <div className="p-6 overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-dark-400 border-b border-dark-700">
                <th className="pb-3 font-medium w-40">Festival</th>
                <th className="pb-3 font-medium">Peak Weeks</th>
                <th className="pb-3 font-medium">Multiplier</th>
                <th className="pb-3 font-medium">Regions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-dark-700">
              {festivals.map((f, i) => (
                <tr key={f.name} className="hover:bg-dark-700/50">
                  <td className="py-3 font-medium text-dark-100">{f.name}</td>
                  <td className="py-3 text-dark-300">Week {f.weeks.join(', ')}</td>
                  <td className="py-3 font-semibold text-primary-400">{f.multiplier}x</td>
                  <td className="py-3 text-dark-400">{f.regions.join(', ')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    )
  }

  const region = regionData.find(r => r.name === selectedRegion)!

  return (
    <div className="h-[calc(100vh-80px)]">
      <div className="glass-dark border-b border-dark-700 p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <button onClick={() => { setSelectedRegion(null); setViewMode('growth-risk'); }} className="p-2 glass-dark hover:border-primary-500/50 rounded-lg">
            <svg className="w-5 h-5 text-dark-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 19l-7-7m0 0l7-7m0 0l7 7m-7 7h18"/></svg>
          </button>
          <div>
            <h2 className="text-xl font-bold text-dark-100 flex items-center gap-2">{selectedRegion} Region</h2>
            <p className="text-sm text-dark-400">Growth: +{region.growth}% • Risk: {region.risk}% • Sensitivity: {Math.round(region.sensitivity * 100)}%</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={() => setSelectedRegion(null)} className="px-4 py-2 glass-dark hover:border-primary-500/50 rounded-lg text-sm">← All Regions</button>
        </div>
      </div>

      <div className="p-6 space-y-6">
        {/* KPI Cards */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <KPICard label="Forecast Growth" value={`+${region.growth}%`} trend="up" />
          <KPICard label="Disruption Risk" value={`${region.risk}%`} trend={region.risk > 50 ? 'down' : 'neutral'} />
          <KPICard label="Total Demand" value={`${Math.round(region.demand/1000)}K units`} />
          <KPICard label="Disruption Sensitivity" value={`${Math.round(region.sensitivity * 100)}%`} />
        </motion.div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="glass-dark rounded-xl border border-dark-700 p-6">
            <CardHeader title="Growth vs Risk Positioning" subtitle="All regions • Bubble size = Total Demand" />
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <ScatterChart>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                  <XAxis dataKey="risk" name="Disruption Risk %" stroke="#64748b" domain={[0, 100]} />
                  <YAxis dataKey="growth" name="Growth %" stroke="#64748b" domain={[0, 20]} />
                  <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px' }} />
                  <Legend />
                  <Scatter
                    name="Regions"
                    data={regionData.map(r => ({ ...r, fill: r.name === selectedRegion ? '#0ea5e9' : '#64748b' }))}
                    fill="fill"
                    shape="circle"
                  >
                    {regionData.map((r, i) => (
                      <Cell key={i} fill={r.name === selectedRegion ? '#0ea5e9' : '#64748b'} />
                    ))}
                  </Scatter>
                </ScatterChart>
              </ResponsiveContainer>
            </div>
          </motion.div>

          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="glass-dark rounded-xl border border-dark-700 p-6">
            <CardHeader title="Top Products & Peak Weeks" subtitle="Regional demand drivers" />
            <div className="space-y-4">
              <div>
                <h4 className="font-medium text-dark-100 mb-3">Top Products</h4>
                <div className="flex flex-wrap gap-2">
                  {region.topProducts.map((p, i) => (
                    <motion.span key={i} initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.1 * i }} className="px-3 py-1 bg-primary-500/20 text-primary-400 text-sm rounded-full">
                      {p}
                    </motion.span>
                  ))}
                </div>
              </div>
              <div>
                <h4 className="font-medium text-dark-100 mb-3">Peak Demand Weeks</h4>
                <div className="flex flex-wrap gap-2">
                  {region.peakWeeks.map((w, i) => (
                    <motion.span key={i} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 * i }} className="px-3 py-1 bg-yellow-500/20 text-yellow-400 text-sm rounded-full">
                      Week {w}
                    </motion.span>
                  ))}
                </div>
              </div>
            </div>
          </motion.div>
        </div>

        {/* What-If Analysis */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }} className="glass-dark rounded-xl border border-dark-700 p-6">
          <h3 className="text-lg font-bold text-dark-100 mb-4 flex items-center gap-2">
            <span className="px-2 py-1 bg-yellow-500/20 text-yellow-400 text-xs rounded">What-If</span>
            Scenario Analysis
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {[
              { scenario: 'Marketing Surge', impact: 'Demand +28%', risk: 'Stockout +25%', color: '#0ea5e9' },
              { scenario: 'Port Strike (JNPT)', impact: 'Demand -35%', risk: 'Risk +40%', color: '#ef4444' },
              { scenario: 'Festival Spike (Diwali)', impact: 'Demand +120%', risk: 'Stockout Risk', color: '#f59e0b' },
            ].map((s, i) => (
              <motion.div key={i} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 * i }} className="glass-dark/50 rounded-xl p-4 border-l-4" style={{ borderLeftColor: s.color }}>
                <h4 className="font-semibold text-dark-100 mb-2">{s.scenario}</h4>
                <div className="grid grid-cols-2 gap-2 text-sm">
                  <div><span className="text-dark-400">Demand Impact</span><div className="font-semibold text-red-400">{s.impact}</div></div>
                  <div><span className="text-dark-400">Risk Change</span><div className="font-semibold text-yellow-400">{s.risk}</div></div>
                </div>
              </motion.div>
            ))}
          </div>
        </motion.div>
      </div>
    </div>
  )
}