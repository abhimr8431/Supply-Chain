import { motion } from 'framer-motion'

export default function About() {
  return (
    <div className="h-[calc(100vh-80px)] overflow-y-auto">
      <div className="p-6 max-w-4xl mx-auto space-y-12">
        {/* Header */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="text-center max-w-3xl mx-auto">
          <h1 className="text-4xl md:text-5xl font-bold text-dark-100 mb-4">About This Project</h1>
          <p className="text-lg text-dark-400">
            India Supply Chain Demand Forecasting & Disruption Analysis using Graph Neural Networks
          </p>
        </motion.div>

        {/* Problem Statement */}
        <motion.section initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="glass-dark rounded-xl border border-dark-700 p-8">
          <h2 className="text-2xl font-bold text-dark-100 mb-6 flex items-center gap-3">
            <svg className="w-6 h-6 text-primary-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
            </svg>
            Problem Statement
          </h2>
          <div className="space-y-4 text-dark-300 leading-relaxed">
            <p>
              India's supply chain network spans diverse geographies—from the high-consumption metros of Mumbai and Delhi to the industrial corridors of Gujarat and Tamil Nadu.
              Traditional demand forecasting methods treat each location independently, ignoring the complex interdependencies between suppliers, factories, warehouses, ports, and markets.
            </p>
            <p>
              This project addresses three critical gaps:
            </p>
            <ul className="list-disc list-inside space-y-2 pl-4">
              <li><strong>Graph-aware forecasting:</strong> Modeling supply chain topology as a graph enables information propagation across connected nodes</li>
              <li><strong>Disruption resilience:</strong> Simulating marketing campaign surges, port strikes, and factory shutdowns to measure model robustness</li>
              <li><strong>India-specific patterns:</strong> Incorporating festival seasons (Diwali, Eid, Holi), promotional campaigns, and regional growth factors</li>
            </ul>
          </div>
        </motion.section>

        {/* Methodology */}
        <motion.section initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }} className="glass-dark rounded-xl border border-dark-700 p-8">
          <h2 className="text-2xl font-bold text-dark-100 mb-6 flex items-center gap-3">
            <svg className="w-6 h-6 text-primary-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
            </svg>
            Methodology
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {[
              {
                title: 'Data Layer',
                items: [
                  '40+ Indian cities (Census 2011)',
                  '7 major ports (JNPT, Mundra, Chennai...)',
                  '12 industrial hubs (Chakan, Sriperumbudur...)',
                  '8 warehouses + 8 supplier regions',
                  '150 SKUs across 8 categories',
                  '156 weeks of weekly demand',
                ],
                color: '#0ea5e9',
              },
              {
                title: 'Graph Construction',
                items: [
                  'Nodes: Markets, Factories, Warehouses, Ports, Suppliers',
                  'Edges: Supplier→Factory→Warehouse→Market',
                  'Port→Factory/Warehouse→Market connections',
                  'Haversine distances + lead times',
                  'Transport modes: road/rail/sea/air',
                  'Capacity share weights',
                ],
                color: '#22c55e',
              },
              {
                title: 'Models',
                items: [
                  'MLP: 3-layer (64→128→H), ignores graph',
                  'GCN: 3-layer GCNConv (64 dim) + 2-layer head',
                  'GAT: 2-layer (8 heads → 1 head) + 2-layer head',
                  'Temporal split: 70/15/15 (no shuffling)',
                  '5 seeds: 42,43,44,45,46',
                  'Early stopping (patience=15)',
                ],
                color: '#a855f7',
              },
            ].map((section, i) => (
              <motion.div key={i} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 * i }} className="glass-dark/50 rounded-xl p-6 border-l-4" style={{ borderLeftColor: section.color }}>
                <h3 className="font-bold text-dark-100 mb-4 flex items-center gap-2">
                  <div className="w-2 h-2 rounded-full" style={{ backgroundColor: section.color }} />
                  {section.title}
                </h3>
                <ul className="space-y-2 text-sm text-dark-300">
                  {section.items.map((item, j) => (
                    <li key={j} className="flex items-center gap-2">
                      <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: section.color }} />
                      {item}
                    </li>
                  ))}
                </ul>
              </motion.div>
            ))}
          </div>
        </motion.section>

        {/* Results */}
        <motion.section initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }} className="glass-dark rounded-xl border border-dark-700 p-8">
          <h2 className="text-2xl font-bold text-dark-100 mb-6 flex items-center gap-3">
            <svg className="w-6 h-6 text-primary-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
            </svg>
            Key Results
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-dark-400 border-b border-dark-700">
                  <th className="pb-3 font-medium">Model</th>
                  <th className="pb-3 font-medium text-right">MAE (mean ± std)</th>
                  <th className="pb-3 font-medium text-right">RMSE (mean ± std)</th>
                  <th className="pb-3 font-medium text-right">MAPE</th>
                  <th className="pb-3 font-medium text-right">vs MLP</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-dark-700">
                {[
                  { model: 'MLP (Baseline)', mae: '3.64 ± 1.64', rmse: '5.23 ± 2.28', mape: '1,569%', improvement: '—' },
                  { model: 'GCN', mae: '0.82 ± 0.04', rmse: '1.03 ± 0.03', mape: '118%', improvement: '↓ 77% MAE' },
                  { model: 'GAT', mae: '0.81 ± 0.06', rmse: '1.02 ± 0.08', mape: '105%', improvement: '↓ 78% MAE' },
                ].map((row, i) => (
                  <tr key={i} className="hover:bg-dark-700/50">
                    <td className="py-3 font-medium text-dark-100">{row.model}</td>
                    <td className="py-3 text-right text-dark-300">{row.mae}</td>
                    <td className="py-3 text-right text-dark-300">{row.rmse}</td>
                    <td className="py-3 text-right text-dark-300">{row.mape}</td>
                    <td className="py-3 text-right font-medium text-green-400">{row.improvement}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="text-sm text-dark-400 mt-4">
              <strong>Key Finding:</strong> Graph Neural Networks (GCN, GAT) significantly outperform the MLP baseline by leveraging supply chain topology.
              GAT slightly edges out GCN with attention-based message passing. All results averaged over 5 seeds (42-46) with Wilcoxon signed-rank significance.
            </p>
          </div>
        </motion.section>

        {/* Disruption Scenarios */}
        <motion.section initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.4 }} className="glass-dark rounded-xl border border-dark-700 p-8">
          <h2 className="text-2xl font-bold text-dark-100 mb-6 flex items-center gap-3">
            <svg className="w-6 h-6 text-primary-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            Disruption Scenarios
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {[
              { name: 'Marketing Surge', desc: 'Promotional spend & discount spike across major consumer markets', severity: '15-60%', icon: '📣', color: '#0ea5e9' },
              { name: 'Port Strike', desc: 'Port closure at JNPT, Chennai, Mundra - cascading supply chain disruption', severity: '50-100%', icon: '🚢', color: '#ef4444' },
              { name: 'Regional Slowdown', desc: 'Economic slowdown in Eastern India, North East reducing demand', severity: '10-40%', icon: '📉', color: '#f59e0b' },
              { name: 'Festival Spike', desc: 'Diwali, Eid, Holi demand surges (1.5x-2.0x)', severity: '50-200%', icon: '🪔', color: '#a855f7' },
              { name: 'Factory Capacity Cut', desc: 'Capacity reduction at Chennai, Gujarat, Pune industrial hubs', severity: '20-80%', icon: '🏭', color: '#22c55e' },
              { name: 'Supply Link Break', desc: 'Road/rail disruption between supplier-factory-warehouse', severity: '10-50%', icon: '🔗', color: '#64748b' },
            ].map((scenario, i) => (
              <motion.div key={i} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 * i }} className="glass-dark/50 rounded-xl p-6 border-l-4" style={{ borderLeftColor: scenario.color }}>
                <div className="flex items-start gap-4">
                  <div className="w-12 h-12 rounded-xl flex items-center justify-center text-2xl" style={{ backgroundColor: `${scenario.color}20` }}>
                    {scenario.icon}
                  </div>
                  <div className="flex-1">
                    <h4 className="font-semibold text-dark-100 mb-1">{scenario.name}</h4>
                    <p className="text-sm text-dark-400 mb-2">{scenario.desc}</p>
                    <span className="px-2 py-1 text-xs rounded-full" style={{ backgroundColor: `${scenario.color}20`, color: scenario.color }}>
                      Severity: {scenario.severity}
                    </span>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        </motion.section>

        {/* Data Transparency */}
        <motion.section initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.5 }} className="glass-dark rounded-xl border border-dark-700 p-8 border-yellow-500/30">
          <h2 className="text-2xl font-bold text-dark-100 mb-6 flex items-center gap-3">
            <svg className="w-6 h-6 text-yellow-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            Data Source Transparency
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="glass-dark/50 rounded-xl p-6 border border-green-500/30">
              <h3 className="font-semibold text-green-400 mb-4 flex items-center gap-2">✅ REAL Geographic Data</h3>
              <ul className="space-y-2 text-sm text-dark-300">
                <li>40+ Indian cities from Census 2011 / OSM</li>
                <li>7 major ports from Ministry of Ports, Govt. of India</li>
                <li>Industrial hubs from industry surveys & govt. reports</li>
                <li>All coordinates verified within India bounds (8-37°N, 68-97°E)</li>
                <li>Haversine distances computed from real coordinates</li>
              </ul>
            </div>
            <div className="glass-dark/50 rounded-xl p-6 border border-blue-500/30">
              <h3 className="font-semibold text-blue-400 mb-4 flex items-center gap-2">🔬 SYNTHETIC Demand Data</h3>
              <ul className="space-y-2 text-sm text-dark-300">
                <li>150 SKUs across 8 categories (Electronics, FMCG, Pharma, etc.)</li>
                <li>156 weeks (3 years) weekly demand with trend + seasonality</li>
                <li>Indian festivals: Diwali, Eid, Holi, Pongal, Ganesh Chaturthi, Christmas</li>
                <li>Marketing campaign spend & discount elasticity by category</li>
                <li>Regional growth factors: South 10%, West 9%, North 8%, East 7%</li>
                <li>All synthetic nodes/edges flagged in metadata</li>
              </ul>
            </div>
          </div>
          <p className="text-sm text-dark-400 mt-6">
            <strong>Honest Disclosure:</strong> Demand time series are synthetically generated with realistic Indian patterns.
            Graph topology (nodes, edges, distances) uses real Indian geography.
            All synthetic components are clearly labeled in data, UI, and documentation.
          </p>
        </motion.section>

        {/* Limitations */}
        <motion.section initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.6 }} className="glass-dark rounded-xl border border-dark-700 p-8">
          <h2 className="text-2xl font-bold text-dark-100 mb-6 flex items-center gap-3">
            <svg className="w-6 h-6 text-red-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            Limitations & Future Work
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="glass-dark/50 rounded-xl p-6 border border-red-500/30">
              <h3 className="font-semibold text-red-400 mb-4">Current Limitations</h3>
              <ul className="space-y-2 text-sm text-dark-300">
                <li>Demand data is synthetic — no real sales validation</li>
                <li>Single product category per node (no multi-product per market)</li>
                <li>Static graph topology (no dynamic edge creation/removal)</li>
                <li>No external factors: fuel prices, policy changes, global events</li>
                <li>Single-step forecasting (no autoregressive multi-step)</li>
                <li>No inventory optimization or replenishment policies modeled</li>
              </ul>
            </div>
            <div className="glass-dark/50 rounded-xl p-6 border border-green-500/30">
              <h3 className="font-semibold text-green-400 mb-4">Future Enhancements</h3>
              <ul className="space-y-2 text-sm text-dark-300">
                <li>Integrate real Indian retail/e-commerce datasets (Kaggle, data.gov.in)</li>
                <li>Multi-product demand with category correlations</li>
                <li>Temporal graph networks for dynamic topology</li>
                <li>External regressors: marketing spend, discounts, economic indicators</li>
                <li>Autoregressive multi-horizon forecasting (4/8/12/26 weeks)</li>
                <li>Joint demand-inventory optimization</li>
                <li>Real-time disruption monitoring via news/satellite APIs</li>
              </ul>
            </div>
          </div>
        </motion.section>

        {/* Tech Stack */}
        <motion.section initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.7 }} className="glass-dark rounded-xl border border-dark-700 p-8">
          <h2 className="text-2xl font-bold text-dark-100 mb-6 flex items-center gap-3">
            <svg className="w-6 h-6 text-primary-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
            </svg>
            Technology Stack
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {[
              { title: 'ML Backend', items: ['Python 3.11+', 'PyTorch 2.4+', 'PyTorch Geometric 2.4+', 'FastAPI', 'Pydantic', 'SQLite', 'Pandas/NumPy', 'scikit-learn'] },
              { title: 'Frontend', items: ['React 18 + TypeScript', 'Vite 5', 'Tailwind CSS', 'React Router 6', 'Deck.gl + MapLibre GL', 'React Three Fiber + Drei', 'React Force Graph 3D', 'Recharts', 'Framer Motion', 'Zustand', 'TanStack Query'] },
              { title: 'Infrastructure', items: ['Docker + Docker Compose', 'Python 3.11 slim', 'PyTorch CPU wheels', 'uvicorn', 'Nginx (production)', 'GitHub Actions CI/CD'] },
            ].map((section, i) => (
              <motion.div key={i} initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 * i }} className="glass-dark/50 rounded-xl p-6">
                <h3 className="font-semibold text-dark-100 mb-4">{section.title}</h3>
                <ul className="space-y-1 text-sm text-dark-300">
                  {section.items.map((item, j) => (
                    <li key={j} className="flex items-center gap-2">
                      <span className="w-1.5 h-1.5 rounded-full bg-primary-500" />
                      {item}
                    </li>
                  ))}
                </ul>
              </motion.div>
            ))}
          </div>
        </motion.section>

        {/* Footer */}
        <motion.footer initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.8 }} className="text-center py-8 text-dark-500 border-t border-dark-800">
          <p className="text-sm">
            India Supply Chain Intelligence Platform
            <br />
            Built for research and educational purposes
            <br />
            <a href="https://github.com" target="_blank" rel="noopener noreferrer" className="text-primary-400 hover:underline">View on GitHub</a>
          </p>
        </motion.footer>
      </div>
    </div>
  )
}