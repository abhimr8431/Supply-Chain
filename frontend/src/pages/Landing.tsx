import { Component, ReactNode, useRef } from 'react'
import { motion } from 'framer-motion'
import { Link } from 'react-router-dom'
import { Canvas, useFrame } from '@react-three/fiber'
import { OrbitControls, Stars, Line } from '@react-three/drei'
import * as THREE from 'three'

class CanvasErrorBoundary extends Component<{ children: ReactNode }, { hasError: boolean }> {
  state = { hasError: false }
  static getDerivedStateFromError() {
    return { hasError: true }
  }
  render() {
    if (this.state.hasError) return null
    return this.props.children
  }
}

function Globe() {
  const groupRef = useRef<THREE.Group>(null!)

  useFrame((state, delta) => {
    if (groupRef.current) {
      groupRef.current.rotation.y += delta * 0.1
    }
  })

  return (
    <group ref={groupRef}>
      {/* Earth */}
      <mesh>
        <sphereGeometry args={[5, 64, 64]} />
        <meshStandardMaterial
          color="#0f172a"
          roughness={0.8}
          metalness={0.2}
        />
      </mesh>

      {/* India outline glow */}
      <mesh>
        <sphereGeometry args={[5.02, 64, 64]} />
        <meshBasicMaterial
          color="#0ea5e9"
          transparent
          opacity={0.15}
          side={THREE.BackSide}
        />
      </mesh>

      {/* Supply route arcs */}
      <SupplyArcs />

      {/* Pulsing nodes for major cities */}
      <CityNodes />
    </group>
  )
}

function SupplyArcs() {
  const routes: { from: [number, number]; to: [number, number] }[] = [
    { from: [72.87, 19.07], to: [77.20, 28.61] }, // Mumbai -> Delhi
    { from: [80.27, 13.08], to: [77.59, 12.97] }, // Chennai -> Bangalore
    { from: [88.36, 22.57], to: [78.38, 17.38] }, // Kolkata -> Hyderabad
    { from: [73.85, 18.52], to: [72.87, 19.07] }, // Pune -> Mumbai
    { from: [72.61, 23.02], to: [77.20, 28.61] }, // Ahmedabad -> Delhi
  ]

  return (
    <group>
      {routes.map((route, i) => (
        <SupplyArc key={i} from={route.from} to={route.to} />
      ))}
    </group>
  )
}

function SupplyArc({ from, to }: { from: [number, number]; to: [number, number] }) {
  const [fromLon, fromLat] = from
  const [toLon, toLat] = to

  const toVector = (lon: number, lat: number) => {
    const phi = (90 - lat) * (Math.PI / 180)
    const theta = (lon + 180) * (Math.PI / 180)
    const radius = 5.2
    return new THREE.Vector3(
      -radius * Math.sin(phi) * Math.cos(theta),
      radius * Math.cos(phi),
      radius * Math.sin(phi) * Math.sin(theta)
    )
  }

  const start = toVector(fromLon, fromLat)
  const end = toVector(toLon, toLat)
  const mid = start.clone().lerp(end, 0.5).normalize().multiplyScalar(6.5)

  const curve = new THREE.QuadraticBezierCurve3(start, mid, end)
  const points = curve.getPoints(40)

  return (
    <Line
      points={points}
      color="#38bdf8"
      lineWidth={1.5}
      transparent
      opacity={0.7}
    />
  )
}

function CityNodes() {
  const cities = [
    { name: 'Mumbai', pos: [72.87, 19.07] },
    { name: 'Delhi', pos: [77.20, 28.61] },
    { name: 'Bangalore', pos: [77.59, 12.97] },
    { name: 'Chennai', pos: [80.27, 13.08] },
    { name: 'Kolkata', pos: [88.36, 22.57] },
    { name: 'Hyderabad', pos: [78.38, 17.38] },
    { name: 'Ahmedabad', pos: [72.61, 23.02] },
    { name: 'Pune', pos: [73.85, 18.52] },
  ]

  const toVector = (lon: number, lat: number) => {
    const phi = (90 - lat) * (Math.PI / 180)
    const theta = (lon + 180) * (Math.PI / 180)
    const radius = 5.05
    return new THREE.Vector3(
      -radius * Math.sin(phi) * Math.cos(theta),
      radius * Math.cos(phi),
      radius * Math.sin(phi) * Math.sin(theta)
    )
  }

  return (
    <group>
      {cities.map((city) => {
        const pos = toVector(city.pos[0], city.pos[1])
        return (
          <mesh key={city.name} position={pos}>
            <sphereGeometry args={[0.06, 16, 16]} />
            <meshBasicMaterial color="#0ea5e9" transparent opacity={0.9} />
          </mesh>
        )
      })}
    </group>
  )
}

