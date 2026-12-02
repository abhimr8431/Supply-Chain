import { Component, ReactNode, Suspense, lazy } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { ThemeProvider } from './contexts/ThemeContext'
import { AuthProvider } from './contexts/AuthContext'
import Layout from './components/Layout'
import LoadingSpinner from './components/ui/LoadingSpinner'

class AppErrorBoundary extends Component<
  { children: ReactNode },
  { error: Error | null }
> {
  state: { error: Error | null } = { error: null }
  static getDerivedStateFromError(error: Error) {
    return { error }
  }
  render() {
    if (this.state.error) {
      return (
        <div className="min-h-screen bg-dark-950 text-red-300 p-8 font-mono">
          <h1 className="text-xl font-bold text-red-400 mb-3">UI Render Error</h1>
          <pre className="whitespace-pre-wrap text-sm bg-dark-900 p-4 rounded-lg border border-red-500/40">
            {this.state.error.message}
            {'\n\n'}
            {this.state.error.stack}
          </pre>
        </div>
      )
    }
    return this.props.children
  }
}

// Pages
const Landing = lazy(() => import('./pages/Landing'))
const Dashboard = lazy(() => import('./pages/Dashboard'))
const Map3D = lazy(() => import('./pages/Map3D'))
const Graph3D = lazy(() => import('./pages/Graph3D'))
const ForecastStudio = lazy(() => import('./pages/ForecastStudio'))
const DisruptionLab = lazy(() => import('./pages/DisruptionLab'))
const FutureAnalysis = lazy(() => import('./pages/FutureAnalysis'))
const ModelTraining = lazy(() => import('./pages/ModelTraining'))
const DataSetup = lazy(() => import('./pages/DataSetup'))
const About = lazy(() => import('./pages/About'))
const NotFound = lazy(() => import('./pages/NotFound'))

function App() {
  return (
    <AppErrorBoundary>
      <ThemeProvider>
        <AuthProvider>
          <Suspense fallback={<div className="min-h-screen flex items-center justify-center"><LoadingSpinner size="lg" /></div>}>
            <Routes>
              <Route path="/" element={<Layout />}>
                <Route index element={<Landing />} />
                <Route path="dashboard" element={<Dashboard />} />
                <Route path="map3d" element={<Map3D />} />
                <Route path="graph3d" element={<Graph3D />} />
                <Route path="forecast" element={<ForecastStudio />} />
                <Route path="disruption" element={<DisruptionLab />} />
                <Route path="future" element={<FutureAnalysis />} />
                <Route path="training" element={<ModelTraining />} />
                <Route path="data" element={<DataSetup />} />
                <Route path="about" element={<About />} />
                <Route path="*" element={<NotFound />} />
              </Route>
              <Route path="/login" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
        </AuthProvider>
      </ThemeProvider>
    </AppErrorBoundary>
  )
}

// Simple login page placeholder
function Login() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-dark-950">
      <div className="glass-dark p-8 rounded-2xl w-full max-w-md">
        <h1 className="text-2xl font-bold text-center mb-6">Login</h1>
        <form className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-dark-300 mb-1">Email</label>
            <input type="email" className="w-full glass-dark border-dark-600 px-4 py-2 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent" />
          </div>
          <div>
            <label className="block text-sm font-medium text-dark-300 mb-1">Password</label>
            <input type="password" className="w-full glass-dark border-dark-600 px-4 py-2 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent" />
          </div>
          <button className="w-full bg-primary-500 hover:bg-primary-600 text-white font-medium py-2 px-4 rounded-lg transition-colors">
            Sign In
          </button>
        </form>
      </div>
    </div>
  )
}

export default App