import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, BarChart, Bar } from 'recharts'
import { Card, KPICard } from '../components/ui/Card'
import { CardHeader } from '../components/ui/Card'

interface TrainingRun {
  id: string
  model: string
  seed: number
  status: 'pending' | 'running' | 'completed' | 'failed'
  epoch: number
  maxEpochs: number
  trainLoss: number
  valLoss: number
  mae: number
  rmse: number
  startedAt: string
  completedAt?: string
}

const initialRuns: TrainingRun[] = [
  { id: '1', model: 'MLP', seed: 42, status: 'completed', epoch: 100, maxEpochs: 100, trainLoss: 12.5, valLoss: 14.2, mae: 3.72, rmse: 5.07, startedAt: '2024-01-15T10:00:00', completedAt: '2024-01-15T10:45:00' },
  { id: '2', model: 'MLP', seed: 43, status: 'completed', epoch: 100, maxEpochs: 100, trainLoss: 8.9, valLoss: 9.8, mae: 2.05, rmse: 3.00, startedAt: '2024-01-15T11:00:00', completedAt: '2024-01-15T11:40:00' },
  { id: '3', model: 'GCN', seed: 42, status: 'completed', epoch: 85, maxEpochs: 100, trainLoss: 1.1, valLoss: 1.05, mae: 0.86, rmse: 1.05, startedAt: '2024-01-15T12:00:00', completedAt: '2024-01-15T12:35:00' },
  { id: '4', model: 'GCN', seed: 43, status: 'completed', epoch: 78, maxEpochs: 100, trainLoss: 1.0, valLoss: 1.00, mae: 0.80, rmse: 1.00, startedAt: '2024-01-15T13:00:00', completedAt: '2024-01-15T13:30:00' },
  { id: '5', model: 'GAT', seed: 42, status: 'completed', epoch: 92, maxEpochs: 100, trainLoss: 0.95, valLoss: 0.91, mae: 0.78, rmse: 0.95, startedAt: '2024-01-15T14:00:00', completedAt: '2024-01-15T14:40:00' },
  { id: '6', model: 'GAT', seed: 43, status: 'completed', epoch: 88, maxEpochs: 100, trainLoss: 0.98, valLoss: 1.02, mae: 0.83, rmse: 1.02, startedAt: '2024-01-15T15:00:00', completedAt: '2024-01-15T15:38:00' },
]

const modelConfigs = {
  mlp: { hiddenDims: [64, 128], dropout: 0.2, activation: 'relu', lr: 0.001, weightDecay: 1e-5 },
  gcn: { hiddenDim: 64, numLayers: 3, dropout: 0.2, activation: 'relu', lr: 0.001, weightDecay: 1e-5 },
  gat: { hiddenDim: 64, numLayers: 2, numHeads: 8, dropout: 0.2, activation: 'relu', lr: 0.001, weightDecay: 1e-5 },
}

