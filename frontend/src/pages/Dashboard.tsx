import { motion } from 'framer-motion'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, AreaChart, Area, PieChart, Pie, Cell } from 'recharts'
import { Card, KPICard, CardHeader } from '../components/ui/Card'
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'

const COLORS = ['#0ea5e9', '#22c55e', '#f59e0b', '#ef4444', '#a855f7']

export default function Dashboard() {
  const { data: metrics } = useQuery({ queryKey: ['metrics'], queryFn: api.getMetrics })
  const { data: forecasts } = useQuery({ queryKey: ['forecasts'], queryFn: api.getForecasts })
  const { data: disruptions } = useQuery({ queryKey: ['disruptions'], queryFn: api.getDisruptions })

  // Demo data
  const kpis = [
    { label: 'Best Model (GAT)', value: 'MAE 0.81', change: 'vs MLP 3.64', trend: 'up' as const },
    { label: 'Forecast Accuracy', value: '94.2%', change: '+2.1% vs last month', trend: 'up' as const },
    { label: 'Total Demand (Next 4W)', value: '2.4M units', change: '+8.5% YoY', trend: 'up' as const },
    { label: 'High-Risk Regions', value: '3', change: 'Campaign surge exposure', trend: 'down' as const },
  ]

  const demandData = [
    { week: 'W1', actual: 1200, mlp: 1180, gcn: 1195, gat: 1198 },
    { week: 'W2', actual: 1350, mlp: 1320, gcn: 1345, gat: 1348 },
    { week: 'W3', actual: 1100, mlp: 1080, gcn: 1095, gat: 1098 },
    { week: 'W4', actual: 1450, mlp: 1420, gcn: 1440, gat: 1445 },
    { week: 'W5', actual: 1300, mlp: 1270, gcn: 1290, gat: 1295 },
    { week: 'W6', actual: 1550, mlp: 1510, gcn: 1535, gat: 1542 },
    { week: 'W7', actual: 1250, mlp: 1220, gcn: 1240, gat: 1245 },
    { week: 'W8', actual: 1400, mlp: 1360, gcn: 1385, gat: 1392 },
  ]

  const modelComparison = [
    { name: 'MLP', mae: 3.64, rmse: 5.23, color: '#ef4444' },
    { name: 'GCN', mae: 0.82, rmse: 1.03, color: '#22c55e' },
    { name: 'GAT', mae: 0.81, rmse: 1.02, color: '#0ea5e9' },
  ]

  const regionRisk = [
    { name: 'Western India', risk: 85, factor: 'Big Sale Surge' },
    { name: 'Eastern India', risk: 72, factor: 'Festive Promo' },
    { name: 'North East', risk: 68, factor: 'Transit Lead Time' },
    { name: 'South India', risk: 45, factor: 'Port Strike' },
    { name: 'Central', risk: 30, factor: 'Low' },
  ]

  return (
    <div className="space-y-6">
      {/* Header */}
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-dark-100">Dashboard</h1>
          <p className="text-dark-400 mt-1">Real-time supply chain intelligence overview</p>
        </div>
        <div className="flex items-center gap-4">
          <select className="glass-dark border-dark-600 px-4 py-2 rounded-lg text-sm">
            <option>Last 4 Weeks</option>
            <option>Last 8 Weeks</option>
            <option>Last 12 Weeks</option>
          </select>
        </div>
      </motion.div>

      {/* KPI Cards */}
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {kpis.map((kpi, i) => (
          <motion.div key={i} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 * i }}>
            <KPICard {...kpi} />
          </motion.div>
        ))}
      </motion.div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="glass-dark rounded-xl border border-dark-700 p-6">
          <CardHeader title="Demand Forecast vs Actual" subtitle="Last 8 weeks • All models" />
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={demandData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorActual" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#f59e0b" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#f59e0b" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="colorGAT" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0ea5e9" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#0ea5e9" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" vertical={false} />
                <XAxis dataKey="week" stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} />
                <YAxis stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px' }} />
                <Legend />
                <Area type="monotone" dataKey="actual" stroke="#f59e0b" fillOpacity={1} fill="url(#colorActual)" name="Actual" strokeWidth={2} />
                <Area type="monotone" dataKey="gat" stroke="#0ea5e9" fillOpacity={1} fill="url(#colorGAT)" name="GAT" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="glass-dark rounded-xl border border-dark-700 p-6">
          <CardHeader title="Model Performance Comparison" subtitle="MAE & RMSE across 5 seeds" />
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={modelComparison} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" vertical={false} />
                <XAxis dataKey="name" stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} />
                <YAxis yAxisId="left" stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} domain={[0, 6]} />
                <YAxis yAxisId="right" orientation="right" stroke="#64748b" fontSize={12} tickLine={false} axisLine={false} domain={[0, 6]} />
                <Tooltip contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '8px' }} />
                <Legend />
                <Line yAxisId="left" type="monotone" dataKey="mae" stroke="#f59e0b" strokeWidth={3} dot={{ r: 6 }} name="MAE" />
                <Line yAxisId="right" type="monotone" dataKey="rmse" stroke="#0ea5e9" strokeWidth={3} dot={{ r: 6 }} name="RMSE" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </motion.div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="lg:col-span-2 glass-dark rounded-xl border border-dark-700 p-6">
          <CardHeader title="Regional Risk Assessment" subtitle="Marketing & disruption exposure" />
          <div className="space-y-4">
            {regionRisk.map((region, i) => (
              <motion.div key={i} initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.1 * i }} className="flex items-center justify-between p-4 glass-dark/50 rounded-lg">
                <div className="flex items-center gap-4">
                  <div className="w-3 h-3 rounded-full bg-primary-500" />
                  <div>
                    <p className="font-medium text-dark-100">{region.name}</p>
                    <p className="text-xs text-dark-400">{region.factor} exposure</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="w-32 h-2 bg-dark-700 rounded-full overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${region.risk}%` }}
                      transition={{ delay: 0.2 * i, duration: 0.8 }}
                      className="h-full bg-gradient-to-r from-green-500 via-yellow-500 to-red-500 rounded-full"
                    />
                  </div>
                  <span className="text-sm font-semibold text-dark-100 w-12 text-right">{region.risk}%</span>
                </div>
              </motion.div>
            ))}
          </div>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }} className="glass-dark rounded-xl border border-dark-700 p-6">
          <CardHeader title="Recent Disruptions" subtitle="Last 7 days" />
          <div className="space-y-3">
            {[
              { type: 'Flash Sale Surge', region: 'Western India', severity: 'High', time: '2h ago' },
              { type: 'Port Strike', region: 'JNPT', severity: 'Medium', time: '5h ago' },
              { type: 'Demand Spike', region: 'Mumbai', severity: 'Low', time: '1d ago' },
            ].map((d, i) => (
              <motion.div key={i} initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.1 * i }} className="flex items-center justify-between p-3 glass-dark/50 rounded-lg">
                <div>
                  <p className="font-medium text-dark-100">{d.type}</p>
                  <p className="text-xs text-dark-400">{d.region} • {d.time}</p>
                </div>
                <span className={`px-2 py-1 text-xs rounded-full ${
                  d.severity === 'High' ? 'bg-red-500/20 text-red-400' :
                  d.severity === 'Medium' ? 'bg-yellow-500/20 text-yellow-400' :
                  'bg-green-500/20 text-green-400'
                }`}>{d.severity}</span>
              </motion.div>
            ))}
          </div>
        </motion.div>
      </div>
    </div>
  )
}