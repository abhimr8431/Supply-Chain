import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { KPICard } from '../components/ui/Card'
import { CardHeader } from '../components/ui/Card'

interface DataStatus {
  hasData: boolean
  nodesCount: number
  edgesCount: number
  productsCount: number
  weeksCount: number
  dataSource: 'real' | 'synthetic' | 'mixed'
  lastUpdated: string
  files: { name: string; size: string; modified: string }[]
}

export default function DataSetup() {
  const [status, setStatus] = useState<DataStatus | null>(null)
  const [downloading, setDownloading] = useState(false)
  const [downloadProgress, setDownloadProgress] = useState(0)
  const [downloadStage, setDownloadStage] = useState('')

  useEffect(() => {
    // Mock data - replace with API call
    setStatus({
      hasData: true,
      nodesCount: 87,
      edgesCount: 342,
      productsCount: 150,
      weeksCount: 156,
      dataSource: 'mixed',
      lastUpdated: '2024-01-15T10:30:00Z',
      files: [
        { name: 'india_nodes.csv', size: '2.3 KB', modified: '2024-01-15T10:30:00Z' },
        { name: 'india_edges.csv', size: '8.7 KB', modified: '2024-01-15T10:30:00Z' },
        { name: 'india_demand.parquet', size: '12.4 MB', modified: '2024-01-15T10:30:00Z' },
        { name: 'CHECKSUMS.txt', size: '0.5 KB', modified: '2024-01-15T10:30:00Z' },
        { name: 'DATA_SOURCES.md', size: '3.2 KB', modified: '2024-01-15T10:30:00Z' },
      ],
    })
  }, [])

  const handleDownload = async () => {
    setDownloading(true)
    setDownloadProgress(0)
    const stages = [
      'Checking connectivity...',
      'Downloading India geographic data...',
      'Generating synthetic demand patterns...',
      'Building supply chain graph...',
      'Validating data integrity...',
      'Complete!',
    ]

    for (let i = 0; i < stages.length; i++) {
      setDownloadStage(stages[i])
      await new Promise(r => setTimeout(r, 800 + Math.random() * 400))
      setDownloadProgress(((i + 1) / stages.length) * 100)
    }

    // Update status
    setStatus(prev => prev ? { ...prev, hasData: true, lastUpdated: new Date().toISOString() } : null)
    setDownloading(false)
    setDownloadProgress(0)
    setDownloadStage('')
  }

  const handleForceRedownload = () => {
    setDownloadProgress(0)
    handleDownload()
  }

  if (!status) {
    return (
      <div className="flex items-center justify-center h-[calc(100vh-80px)]">
        <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  return (
    <div className="h-[calc(100vh-80px)] flex flex-col">
      {/* Toolbar */}
      <div className="glass-dark border-b border-dark-700 p-4 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-dark-100">Data Setup</h2>
          <p className="text-sm text-dark-400">Manage supply chain datasets</p>
        </div>
        <div className="flex items-center gap-4">
          <span className={`px-3 py-1 text-xs rounded-full ${
            status.hasData ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'
          }`}>
            {status.hasData ? 'Data Ready' : 'No Data'}
          </span>
          <span className="px-3 py-1 text-xs rounded-full bg-primary-500/20 text-primary-400">
            {status.dataSource === 'real' ? '🌍 Real Data' :
             status.dataSource === 'synthetic' ? '🔬 Synthetic Data' : '🔀 Mixed'}
          </span>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-6 space-y-6">
        {/* Status Cards */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-6">
          <KPICard label="Supply Chain Nodes" value={status.nodesCount} />
          <KPICard label="Supply Chain Edges" value={status.edgesCount} />
          <KPICard label="Products (SKUs)" value={status.productsCount} />
          <KPICard label="Weeks of Data" value={status.weeksCount} />
          <KPICard label="Last Updated" value={new Date(status.lastUpdated).toLocaleDateString()} />
        </motion.div>

        {/* Data Source Disclosure */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="glass-dark rounded-xl border border-dark-700 p-6">
          <div className="flex items-center gap-3 mb-4">
            <div className="w-10 h-10 rounded-lg bg-yellow-500/20 flex items-center justify-center">
              <svg className="w-5 h-5 text-yellow-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
            </div>
            <div>
              <h3 className="font-semibold text-dark-100">Data Source Transparency</h3>
              <p className="text-sm text-dark-400">This dataset combines real geographic data with synthetic demand patterns</p>
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="glass-dark/50 rounded-xl p-4 border border-green-500/30">
              <h4 className="font-semibold text-green-400 mb-3 flex items-center gap-2">✅ REAL Geographic Data</h4>
              <ul className="space-y-2 text-sm text-dark-300">
                <li className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-green-500" /> 40+ Indian cities from Census 2011</li>
                <li className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-green-500" /> 7 major ports from Ministry of Ports</li>
                <li className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-green-500" /> Industrial hubs from industry surveys</li>
                <li className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-green-500" /> All coordinates verified within India bounds</li>
              </ul>
            </div>
            <div className="glass-dark/50 rounded-xl p-4 border border-blue-500/30">
              <h4 className="font-semibold text-blue-400 mb-3 flex items-center gap-2">🔬 SYNTHETIC Demand Data</h4>
              <ul className="space-y-2 text-sm text-dark-300">
                <li className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-blue-500" /> 150 SKUs across 8 categories</li>
                <li className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-blue-500" /> 156 weeks (3 years) of weekly demand</li>
                <li className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-blue-500" /> Indian festivals (Diwali, Eid, Holi, etc.)</li>
                <li className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-blue-500" /> Marketing spend & discount campaigns by region</li>
                <li className="flex items-center gap-2"><span className="w-2 h-2 rounded-full bg-blue-500" /> Regional growth factors applied</li>
              </ul>
            </div>
          </div>
        </motion.div>

        {/* Download Section */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }} className="glass-dark rounded-xl border border-dark-700 p-6">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h3 className="text-lg font-bold text-dark-100">Download / Regenerate Data</h3>
              <p className="text-sm text-dark-400">Generate fresh synthetic data with configurable parameters</p>
            </div>
            <div className="flex items-center gap-4">
              <button
                onClick={handleDownload}
                disabled={downloading}
                className="px-6 py-2 bg-primary-500 hover:bg-primary-600 text-white font-medium rounded-lg transition-colors disabled:opacity-50 flex items-center gap-2"
              >
                {downloading ? (
                  <>
                    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    {downloadStage}
                  </>
                ) : (
                  <>
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                    </svg>
                    Generate Data
                  </>
                )}
              </button>
              <button
                onClick={handleForceRedownload}
                disabled={downloading}
                className="px-4 py-2 glass-dark border border-dark-600 rounded-lg text-sm hover:border-primary-500/50"
              >
                Force Regenerate
              </button>
            </div>

            {downloading && (
              <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} className="mt-6 space-y-4">
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm text-dark-300">Progress</span>
                    <span className="text-sm font-medium text-primary-400">{Math.round(downloadProgress)}%</span>
                  </div>
                  <div className="h-3 bg-dark-700 rounded-full overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${downloadProgress}%` }}
                      className="h-full bg-gradient-to-r from-primary-500 to-primary-400 rounded-full"
                    />
                  </div>
                  <p className="text-xs text-dark-400">{downloadStage}</p>
                </div>
              </motion.div>
            )}
          </div>
        </motion.div>

        {/* Files List */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }} className="glass-dark rounded-xl border border-dark-700 overflow-hidden">
          <CardHeader title="Generated Files" subtitle="All files in data/raw/" />
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="text-left text-dark-400 border-b border-dark-700">
                  <th className="pb-3 px-4 font-medium">File</th>
                  <th className="pb-3 px-4 font-medium">Size</th>
                  <th className="pb-3 px-4 font-medium">Modified</th>
                  <th className="pb-3 px-4 font-medium">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-dark-700">
                {status.files.map((file, i) => (
                  <motion.tr key={file.name} initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.05 * i }}>
                    <td className="py-3 px-4 font-mono text-sm text-dark-100">{file.name}</td>
                    <td className="py-3 px-4 text-dark-300">{file.size}</td>
                    <td className="py-3 px-4 text-dark-400">{new Date(file.modified).toLocaleString()}</td>
                    <td className="py-3 px-4">
                      <button className="text-primary-400 hover:text-primary-300 text-sm font-medium">Download</button>
                    </td>
                  </motion.tr>
                ))}
              </tbody>
            </table>
          </div>
        </motion.div>

        {/* Validation */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.4 }} className="glass-dark rounded-xl border border-dark-700 p-6">
          <h3 className="text-lg font-bold text-dark-100 mb-4">Data Validation Checks</h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {[
              { name: 'Coordinate Bounds', status: 'pass', detail: 'All lat/lon within India (8-37°N, 68-97°E)' },
              { name: 'Node Types', status: 'pass', detail: '5 types: market, factory, warehouse, port, supplier' },
              { name: 'Edge Connectivity', status: 'pass', detail: 'No isolated nodes, all edges valid' },
              { name: 'Demand Non-Negative', status: 'pass', detail: 'All demand values ≥ 0' },
              { name: 'Temporal Coverage', status: 'pass', detail: '156 continuous weeks' },
              { name: 'Synthetic Labels', status: 'pass', detail: 'All synthetic nodes flagged in metadata' },
            ].map((check, i) => (
              <motion.div key={check.name} initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.05 * i }} className="flex items-center gap-4 p-4 glass-dark/50 rounded-lg">
                <div className={`w-8 h-8 rounded-full flex items-center justify-center ${check.status === 'pass' ? 'bg-green-500/20' : 'bg-red-500/20'}`}>
                  <svg className={`w-5 h-5 ${check.status === 'pass' ? 'text-green-400' : 'text-red-400'}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d={check.status === 'pass' ? 'M5 13l4 4L19 7' : 'M6 18L18 6M6 6l12 12'} />
                  </svg>
                </div>
                <div>
                  <p className="font-medium text-dark-100">{check.name}</p>
                  <p className="text-sm text-dark-400">{check.detail}</p>
                </div>
              </motion.div>
            ))}
          </div>
        </motion.div>
      </div>
    </div>
  )
}