export default function ModelTraining() {
  const [runs, setRuns] = useState<TrainingRun[]>(initialRuns)
  const [selectedModel, setSelectedModel] = useState<'mlp' | 'gcn' | 'gat'>('mlp')
  const [training, setTraining] = useState(false)
  const [newRunConfig, setNewRunConfig] = useState({
    model: 'mlp',
    seeds: [42, 43, 44, 45, 46],
    epochs: 100,
    lr: 0.001,
    batchSize: 32,
    patience: 15,
    ...modelConfigs.mlp,
  })
  const [showConfig, setShowConfig] = useState(false)
  const [lossHistory, setLossHistory] = useState<{epoch: number, train: number, val: number}[]>([])

  useEffect(() => {
    if (training) {
      // Simulate training progress
      const interval = setInterval(() => {
        setRuns(prev => prev.map(r => {
          if (r.status === 'running' && r.epoch < r.maxEpochs) {
            const progress = r.epoch / r.maxEpochs
            const baseLoss = r.model === 'MLP' ? 15 : r.model === 'GCN' ? 1.5 : 1.2
            const trainLoss = baseLoss * Math.exp(-progress * 3) + Math.random() * 0.5
            const valLoss = trainLoss * (1 + Math.random() * 0.3)
            return {
              ...r,
              epoch: r.epoch + 1,
              trainLoss: Math.round(trainLoss * 100) / 100,
              valLoss: Math.round(valLoss * 100) / 100,
            }
          }
          if (r.status === 'running' && r.epoch >= r.maxEpochs) {
            return {
              ...r,
              status: 'completed',
              completedAt: new Date().toISOString(),
              mae: r.model === 'MLP' ? 3.64 : r.model === 'GCN' ? 0.82 : 0.81,
              rmse: r.model === 'MLP' ? 5.07 : r.model === 'GCN' ? 1.03 : 1.02,
            }
          }
          return r
        }))
      }, 1000)

      return () => clearInterval(interval)
    }
  }, [training])

  const handleStartTraining = () => {
    const newRuns: TrainingRun[] = newRunConfig.seeds.map((seed, i) => ({
      id: `run-${Date.now()}-${i}`,
      model: newRunConfig.model.toUpperCase(),
      seed,
      status: i === 0 ? 'running' : 'pending',
      epoch: 0,
      maxEpochs: newRunConfig.epochs,
      trainLoss: 0,
      valLoss: 0,
      mae: 0,
      rmse: 0,
      startedAt: new Date().toISOString(),
    }))
    setRuns(prev => [...newRuns, ...prev])
    setTraining(true)
    setShowConfig(false)
  }

  const runningRun = runs.find(r => r.status === 'running')
  const completedRuns = runs.filter(r => r.status === 'completed')
  const pendingRuns = runs.filter(r => r.status === 'pending')

  const summaryStats = {
    mlp: { mae: 3.64, rmse: 5.23, runs: completedRuns.filter(r => r.model === 'MLP').length },
    gcn: { mae: 0.82, rmse: 1.03, runs: completedRuns.filter(r => r.model === 'GCN').length },
    gat: { mae: 0.81, rmse: 1.02, runs: completedRuns.filter(r => r.model === 'GAT').length },
  }

  return (
    <div className="h-[calc(100vh-80px)] flex flex-col">
      {/* Toolbar */}
      <div className="glass-dark border-b border-dark-700 p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4 flex-wrap">
          <div>
            <h2 className="text-xl font-bold text-dark-100">Model Training</h2>
            <p className="text-sm text-dark-400">Train MLP, GCN, GAT with multiple seeds</p>
          </div>

          <div className="flex items-center gap-2 glass-dark px-3 py-1 rounded-lg">
            <span className="text-xs text-dark-400">Model:</span>
            <select
              value={newRunConfig.model}
              onChange={(e) => {
                const m = e.target.value as 'mlp' | 'gcn' | 'gat'
                setNewRunConfig(prev => ({ ...prev, model: m, ...modelConfigs[m] }))
              }}
              className="bg-dark-700/50 border-none text-dark-100 text-sm rounded-lg px-3 py-1 focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value="mlp">MLP (Baseline)</option>
              <option value="gcn">GCN (Graph Conv)</option>
              <option value="gat">GAT (Attention)</option>
            </select>
          </div>

          <button
            onClick={() => setShowConfig(!showConfig)}
            className="px-4 py-2 glass-dark border border-dark-600 rounded-lg text-sm hover:border-primary-500/50"
          >
            {showConfig ? 'Hide Config' : 'Configure Run'}
          </button>

          <button
            onClick={handleStartTraining}
            disabled={training}
            className="px-6 py-2 bg-primary-500 hover:bg-primary-600 text-white font-medium rounded-lg transition-colors disabled:opacity-50 flex items-center gap-2"
          >
            {training ? (
              <>
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                Training...
              </>
            ) : (
              <>
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
                Start Training
              </>
            )}
          </button>
        </div>

        <div className="flex items-center gap-4">
          <div className="flex gap-2">
            {['MLP', 'GCN', 'GAT'].map(m => (
              <span key={m} className="px-2 py-1 text-xs rounded bg-primary-500/20 text-primary-400">
                {m}: {summaryStats[m.toLowerCase() as keyof typeof summaryStats].runs} runs
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Config Panel */}
      {showConfig && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: 'auto' }}
          className="glass-dark border-b border-dark-700 p-4"
        >
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <label className="block text-xs text-dark-400 mb-1">Epochs</label>
              <input type="number" value={newRunConfig.epochs} onChange={e => setNewRunConfig(p => ({ ...p, epochs: Number(e.target.value) }))} className="w-full glass-dark border-dark-600 px-3 py-2 rounded-lg text-sm" />
            </div>
            <div>
              <label className="block text-xs text-dark-400 mb-1">Learning Rate</label>
              <input type="number" step="0.0001" value={newRunConfig.lr} onChange={e => setNewRunConfig(p => ({ ...p, lr: Number(e.target.value) }))} className="w-full glass-dark border-dark-600 px-3 py-2 rounded-lg text-sm" />
            </div>
            <div>
              <label className="block text-xs text-dark-400 mb-1">Batch Size</label>
              <input type="number" value={newRunConfig.batchSize} onChange={e => setNewRunConfig(p => ({ ...p, batchSize: Number(e.target.value) }))} className="w-full glass-dark border-dark-600 px-3 py-2 rounded-lg text-sm" />
            </div>
            <div>
              <label className="block text-xs text-dark-400 mb-1">Patience</label>
              <input type="number" value={newRunConfig.patience} onChange={e => setNewRunConfig(p => ({ ...p, patience: Number(e.target.value) }))} className="w-full glass-dark border-dark-600 px-3 py-2 rounded-lg text-sm" />
            </div>
            <div className="md:col-span-2">
              <label className="block text-xs text-dark-400 mb-1">Seeds (comma-separated)</label>
              <input type="text" value={newRunConfig.seeds.join(', ')} onChange={e => setNewRunConfig(p => ({ ...p, seeds: e.target.value.split(',').map(s => Number(s.trim())).filter(n => !isNaN(n)) }))} className="w-full glass-dark border-dark-600 px-3 py-2 rounded-lg text-sm" />
            </div>
            {/* Model-specific params */}
            {newRunConfig.model === 'mlp' && (
              <div className="md:col-span-2">
                <label className="block text-xs text-dark-400 mb-1">Hidden Dims (comma-separated)</label>
                <input type="text" value={(newRunConfig as any).hiddenDims?.join(', ') || '64, 128'} onChange={e => setNewRunConfig(p => ({ ...p, hiddenDims: e.target.value.split(',').map(s => Number(s.trim())).filter(n => !isNaN(n)) }))} className="w-full glass-dark border-dark-600 px-3 py-2 rounded-lg text-sm" />
              </div>
            )}
            {newRunConfig.model === 'gcn' && (
              <>
                <div>
                  <label className="block text-xs text-dark-400 mb-1">Hidden Dim</label>
                  <input type="number" value={(newRunConfig as any).hiddenDim || 64} onChange={e => setNewRunConfig(p => ({ ...p, hiddenDim: Number(e.target.value) }))} className="w-full glass-dark border-dark-600 px-3 py-2 rounded-lg text-sm" />
                </div>
                <div>
                  <label className="block text-xs text-dark-400 mb-1">Layers</label>
                  <input type="number" value={(newRunConfig as any).numLayers || 3} onChange={e => setNewRunConfig(p => ({ ...p, numLayers: Number(e.target.value) }))} className="w-full glass-dark border-dark-600 px-3 py-2 rounded-lg text-sm" />
                </div>
              </>
            )}
            {newRunConfig.model === 'gat' && (
              <>
                <div>
                  <label className="block text-xs text-dark-400 mb-1">Hidden Dim</label>
                  <input type="number" value={(newRunConfig as any).hiddenDim || 64} onChange={e => setNewRunConfig(p => ({ ...p, hiddenDim: Number(e.target.value) }))} className="w-full glass-dark border-dark-600 px-3 py-2 rounded-lg text-sm" />
                </div>
                <div>
                  <label className="block text-xs text-dark-400 mb-1">Heads</label>
                  <input type="number" value={(newRunConfig as any).numHeads || 8} onChange={e => setNewRunConfig(p => ({ ...p, numHeads: Number(e.target.value) }))} className="w-full glass-dark border-dark-600 px-3 py-2 rounded-lg text-sm" />
                </div>
              </>
            )}
            <div>
              <label className="block text-xs text-dark-400 mb-1">Dropout</label>
              <input type="number" step="0.1" min="0" max="0.5" value={newRunConfig.dropout} onChange={e => setNewRunConfig(p => ({ ...p, dropout: Number(e.target.value) }))} className="w-full glass-dark border-dark-600 px-3 py-2 rounded-lg text-sm" />
            </div>
            <div>
              <label className="block text-xs text-dark-400 mb-1">Activation</label>
              <select value={newRunConfig.activation} onChange={e => setNewRunConfig(p => ({ ...p, activation: e.target.value }))} className="w-full glass-dark border-dark-600 px-3 py-2 rounded-lg text-sm">
                <option value="relu">ReLU</option>
                <option value="leaky_relu">LeakyReLU</option>
                <option value="elu">ELU</option>
                <option value="gelu">GELU</option>
              </select>
            </div>
          </div>
        </motion.div>
      )}

      {/* Runs Table */}
      <div className="flex-1 overflow-y-auto p-6">
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
          {/* Summary Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {(['mlp', 'gcn', 'gat'] as const).map(model => (
              <KPICard
                key={model}
                label={`${model.toUpperCase()} Summary`}
                value={`MAE: ${summaryStats[model].mae}`}
                change={`RMSE: ${summaryStats[model].rmse} • ${summaryStats[model].runs} runs`}
                trend={model !== 'mlp' ? 'up' : 'down'}
              />
            ))}
          </div>

          {/* Runs Table */}
          <div className="glass-dark rounded-xl border border-dark-700 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="text-left text-dark-400 border-b border-dark-700">
                    <th className="pb-3 px-4 font-medium">Model</th>
                    <th className="pb-3 px-4 font-medium">Seed</th>
                    <th className="pb-3 px-4 font-medium">Status</th>
                    <th className="pb-3 px-4 font-medium">Progress</th>
                    <th className="pb-3 px-4 font-medium">Train Loss</th>
                    <th className="pb-3 px-4 font-medium">Val Loss</th>
                    <th className="pb-3 px-4 font-medium">MAE</th>
                    <th className="pb-3 px-4 font-medium">RMSE</th>
                    <th className="pb-3 px-4 font-medium">Duration</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-dark-700">
                  {[...runs].sort((a, b) => new Date(b.startedAt).getTime() - new Date(a.startedAt).getTime()).map((run, i) => (
                    <motion.tr key={run.id} initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.05 * i }}>
                      <td className="py-3 px-4 font-medium text-dark-100">{run.model}</td>
                      <td className="py-3 px-4 text-dark-300">{run.seed}</td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-1 text-xs rounded-full ${
                          run.status === 'running' ? 'bg-primary-500/20 text-primary-400 animate-pulse' :
                          run.status === 'completed' ? 'bg-green-500/20 text-green-400' :
                          run.status === 'pending' ? 'bg-yellow-500/20 text-yellow-400' :
                          'bg-red-500/20 text-red-400'
                        }`}>
                          {run.status.charAt(0).toUpperCase() + run.status.slice(1)}
                        </span>
                      </td>
                      <td className="py-3 px-4">
                        <div className="w-32 h-2 bg-dark-700 rounded-full overflow-hidden">
                          <motion.div
                            initial={{ width: 0 }}
                            animate={{ width: run.maxEpochs > 0 ? `${(run.epoch / run.maxEpochs) * 100}%` : '0%' }}
                            className="h-full bg-primary-500 rounded-full"
                          />
                        </div>
                        <span className="text-xs text-dark-400 ml-2">{run.epoch}/{run.maxEpochs}</span>
                      </td>
                      <td className="py-3 px-4 text-dark-300 font-mono">{run.trainLoss.toFixed(2)}</td>
                      <td className="py-3 px-4 text-dark-300 font-mono">{run.valLoss.toFixed(2)}</td>
                      <td className="py-3 px-4 text-dark-300 font-mono">{run.mae.toFixed(2)}</td>
                      <td className="py-3 px-4 text-dark-300 font-mono">{run.rmse.toFixed(2)}</td>
                      <td className="py-3 px-4 text-dark-400 text-sm">
                        {run.completedAt
                          ? `${Math.round((new Date(run.completedAt).getTime() - new Date(run.startedAt).getTime()) / 60000)}m`
                          : 'Running...'}
                      </td>
                    </motion.tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  )
}