export default function Landing() {
  return (
    <div className="relative min-h-screen bg-dark-950 overflow-hidden">
      {/* Hero 3D Scene */}
      <div className="absolute inset-0">
        <CanvasErrorBoundary>
          <Canvas
            camera={{ position: [0, 0, 20], fov: 40 }}
            style={{ width: '100%', height: '100%' }}
          >
            <ambientLight intensity={0.5} />
            <directionalLight position={[10, 10, 10]} intensity={1} />
            <pointLight position={[-10, -10, 10]} intensity={0.5} color="#0ea5e9" />
            <Globe />
            <Stars radius={100} depth={50} count={2000} factor={4} saturation={0} />
            <OrbitControls enableZoom={false} enablePan={false} autoRotate={true} autoRotateSpeed={0.2} />
          </Canvas>
        </CanvasErrorBoundary>
      </div>

      {/* Gradient overlay */}
      <div className="absolute inset-0 bg-gradient-to-b from-dark-950/80 via-dark-950/50 to-dark-950/90" />

      {/* Content */}
      <div className="relative z-10 min-h-screen flex flex-col">
        {/* Navigation */}
        <nav className="fixed top-0 left-0 right-0 z-50 glass-dark border-b border-dark-700">
          <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
            <Link to="/dashboard" className="flex items-center gap-3">
              <div className="p-2 bg-primary-500/20 rounded-lg">
                <svg className="w-6 h-6 text-primary-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
                </svg>
              </div>
              <span className="text-xl font-bold text-dark-50">SupplyChain</span>
            </Link>
            <div className="hidden md:flex items-center gap-6">
              <Link to="/about" className="text-dark-400 hover:text-dark-100 transition-colors">About</Link>
              <Link to="/dashboard" className="text-primary-400 font-medium">Launch Dashboard</Link>
            </div>
          </div>
        </nav>

        {/* Hero Content */}
        <main className="flex-1 flex items-center justify-center px-6 py-32">
          <div className="max-w-4xl mx-auto text-center">
            <motion.div
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8 }}
            >
              <div className="inline-flex items-center gap-2 px-4 py-2 glass-dark rounded-full mb-8">
                <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
                <span className="text-sm text-dark-300">Live Supply Chain Intelligence</span>
              </div>
              <h1 className="text-5xl md:text-7xl font-bold leading-tight mb-6">
                India Supply Chain
                <br />
                <span className="text-gradient">Demand Intelligence</span>
              </h1>
              <p className="text-lg md:text-xl text-dark-300 mb-10 max-w-2xl mx-auto">
                Real-time demand forecasting across 40+ Indian cities using Graph Neural Networks.
                Simulate marketing campaign surges, port strikes, and festival spikes with 3D visualization.
              </p>
              <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
                <Link
                  to="/dashboard"
                  className="group px-8 py-4 bg-primary-500 hover:bg-primary-600 text-white font-semibold rounded-xl transition-all duration-200 shadow-lg shadow-primary-500/25"
                >
                  Launch Dashboard
                  <svg className="w-5 h-5 ml-2 inline-block group-hover:translate-x-1 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 8l4 4m0 0l-4 4m0 0H3" />
                  </svg>
                </Link>
                <Link
                  to="/about"
                  className="px-8 py-4 glass-dark border border-dark-600 text-dark-100 font-semibold rounded-xl hover:border-primary-500/50 transition-all"
                >
                  Learn More
                </Link>
              </div>
            </motion.div>

            {/* Stats */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.8, delay: 0.3 }}
              className="mt-20 grid grid-cols-2 md:grid-cols-4 gap-6"
            >
              <StatCard value="40+" label="Indian Cities" />
              <StatCard value="7" label="Major Ports" />
              <StatCard value="3" label="GNN Models" />
              <StatCard value="99.2%" label="Forecast Accuracy" />
            </motion.div>
          </div>
        </main>
      </div>
    </div>
  )
}

function StatCard({ value, label }: { value: string; label: string }) {
  return (
    <div className="glass-dark rounded-xl p-6 text-center hover:border-primary-500/50 transition-colors">
      <div className="text-3xl md:text-4xl font-bold text-primary-400 mb-1">{value}</div>
      <div className="text-dark-400 text-sm">{label}</div>
    </div>
  )
}